
from app.hardware import cpu, memory, gpu, memory_slots, storage


def get_cpu_info() -> dict:
    """Retrieve CPU information."""
    return cpu.get_cpu_info()


def get_memory_info() -> dict:
    """Retrieve system memory information."""
    return memory.get_memory_info()


def get_memory_slots() -> dict:
    """Retrieve RAM slot layout and maximum capacity (needs root)."""
    return memory_slots.get_memory_slots()


def get_gpu_info() -> dict:
    """Retrieve GPU information."""
    return gpu.get_gpu_info()


def get_storage_info() -> dict:
    """Retrieve physical storage devices, excluding partitions."""

    data = storage.get_storage_info()

    if not data.get("available"):
        return data

    return {
        **data,
        "devices": [
            device
            for device in data.get("devices", [])
            if isinstance(device, dict)
            and device.get("type") == "disk"
        ],
    }


# Only these explicitly registered tools can be called by the LLM.
HARDWARE_TOOLS = {
    "get_cpu_info": get_cpu_info,
    "get_memory_info": get_memory_info,
    "get_gpu_info": get_gpu_info,
    "get_memory_slots": get_memory_slots,
    "get_storage_info": get_storage_info,
}


def execute_hardware_tool(tool_name: str) -> dict:
    """Execute an approved hardware tool by name."""

    if not isinstance(tool_name, str) or not tool_name:
        return {
            "success": False,
            "error": "Requested tool is not allowed.",
        }

    tool = HARDWARE_TOOLS.get(tool_name)

    if tool is None:
        return {
            "success": False,
            "error": "Requested tool is not allowed.",
        }

    try:
        result = tool()

        return {
            "success": True,
            "data": result,
        }

    except Exception as exc:
        return {
            "success": False,
            "error": f"Hardware tool execution failed: {exc}",
        }


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_cpu_info",
            "description": (
                "Get information about the system CPU, "
                "including model, architecture, cores, "
                "threads, and frequency."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_memory_info",
            "description": (
                "Get system RAM information, including "
                "total, used, free, and available memory."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_gpu_info",
            "description": (
                "Get GPU hardware information, including GPU name, "
                "total VRAM, driver version, current temperature in "
                "Celsius, and utilization percentage, for every GPU. "
                "All memory_*_mb values are in MiB. memory_total_mb is "
                "total VRAM, not free VRAM. Non-NVIDIA GPUs return the "
                "name only."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_memory_slots",
            "description": (
                "Get RAM slot layout: total slots, empty slots, installed "
                "modules, and the maximum supported capacity. Use this for "
                "questions about adding or upgrading RAM. May be "
                "unavailable without root permission."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_storage_info",
            "description": (
                "Get information about physical storage "
                "devices and their partitions."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]
