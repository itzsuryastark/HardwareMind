
from app.core.command import run_command, COMMAND_PROFILES


def test_unapproved_command_rejected():
    result = run_command("rm")

    assert result.success is False
    assert result.error == "Command is not allowed."


def test_invalid_timeout_rejected():
    result = run_command("lscpu", timeout=60)

    assert result.success is False
    assert result.error == "Invalid timeout."


def test_zero_timeout_rejected():
    result = run_command("lscpu", timeout=0)

    assert result.success is False
    assert result.error == "Invalid timeout."


def test_boolean_timeout_rejected():
    result = run_command("lscpu", timeout=True)

    assert result.success is False
    assert result.error == "Invalid timeout."


def test_command_profiles_are_fixed():
    assert COMMAND_PROFILES["lscpu"] == ()
    assert COMMAND_PROFILES["free"] == ("-b",)
    assert COMMAND_PROFILES["lsblk"] == (
        "--json",
        "-o",
        "NAME,SIZE,TYPE,MODEL,TRAN",
    )
