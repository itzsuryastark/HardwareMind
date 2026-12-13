
from pydantic import BaseModel, ConfigDict, Field


class HardwareBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    available: bool
    error: str | None = None


class CPUInfo(HardwareBase):
    model: str | None = None
    architecture: str | None = None
    cores: int | None = None
    threads: int | None = None
    threads_per_core: int | None = None
    max_frequency: float | None = None
    min_frequency: float | None = None
    cache: str | None = None


class MemoryInfo(HardwareBase):
    total_bytes: int | None = None
    used_bytes: int | None = None
    free_bytes: int | None = None
    shared_bytes: int | None = None
    available_bytes: int | None = None


class StorageDevice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    size: str
    type: str
    model: str | None = None
    tran: str | None = None
    children: list["StorageDevice"] = Field(default_factory=list)


class StorageInfo(HardwareBase):
    devices: list[StorageDevice] = Field(default_factory=list)



class GPUInfo(HardwareBase):
    name: str | None = None
    memory_total_mb: int | None = None
    memory_used_mb: int | None = None
    memory_free_mb: int | None = None
    driver_version: str | None = None
    temperature_c: float | None = None
    utilization_percent: int | None = None



class HardwareSnapshot(BaseModel):
    """Complete snapshot of the machine's hardware."""

    model_config = ConfigDict(extra="forbid")

    cpu: CPUInfo
    memory: MemoryInfo
    storage: StorageInfo
    gpu: GPUInfo
