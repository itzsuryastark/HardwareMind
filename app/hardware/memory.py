from app.core.command import run_command


def get_memory_info() -> dict:

    result = run_command("free")

    if not result.success:
        return {
            "available": False,
            "error": result.error or result.stderr
        }

    lines = result.stdout.splitlines()

    for line in lines:

        if line.startswith("Mem:"):

            values = line.split()

            return {
                "available": True,
                "total_bytes": int(values[1]),
                "used_bytes": int(values[2]),
                "free_bytes": int(values[3]),
                "shared_bytes": int(values[4]),
                "available_bytes": int(values[6]),
            }

    return {
        "available": False,
        "error": "Memory information unavailable."
    }