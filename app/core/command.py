
import os
import shutil
import subprocess
from dataclasses import dataclass


@dataclass
class CommandResult:
    """Represents the outcome of an approved system command."""

    success: bool
    stdout: str = ""
    stderr: str = ""
    error: str | None = None


# Each command has a fixed, application-controlled argument list.
COMMAND_PROFILES = {
    "lscpu": (),
    "lsblk": (
        "--json",
        "-o",
        "NAME,SIZE,TYPE,MODEL,TRAN",
    ),
    "free": ("-b",),
    "nvidia-smi": (
        "--query-gpu=name,memory.total,memory.used,memory.free,"
        "driver_version,temperature.gpu,utilization.gpu",
        "--format=csv,noheader,nounits",
    ),
    "lspci": (),
    "dmidecode": ("-t", "memory"),
}

# Commands that need root. They run as `sudo -n <path> <fixed args>`,
# so a sudoers rule can allow exactly this one invocation and nothing else.
# `-n` means sudo never prompts for a password; it just fails.
PRIVILEGED_COMMANDS = {"dmidecode"}


def get_capabilities() -> dict:
    """Report which approved commands this machine can actually run."""

    return {
        "commands": {name: shutil.which(name) is not None for name in COMMAND_PROFILES},
        "is_root": hasattr(os, "geteuid") and os.geteuid() == 0,
        "has_sudo": shutil.which("sudo") is not None,
    }


def run_command(
    command: str,
    timeout: int = 10,
) -> CommandResult:
    """
    Execute an approved Linux command using fixed arguments.

    Only commands registered in COMMAND_PROFILES can execute.
    Arbitrary arguments and shell execution are not permitted.

    Args:
        command: Name of an approved command.
        timeout: Maximum execution time in seconds (1–30).

    Returns:
        CommandResult containing execution status and output.
    """

    if not isinstance(command, str) or command not in COMMAND_PROFILES:
        return CommandResult(
            success=False,
            error="Command is not allowed.",
        )

    if type(timeout) is not int or not 1 <= timeout <= 30:
        return CommandResult(
            success=False,
            error="Invalid timeout.",
        )

    executable = shutil.which(command)

    if executable is None:
        return CommandResult(
            success=False,
            error=f"{command} is not installed.",
        )

    argv = [executable, *COMMAND_PROFILES[command]]

    if command in PRIVILEGED_COMMANDS and os.geteuid() != 0:
        sudo = shutil.which("sudo")

        if sudo is None:
            return CommandResult(
                success=False,
                error=f"{command} needs root and sudo is not installed.",
            )

        argv = [sudo, "-n", *argv]

    try:
        result = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            shell=False,
        )

        return CommandResult(
            success=result.returncode == 0,
            stdout=result.stdout,
            stderr=result.stderr,
        )

    except subprocess.TimeoutExpired:
        return CommandResult(
            success=False,
            error=f"{command} timed out.",
        )

    except OSError:
        return CommandResult(
            success=False,
            error=f"Could not execute {command}.",
        )
