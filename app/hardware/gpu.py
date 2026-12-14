import re

from app.core.command import run_command


NVIDIA_FIELDS = 7

# lspci lines for display adapters, e.g.
# "06:00.0 VGA compatible controller: Advanced Micro Devices ..."
LSPCI_GPU = re.compile(
    r"^\S+\s+(?:VGA compatible controller|3D controller|Display controller):\s*(.+)$",
    re.IGNORECASE,
)


def _parse_nvidia(stdout: str) -> list[dict]:
    """Parse one CSV line per GPU from nvidia-smi."""

    gpus = []

    for line in stdout.strip().splitlines():
        values = [v.strip() for v in line.split(",")]

        if len(values) != NVIDIA_FIELDS:
            raise ValueError("Unexpected GPU output format.")

        gpus.append(
            {
                "name": values[0],
                "memory_total_mb": int(values[1]),
                "memory_used_mb": int(values[2]),
                "memory_free_mb": int(values[3]),
                "driver_version": values[4],
                "temperature_c": float(values[5]),
                "utilization_percent": int(values[6]),
            }
        )

    if not gpus:
        raise ValueError("No GPU rows returned.")

    return gpus


def _lspci_fallback() -> list[dict]:
    """Names of GPUs from lspci (works for AMD, Intel and NVIDIA)."""

    result = run_command("lspci")

    if not result.success:
        return []

    gpus = []

    for line in result.stdout.splitlines():
        match = LSPCI_GPU.match(line.strip())

        if match:
            gpus.append({"name": match.group(1).strip()})

    return gpus


def get_gpu_info() -> dict:
    """Retrieve GPU information (full detail for NVIDIA, names for others)."""

    result = run_command("nvidia-smi")

    if not result.success:
        fallback = _lspci_fallback()

        if fallback:
            return {
                "available": True,
                "source": "lspci",
                "gpu_count": len(fallback),
                "name": fallback[0]["name"],
                "gpus": fallback,
                "note": (
                    "nvidia-smi is not available, so only the GPU name "
                    "is known. VRAM, temperature and utilization cannot "
                    "be determined."
                ),
            }

        return {
            "available": False,
            "error": result.error or result.stderr,
        }

    try:
        gpus = _parse_nvidia(result.stdout)

    except (ValueError, IndexError):
        return {
            "available": False,
            "error": "Could not parse GPU information.",
        }

    # The flat fields describe the first GPU; `gpus` lists every GPU.
    return {
        "available": True,
        "source": "nvidia-smi",
        "gpu_count": len(gpus),
        **gpus[0],
        "gpus": gpus,
    }
