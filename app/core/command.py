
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

    args = COMMAND_PROFILES[command]

    try:
        result = subprocess.run(
            [executable, *args],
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
