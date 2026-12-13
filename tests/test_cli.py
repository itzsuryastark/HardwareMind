
import pytest
from typer.testing import CliRunner
from app.main import app

from app.schemas.hardware import (
    HardwareSnapshot,
    CPUInfo,
    MemoryInfo,
    StorageInfo,
    GPUInfo,
)


@pytest.mark.parametrize(
    ("component", "expected_error", "expected_output"),
    [
        (
            "cpu",
            "CPU unavailable:",
            "NVIDIA GeForce RTX 5070",
        ),
        (
            "memory",
            "Memory unavailable:",
            "AMD Ryzen 7 5800X",
        ),
        (
            "storage",
            "Storage unavailable:",
            "AMD Ryzen 7 5800X",
        ),
        (
            "gpu",
            "GPU unavailable:",
            "AMD Ryzen 7 5800X",
        ),
    ],
)
def test_hardware_component_failure(
    monkeypatch,
    component,
    expected_error,
    expected_output,
):
    components = {
        "cpu": CPUInfo(
            available=True,
            model="AMD Ryzen 7 5800X",
            architecture="x86_64",
            cores=8,
            threads=16,
        ),
        "memory": MemoryInfo(
            available=True,
            total_bytes=32 * 1024**3,
            used_bytes=8 * 1024**3,
            free_bytes=16 * 1024**3,
            available_bytes=24 * 1024**3,
        ),
        "storage": StorageInfo(
            available=True,
            devices=[],
        ),
        "gpu": GPUInfo(
            available=True,
            name="NVIDIA GeForce RTX 5070",
            memory_total_mb=12227,
        ),
    }

    # Simulate failure in one hardware component.
    components[component] = {
        "cpu": CPUInfo,
        "memory": MemoryInfo,
        "storage": StorageInfo,
        "gpu": GPUInfo,
    }[component](
        available=False,
        error="Simulated hardware detection failure.",
    )

    snapshot = HardwareSnapshot(**components)

    monkeypatch.setattr(
        "app.main.get_hardware_snapshot",
        lambda: snapshot,
    )

    result = runner.invoke(app, ["hardware"])

    assert result.exit_code == 0
    assert expected_error in result.output
    assert "Simulated hardware detection failure." in result.output
    assert expected_output in result.output


runner = CliRunner()


def test_help_command():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "ask" in result.output
    assert "hardware" in result.output


def test_ask_command(monkeypatch):
    def mock_ask(question):
        return "You have an NVIDIA RTX 5070 GPU."

    monkeypatch.setattr("app.main.ask_hardwaremind", mock_ask)

    result = runner.invoke(
        app,
        ["ask", "What GPU do I have?"],
    )

    assert result.exit_code == 0
    assert "RTX 5070" in result.output


def test_ask_command_handles_error(monkeypatch):
    def mock_ask(question):
        raise RuntimeError("Ollama is unavailable.")

    monkeypatch.setattr("app.main.ask_hardwaremind", mock_ask)

    result = runner.invoke(
        app,
        ["ask", "What GPU do I have?"],
    )

    assert result.exit_code == 1
    assert "Ollama is unavailable." in result.output


def test_hardware_command(monkeypatch):
    snapshot = HardwareSnapshot(
        cpu=CPUInfo(
            available=True,
            model="AMD Ryzen 7 5800X",
            architecture="x86_64",
            cores=8,
            threads=16,
        ),
        memory=MemoryInfo(
            available=True,
            total_bytes=32 * 1024**3,
            used_bytes=8 * 1024**3,
            free_bytes=16 * 1024**3,
            available_bytes=24 * 1024**3,
        ),
        storage=StorageInfo(
            available=True,
            devices=[],
        ),
        gpu=GPUInfo(
            available=True,
            name="NVIDIA GeForce RTX 5070",
            memory_total_mb=12227,
            driver_version="620.85.02",
        ),
    )

    monkeypatch.setattr(
        "app.main.get_hardware_snapshot",
        lambda: snapshot,
    )

    result = runner.invoke(app, ["hardware"])

    assert result.exit_code == 0
    assert "CPU" in result.output
    assert "MEMORY" in result.output
    assert "No physical storage devices detected." in result.output
    assert "GPU" in result.output
    assert "AMD Ryzen 7 5800X" in result.output
    assert "31.24 GiB" in result.output or "32.00 GiB" in result.output
    assert "NVIDIA GeForce RTX 5070" in result.output


def test_hardware_command_handles_error(monkeypatch):
    def mock_snapshot():
        raise RuntimeError("Hardware collection failed.")

    monkeypatch.setattr(
        "app.main.get_hardware_snapshot",
        mock_snapshot,
    )

    result = runner.invoke(app, ["hardware"])

    assert result.exit_code == 1
    assert "Hardware collection failed." in result.output


def test_empty_question():
    result = runner.invoke(app, ["ask", ""])

    assert result.exit_code == 1

@pytest.mark.parametrize(
    ("component", "expected_error", "expected_output"),
    [
        (
            "cpu",
            "CPU unavailable:",
            "NVIDIA GeForce RTX 5070",
        ),
        (
            "memory",
            "Memory unavailable:",
            "AMD Ryzen 7 5800X",
        ),
        (
            "storage",
            "Storage unavailable:",
            "AMD Ryzen 7 5800X",
        ),
        (
            "gpu",
            "GPU unavailable:",
            "AMD Ryzen 7 5800X",
        ),
    ],
)
def test_hardware_component_failure(
    monkeypatch,
    component,
    expected_error,
    expected_output,
):
    components = {
        "cpu": CPUInfo(
            available=True,
            model="AMD Ryzen 7 5800X",
            architecture="x86_64",
            cores=8,
            threads=16,
        ),
        "memory": MemoryInfo(
            available=True,
            total_bytes=32 * 1024**3,
            used_bytes=8 * 1024**3,
            free_bytes=16 * 1024**3,
            available_bytes=24 * 1024**3,
        ),
        "storage": StorageInfo(
            available=True,
            devices=[],
        ),
        "gpu": GPUInfo(
            available=True,
            name="NVIDIA GeForce RTX 5070",
            memory_total_mb=12227,
        ),
    }

    # Simulate failure in one hardware component.
    components[component] = {
        "cpu": CPUInfo,
        "memory": MemoryInfo,
        "storage": StorageInfo,
        "gpu": GPUInfo,
    }[component](
        available=False,
        error="Simulated hardware detection failure.",
    )

    snapshot = HardwareSnapshot(**components)

    monkeypatch.setattr(
        "app.main.get_hardware_snapshot",
        lambda: snapshot,
    )

    result = runner.invoke(app, ["hardware"])

    assert result.exit_code == 0
    assert expected_error in result.output
    assert "Simulated hardware detection failure." in result.output
    assert expected_output in result.output