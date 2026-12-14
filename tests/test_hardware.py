
from types import SimpleNamespace
import json

from app.hardware import cpu, memory, storage, gpu


def mock_result(stdout, success=True, error=None):
    """Create a fake command result for testing."""
    return SimpleNamespace(
        success=success,
        stdout=stdout,
        stderr="",
        error=error
    )

def test_cpu_detection(monkeypatch):
    fake_output = """
Architecture:                         x86_64
CPU(s):                               16
Model name:                           AMD Ryzen 7 5800X 8-Core Processor
Thread(s) per core:                   2
Core(s) per socket:                   8
CPU max MHz:                          5363.0771
CPU min MHz:                          613.8470
L3 cache:                             32 MiB (1 instance)
"""

    monkeypatch.setattr(
        cpu,
        "run_command",
        lambda *args, **kwargs: mock_result(fake_output)
    )

    result = cpu.get_cpu_info()

    assert result["available"] is True
    assert result["model"] == "AMD Ryzen 7 5800X 8-Core Processor"
    assert result["threads"] == "16"


def test_memory_detection(monkeypatch):
    fake_output = """\
               total        used        free      shared  buff/cache   available
Mem:     33542881280  3967074304 27453177856    35889152           0 29575806976
Swap:     4294967296           0  4294967296
"""

    monkeypatch.setattr(
        memory,
        "run_command",
        lambda *args, **kwargs: mock_result(fake_output)
    )

    result = memory.get_memory_info()

    assert result["available"] is True
    assert result["total_bytes"] == 33542881280
    assert result["available_bytes"] == 29575806976


def test_storage_detection(monkeypatch):
    fake_output = json.dumps({
        "blockdevices": [
            {
                "name": "nvme0n1",
                "size": "931.5G",
                "type": "disk",
                "model": "WD_BLACK SN7100 1TB",
                "tran": "nvme",
                "children": []
            }
        ]
    })

    monkeypatch.setattr(
        storage,
        "run_command",
        lambda *args, **kwargs: mock_result(fake_output)
    )

    result = storage.get_storage_info()

    assert result["available"] is True
    assert result["devices"][0]["name"] == "nvme0n1"
    assert result["devices"][0]["model"] == "WD_BLACK SN7100 1TB"



def test_gpu_detection(monkeypatch):
    fake_output = (
        "NVIDIA GeForce RTX 5070, 12227, 6084, "
        "5749, 620.85.02, 42.77, 0\n"
    )

    monkeypatch.setattr(
        gpu,
        "run_command",
        lambda *args, **kwargs: mock_result(fake_output)
    )

    result = gpu.get_gpu_info()

    assert result["available"] is True
    assert result["name"] == "NVIDIA GeForce RTX 5070"
    assert result["memory_total_mb"] == 12227
    assert result["memory_used_mb"] == 6084
    assert result["memory_free_mb"] == 5749
    assert result["driver_version"] == "620.85.02"
    assert result["temperature_c"] == 42.77
    assert result["utilization_percent"] == 0



def test_storage_detection_excludes_zram(monkeypatch):
    """Virtual zram devices should not appear as physical storage."""

    fake_output = json.dumps({
        "blockdevices": [
            {
                "name": "sda",
                "size": "238.5G",
                "type": "disk",
                "model": "Samsung SSD",
                "tran": "sata",
                "children": []
            },
            {
                "name": "zram0",
                "size": "4G",
                "type": "disk",
                "model": None,
                "tran": None,
                "children": []
            }
        ]
    })

    monkeypatch.setattr(
        storage,
        "run_command",
        lambda *args, **kwargs: mock_result(fake_output)
    )

    result = storage.get_storage_info()

    assert result["available"] is True
    assert len(result["devices"]) == 1
    assert result["devices"][0]["name"] == "sda"
    assert all(
        not device["name"].startswith("zram")
        for device in result["devices"]
    )


import pytest


@pytest.mark.parametrize(
    "module,function",
    [
        (cpu, cpu.get_cpu_info),
        (memory, memory.get_memory_info),
        (storage, storage.get_storage_info),
        (gpu, gpu.get_gpu_info),
    ],
)
def test_hardware_command_failure(monkeypatch, module, function):
    """Every hardware detector should handle command failures."""

    monkeypatch.setattr(
        module,
        "run_command",
        lambda *args, **kwargs: mock_result(
            "",
            success=False,
            error="Command not found"
        )
    )

    result = function()

    assert result["available"] is False
    assert result["error"] == "Command not found"

def test_gpu_invalid_output(monkeypatch):
    monkeypatch.setattr(
        gpu,
        "run_command",
        lambda *args, **kwargs: mock_result("invalid GPU output")
    )

    result = gpu.get_gpu_info()

    assert result["available"] is False
    assert result["error"] == "Could not parse GPU information."

def test_gpu_two_gpus_do_not_crash(monkeypatch):
    out = (
        "NVIDIA GeForce RTX 5070, 12227, 6084, 5749, 620.85.02, 42.77, 0\n"
        "NVIDIA GeForce RTX 3060, 12288, 100, 12188, 620.85.02, 40.0, 5\n"
    )
    monkeypatch.setattr(gpu, "run_command", lambda *a, **k: mock_result(out))

    result = gpu.get_gpu_info()

    assert result["available"] is True
    assert result["gpu_count"] == 2
    assert result["name"] == "NVIDIA GeForce RTX 5070"
    assert result["gpus"][1]["name"] == "NVIDIA GeForce RTX 3060"


def test_gpu_falls_back_to_lspci_for_amd(monkeypatch):
    def fake(command, *a, **k):
        if command == "nvidia-smi":
            return mock_result("", success=False, error="nvidia-smi is not installed.")
        return mock_result(
            "00:02.0 Host bridge: Foo\n"
            "06:00.0 VGA compatible controller: Advanced Micro Devices, Inc. [AMD/ATI] Navi 22\n"
        )

    monkeypatch.setattr(gpu, "run_command", fake)

    result = gpu.get_gpu_info()

    assert result["available"] is True
    assert result["source"] == "lspci"
    assert "Navi 22" in result["name"]
    assert "cannot" in result["note"]
