from app.core.command import run_command


def get_cpu_info() -> dict:

    result = run_command("lscpu")

    if not result.success:
        return {
            "available": False,
            "error": result.error or result.stderr
        }

    cpu_data = {}

    for line in result.stdout.splitlines():

        if ":" not in line:
            continue

        key, value = line.split(":", 1)

        cpu_data[key.strip()] = value.strip()

    return {
        "available": True,
        "model": cpu_data.get("Model name"),
        "architecture": cpu_data.get("Architecture"),
        "cores": cpu_data.get("Core(s) per socket"),
        "threads": cpu_data.get("CPU(s)"),
        "threads_per_core": cpu_data.get("Thread(s) per core"),
        "max_frequency": cpu_data.get("CPU max MHz"),
        "min_frequency": cpu_data.get("CPU min MHz"),
        "cache": cpu_data.get("L3 cache"),
    }