
from collections.abc import Callable
from typing import TypeVar

from pydantic import BaseModel

from app.hardware import cpu, memory, storage, gpu

from app.schemas.hardware import (
    CPUInfo,
    MemoryInfo,
    StorageInfo,
    GPUInfo,
    HardwareSnapshot,
)


T = TypeVar("T", bound=BaseModel)


def collect_component(
    detector: Callable[[], dict],
    schema: type[T],
) -> T:
    """Run a detector and validate its output independently."""

    try:
        data = detector()
        return schema.model_validate(data)

    except Exception as exc:
        return schema(
            available=False,
            error=f"Hardware detection failed: {exc}"
        )


def get_hardware_snapshot() -> HardwareSnapshot:
    """Collect and validate information from all hardware components."""

    return HardwareSnapshot(
        cpu=collect_component(cpu.get_cpu_info, CPUInfo),
        memory=collect_component(memory.get_memory_info, MemoryInfo),
        storage=collect_component(storage.get_storage_info, StorageInfo),
        gpu=collect_component(gpu.get_gpu_info, GPUInfo),
    )
