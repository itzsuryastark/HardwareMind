import re

from app.core.command import run_command


SUDOERS_HINT = (
    "Reading RAM slots needs root. Allow exactly one command with: "
    "echo \"$USER ALL=(root) NOPASSWD: /usr/bin/dmidecode -t memory\" "
    "| sudo tee /etc/sudoers.d/hardwaremind"
)

_SIZE = re.compile(r"^(\d+(?:\.\d+)?)\s*(kB|MB|GB|TB)$", re.IGNORECASE)
_TO_GIB = {"kb": 1 / 1024**2, "mb": 1 / 1024, "gb": 1.0, "tb": 1024.0}


def _to_gib(text: str | None) -> float | None:
    """'16 GB' -> 16.0 (dmidecode prints binary units with decimal labels)."""

    match = _SIZE.match((text or "").strip())

    if not match:
        return None

    return round(float(match.group(1)) * _TO_GIB[match.group(2).lower()], 2)


def _fields(block: str) -> tuple[str, dict[str, str]]:
    """Return (title, first-occurrence 'Key: Value' map) for one block."""

    lines = [line.strip() for line in block.splitlines() if line.strip()]
    start = next(
        (i for i, line in enumerate(lines) if line.startswith("Handle ")),
        None,
    )

    if start is None or start + 1 >= len(lines):
        return "", {}

    title = lines[start + 1]
    fields: dict[str, str] = {}

    for line in lines[start + 2:]:
        key, sep, value = line.partition(":")

        if sep and key not in fields:
            fields[key.strip()] = value.strip()

    return title, fields


def parse_dmidecode(text: str) -> dict:
    """Parse `dmidecode -t memory`. Each block only reads its own fields."""

    arrays = []
    modules = []

    for block in re.split(r"\n\s*\n", text):
        title, fields = _fields(block)

        if title == "Physical Memory Array":
            arrays.append(fields)

        elif title == "Memory Device":
            modules.append(fields)

    if not modules:
        return {
            "available": False,
            "error": "No memory slot information found in dmidecode output.",
        }

    installed = []

    for fields in modules:
        size = _to_gib(fields.get("Size"))

        if size:
            installed.append(
                {
                    "locator": fields.get("Locator"),
                    "size_gib": size,
                    "type": fields.get("Type"),
                    "speed": fields.get("Configured Memory Speed")
                    or fields.get("Speed"),
                }
            )

    installed_gib = round(sum(m["size_gib"] for m in installed), 2)
    max_values = [_to_gib(a.get("Maximum Capacity")) for a in arrays]
    max_capacity = (
        round(sum(v for v in max_values if v), 2)
        if any(max_values)
        else None
    )

    return {
        "available": True,
        "slots_total": len(modules),
        "slots_populated": len(installed),
        "slots_empty": len(modules) - len(installed),
        "installed_gib": installed_gib,
        "max_capacity_gib": max_capacity,
        "max_additional_gib": (
            round(max(max_capacity - installed_gib, 0), 2)
            if max_capacity is not None
            else None
        ),
        "modules": installed,
        "note": (
            "Maximum capacity is what the firmware reports. The real "
            "limit also depends on the CPU and motherboard, so confirm "
            "with the board manual."
        ),
    }


def get_memory_slots() -> dict:
    """Read RAM slot count and maximum capacity via sudo dmidecode."""

    result = run_command("dmidecode")

    if not result.success:
        return {
            "available": False,
            "error": (
                "Cannot determine RAM slots or maximum capacity without "
                "root permission. " + SUDOERS_HINT
            ),
        }

    return parse_dmidecode(result.stdout)
