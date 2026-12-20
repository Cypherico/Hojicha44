"""Validate the integrated release register without inferring physical approval."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "hardware/spec/qualification.json"

# Prerequisites are explicit. For example, enclosure qualification requires
# assembled hardware but can be investigated using an inert pack surrogate.
DEPENDENCIES = {
    "technical_cam_review": (),
    "bare_pcb_fabrication": ("technical_cam_review",),
    "unpowered_pcba": ("bare_pcb_fabrication",),
    "usb_only_startup": ("unpowered_pcba",),
    "battery_simulator_operation": ("usb_only_startup",),
    "live_cell_operation": ("battery_simulator_operation",),
    "complete_mechanical_assembly": ("unpowered_pcba",),
    "engineering_prototype_qualification": ("live_cell_operation", "complete_mechanical_assembly"),
    "pilot_production": ("engineering_prototype_qualification",),
    "commercial_distribution": ("pilot_production",),
}

ALIASES = {
    "first_article_fabrication": "bare_pcb_fabrication",
    "engineering_pcba": "unpowered_pcba",
    "controlled_powered_bringup": "usb_only_startup",
    "battery_simulator_operation": "battery_simulator_operation",
    "live_cell_operation": "live_cell_operation",
    "complete_sample_assembly": "complete_mechanical_assembly",
    "pilot": "pilot_production",
    "public_distribution": "commercial_distribution",
}


def read_register(path=REGISTER):
    def unique_keys(pairs):
        data = {}
        for key, value in pairs:
            if key in data:
                raise ValueError(f"{path}: duplicate qualification key {key}")
            data[key] = value
        return data

    return json.loads(path.read_text(), object_pairs_hook=unique_keys)


def verify_evidence(record, gate, revision, root):
    if set(record) != {"candidate", "reviewed_by", "path", "sha256"} or record["candidate"] != revision:
        raise ValueError(f"{gate}: approval evidence must identify the exact candidate")
    if not isinstance(record["reviewed_by"], str) or not record["reviewed_by"].strip():
        raise ValueError(f"{gate}: missing independent reviewer")
    path = (root / record["path"]).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"{gate}: evidence file missing or outside repository")
    if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError(f"{gate}: evidence checksum mismatch")


def blockers_for(entries, key):
    items = entries.get(key)
    if not isinstance(items, list) or len(items) != len(set(items)) or any(
            not re.fullmatch(r"[A-Z][A-Z0-9-]*", item) for item in items):
        raise ValueError(f"{key}: missing or invalid blocker list")
    return items


def verify_blocker_actions(data, root):
    actions = data.get("blocker_actions", {})
    expected = {code for gate in data["audit_holds"]
                for code in blockers_for(data["audit_holds"], gate)}
    if actions.keys() != expected:
        raise ValueError("Each open audit hold requires an owner and closure record")
    for code, row in actions.items():
        if (set(row) != {"severity", "owner", "evidence", "action", "closure"}
                or not all(isinstance(value, str) and value.strip() for value in row.values())
                or row["severity"] not in {"critical", "major", "minor"}):
            raise ValueError(f"{code}: invalid blocker ownership or acceptance record")
        evidence = (root / row["evidence"]).resolve()
        if not evidence.is_relative_to(root.resolve()) or not evidence.is_file():
            raise ValueError(f"{code}: blocker evidence is unavailable")


def integrated(register, candidate, root=ROOT, *, require_actions=False):
    data = register["integrated_development"]
    if data.get("candidate") != candidate or candidate == register.get("candidate"):
        raise ValueError(f"{candidate}: expected the explicit current integrated candidate")
    gates = data["release_gates"]
    holds = data["audit_holds"]
    evidence = data.get("approval_evidence", {})
    if set(gates) != set(DEPENDENCIES) or set(holds) != set(gates) - {"technical_cam_review"}:
        raise ValueError("Integrated qualification must account for each gate and blocker list")
    if set(evidence) - (set(gates) - {"technical_cam_review"}):
        raise ValueError("Unknown approved gate or inappropriate CAM approval")
    if gates["technical_cam_review"] not in {"no_go", "permitted_with_exceptions"}:
        raise ValueError("Technical CAM review must carry the candidate exceptions")
    historical_keys = {**ALIASES, "simulator_fault_and_charge_tests": "battery_simulator_operation"}
    if set(data["blockers"]) - set(historical_keys):
        raise ValueError("Unknown integrated blocker key")
    for key in data["blockers"]:
        if set(blockers_for(data["blockers"], key)) - data["criteria"].keys():
            raise ValueError(f"{key}: undefined qualification criterion")
    for key, gate in ALIASES.items():
        if data.get(key) != ("qualified" if gates[gate] == "qualified" else "blocked"):
            raise ValueError(f"{key}: compatibility field contradicts {gate}")
    for gate, requirements in DEPENDENCIES.items():
        if gate == "technical_cam_review":
            continue
        state = gates[gate]
        if state not in {"no_go", "qualified"}:
            raise ValueError(f"{gate}: unsupported status {state!r}")
        listed = [key for key, mapped in historical_keys.items() if mapped == gate]
        has_blockers = bool(blockers_for(holds, gate)) or any(
            blockers_for(data["blockers"], key) for key in listed)
        prerequisites_met = all(
            gates[requirement] == ("permitted_with_exceptions" if requirement == "technical_cam_review"
                                   else "qualified") for requirement in requirements)
        if state == "no_go":
            if gate in evidence or (not has_blockers and prerequisites_met):
                raise ValueError(f"{gate}: contradictory hold or missing reason")
            continue
        if has_blockers or gate not in evidence:
            raise ValueError(f"{gate}: qualification has open blockers or missing evidence")
        for requirement in requirements:
            allowed = "permitted_with_exceptions" if requirement == "technical_cam_review" else "qualified"
            if gates[requirement] != allowed:
                raise ValueError(f"{gate}: prerequisite {requirement} is held")
        verify_evidence(evidence[gate], gate, candidate, root)
    if require_actions or "blocker_actions" in data:
        verify_blocker_actions(data, root)
    return gates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate")
    parser.add_argument("--register", type=Path, default=REGISTER)
    parser.add_argument("--require", choices=tuple(DEPENDENCIES))
    args = parser.parse_args()
    gates = integrated(read_register(args.register), args.candidate)
    if args.require and gates[args.require] not in {"qualified", "permitted_with_exceptions"}:
        raise SystemExit(f"{args.candidate}: {args.require} is held")
    print(json.dumps(gates, indent=2))


if __name__ == "__main__":
    main()
