
import pytest

from pydantic import ValidationError

from app.schemas.hardware import (
    CPUInfo,
    MemoryInfo,
    GPUInfo,
    StorageInfo,
    HardwareSnapshot,
)



def test_gpu_schema():
    gpu = GPUInfo(
        available=True,
        name="NVIDIA GeForce RTX 5070",
        memory_total_mb=12227,
        memory_used_mb=6084,
        memory_free_mb=5749,
        driver_version="620.85.02",
        temperature_c=42.77,
        utilization_percent=0,
    )

    assert gpu.available is True
    assert gpu.memory_total_mb == 12227
    assert gpu.memory_used_mb == 6084
    assert gpu.memory_free_mb == 5749
    assert gpu.temperature_c == 42.77



def test_memory_schema():
    memory = MemoryInfo(
        available=True,
        total_bytes=33542881280,
        used_bytes=3967074304,
        free_bytes=27453177856,
        shared_bytes=35889152,
        available_bytes=29575806976,
    )

    assert memory.total_bytes == 33542881280


def test_cpu_schema():
    cpu = CPUInfo(
        available=True,
        model="AMD Ryzen 7 5800X 8-Core Processor",
        architecture="x86_64",
        cores="8",
        threads="16",
        threads_per_core="2",
        max_frequency="5363.0771",
    )

    assert cpu.cores == 8
    assert cpu.threads == 16
    assert cpu.max_frequency == 5363.0771


def test_storage_schema():
    storage = StorageInfo(
        available=True,
        devices=[
            {
                "name": "nvme0n1",
                "size": "931.5G",
                "type": "disk",
                "model": "WD_BLACK SN7100 1TB",
                "tran": "nvme",
                "children": [
                    {
                        "name": "nvme0n1p1",
                        "size": "16M",
                        "type": "part",
                    }
                ],
            }
        ],
    )

    assert storage.devices[0].name == "nvme0n1"
    assert storage.devices[0].children[0].name == "nvme0n1p1"


def test_invalid_gpu_data():
    with pytest.raises(ValidationError):
        GPUInfo(
            available=True,
            name="NVIDIA RTX",
            memory_total_mb="not a number",
        )


def test_complete_hardware_snapshot():
    snapshot = HardwareSnapshot(
        cpu=CPUInfo(available=True),
        memory=MemoryInfo(available=True),
        storage=StorageInfo(available=True),
        gpu=GPUInfo(available=False, error="GPU unavailable"),
    )

    assert snapshot.cpu.available is True
    assert snapshot.gpu.available is False
