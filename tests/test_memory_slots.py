from app.hardware import memory_slots
from app.hardware.memory_slots import parse_dmidecode
from app.core.command import CommandResult

DMI = """# dmidecode 3.6
Handle 0x0031, DMI type 16, 23 bytes
Physical Memory Array
\tLocation: System Board Or Motherboard
\tUse: System Memory
\tMaximum Capacity: 128 GB
\tNumber Of Devices: 4

Handle 0x0033, DMI type 17, 92 bytes
Memory Device
\tSize: 16 GB
\tLocator: DIMM_A1
\tType: DDR4
\tSpeed: 3200 MT/s
\tConfigured Memory Speed: 3200 MT/s

Handle 0x0035, DMI type 17, 92 bytes
Memory Device
\tSize: No Module Installed
\tLocator: DIMM_A2
\tType: Unknown

Handle 0x0037, DMI type 17, 92 bytes
Memory Device
\tSize: 16 GB
\tLocator: DIMM_B1
\tType: DDR4
\tSpeed: 3200 MT/s

Handle 0x0039, DMI type 17, 92 bytes
Memory Device
\tSize: No Module Installed
\tLocator: DIMM_B2
"""


def test_parse_slots_and_capacity():
    r = parse_dmidecode(DMI)

    assert r["available"] is True
    assert r["slots_total"] == 4
    assert r["slots_populated"] == 2
    assert r["slots_empty"] == 2
    assert r["installed_gib"] == 32.0
    assert r["max_capacity_gib"] == 128.0
    assert r["max_additional_gib"] == 96.0


def test_each_slot_reads_only_its_own_size():
    sizes = {m["locator"]: m["size_gib"] for m in parse_dmidecode(DMI)["modules"]}

    assert sizes == {"DIMM_A1": 16.0, "DIMM_B1": 16.0}


def test_mb_sizes_convert_to_gib():
    text = DMI.replace("Size: 16 GB\n\tLocator: DIMM_A1", "Size: 8192 MB\n\tLocator: DIMM_A1")

    assert parse_dmidecode(text)["modules"][0]["size_gib"] == 8.0


def test_no_devices_is_unavailable():
    assert parse_dmidecode("# dmidecode\n")["available"] is False


def test_without_root_says_so(monkeypatch):
    monkeypatch.setattr(
        memory_slots, "run_command",
        lambda *a, **k: CommandResult(success=False, stderr="sudo: a password is required"),
    )

    r = memory_slots.get_memory_slots()

    assert r["available"] is False
    assert "without root" in r["error"]
    assert "sudoers.d" in r["error"]
