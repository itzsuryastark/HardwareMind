
import csv

from app.core.command import run_command


def get_gpu_info() -> dict:
    """Retrieve NVIDIA GPU information."""

    result = run_command("nvidia-smi")

    if not result.success:
        return {
            "available": False,
            "error": result.error or result.stderr,
        }

    try:
        reader = csv.reader([result.stdout.strip()])
        values = next(reader)

        if len(values) != 7:
            raise ValueError("Unexpected GPU output format.")

        return {
            "available": True,
            "name": values[0].strip(),
            "memory_total_mb": int(values[1].strip()),
            "memory_used_mb": int(values[2].strip()),
            "memory_free_mb": int(values[3].strip()),
            "driver_version": values[4].strip(),
            "temperature_c": float(values[5].strip()),
            "utilization_percent": int(values[6].strip()),
        }

    except (ValueError, IndexError, StopIteration):
        return {
            "available": False,
            "error": "Could not parse GPU information.",
        }
