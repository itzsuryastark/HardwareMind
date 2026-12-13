
import json

from app.core.command import run_command


def get_storage_info() -> dict:
    """Detect physical storage devices and their partitions."""

    result = run_command("lsblk")

    if not result.success:
        return {
            "available": False,
            "error": result.error or result.stderr
        }

    try:
        data = json.loads(result.stdout)

        devices = data.get("blockdevices", [])

        # Exclude zram devices because they use compressed RAM,
        # not physical storage.
        physical_devices = [
            device
            for device in devices
            if not device.get("name", "").startswith("zram")
        ]

        return {
            "available": True,
            "devices": physical_devices
        }

    except json.JSONDecodeError:
        return {
            "available": False,
            "error": "Could not parse storage information."
        }
