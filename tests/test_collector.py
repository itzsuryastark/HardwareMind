
from app.hardware import collector


def test_hardware_snapshot_collection(monkeypatch):
    monkeypatch.setattr(
        collector.cpu,
        "get_cpu_info",
        lambda: {
            "available": True,
            "model": "AMD Ryzen 7 5800X",
            "cores": "8",
            "threads": "16",
        },
    )

    monkeypatch.setattr(
        collector.memory,
        "get_memory_info",
        lambda: {
            "available": True,
            "total_bytes": 33542881280,
            "used_bytes": 3967074304,
            "free_bytes": 27453177856,
            "shared_bytes": 35889152,
            "available_bytes": 29575806976,
        },
    )

    monkeypatch.setattr(
        collector.storage,
        "get_storage_info",
        lambda: {
            "available": True,
            "devices": [],
        },
    )

    monkeypatch.setattr(
        collector.gpu,
        "get_gpu_info",
        lambda: {
            "available": True,
            "name": "NVIDIA GeForce RTX 5070",
            "memory_total_mb": 12227,
            "driver_version": "620.85.02",
            "temperature_c": 45.56,
            "utilization_percent": 0,
        },
    )

    snapshot = collector.get_hardware_snapshot()

    assert snapshot.cpu.available is True
    assert snapshot.memory.available is True
    assert snapshot.storage.available is True
    assert snapshot.gpu.available is True


def test_gpu_failure_does_not_affect_other_components(monkeypatch):
    monkeypatch.setattr(
        collector.cpu,
        "get_cpu_info",
        lambda: {"available": True, "model": "AMD Ryzen 7 5800X"},
    )

    monkeypatch.setattr(
        collector.memory,
        "get_memory_info",
        lambda: {"available": True},
    )

    monkeypatch.setattr(
        collector.storage,
        "get_storage_info",
        lambda: {"available": True, "devices": []},
    )

    monkeypatch.setattr(
        collector.gpu,
        "get_gpu_info",
        lambda: {
            "available": False,
            "error": "nvidia-smi is not installed.",
        },
    )

    snapshot = collector.get_hardware_snapshot()

    assert snapshot.cpu.available is True
    assert snapshot.memory.available is True
    assert snapshot.storage.available is True
    assert snapshot.gpu.available is False
    assert snapshot.gpu.error == "nvidia-smi is not installed."


def test_detector_exception_does_not_crash_snapshot(monkeypatch):
    def failing_detector():
        raise RuntimeError("Unexpected detection error")

    monkeypatch.setattr(
        collector.cpu,
        "get_cpu_info",
        failing_detector,
    )

    monkeypatch.setattr(
        collector.memory,
        "get_memory_info",
        lambda: {"available": True},
    )

    monkeypatch.setattr(
        collector.storage,
        "get_storage_info",
        lambda: {"available": True, "devices": []},
    )

    monkeypatch.setattr(
        collector.gpu,
        "get_gpu_info",
        lambda: {"available": False, "error": "GPU unavailable"},
    )

    snapshot = collector.get_hardware_snapshot()

    assert snapshot.cpu.available is False
    assert "Unexpected detection error" in snapshot.cpu.error
    assert snapshot.memory.available is True
