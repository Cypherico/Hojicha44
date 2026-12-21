"""Export the three recipient-specific v0.7.6 technical review bundles."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from check_released_candidate import (
    ROOT, inventory, verify, verify_outer_digest, verify_sources,
)
from qualification import integrated, read_register

INTEGRATED = "hardware/pcb/integrated"
EVIDENCE = f"{INTEGRATED}/evidence/v0.7.6"
ASSEMBLY = f"{INTEGRATED}/assembly"
BATTERY_SPEC = "hardware/spec/integrated-battery-enquiry.md"


def entry_files(names, prefix=""):
    return [f"{prefix}/{name}" if prefix else name for name in names.split()]


def write_bundle(destination, heading, start, request, receipt, members):
    cover = (f"# Hojicha44 {receipt['candidate']} — {heading}\n\n"
             f"{request}\n\nStart with [{Path(start).name}]({start}). "
             "Refer to REVISION.json for the issued cut, handoff commit and separate release gates. "
             "SHA256SUMS covers every other member.\n")
    entries = {"README.md": cover.encode(),
               "REVISION.json": (json.dumps(receipt, indent=2) + "\n").encode(), **members}
    entries["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(entries.items())
    ).encode()
    with ZipFile(destination, "x", compression=ZIP_DEFLATED) as archive:
        for name, contents in sorted(entries.items()):
            archive.writestr(ZipInfo(name), contents, compress_type=ZIP_DEFLATED)


def export(output):
    register = read_register()
    candidate = register["integrated_development"]["candidate"]
    if candidate != "v0.7.6":
        raise ValueError("Update the handoff checklist and file selection for the new candidate")
    gates = integrated(register, candidate, require_actions=True)
    stem = f"Hojicha44-{candidate}-engineering-CAM"
    archive_path = ROOT / f"hardware/pcb/releases/{candidate}/{stem}.zip"
    verify_outer_digest(archive_path, candidate)
    with ZipFile(archive_path) as archive:
        issued = inventory(archive, stem + "/")
    verify(issued)
    verify_sources(issued, candidate, register)
    engineering = json.loads(issued["ENGINEERING-RECEIPT.json"])
    receipt = {
        "candidate": candidate,
        "issued_design_commit": engineering["base_commit"],
        "issued_archive_sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
        "handoff_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "release_gates": gates,
    }
    register_path = "hardware/spec/qualification.json"
    electrical = entry_files(
        "PROTECTION-REVIEW.md bounded.json vendor-replay.json vendor-integrator-replay.json "
        "guard-model-screen.json guard-limits.json refined-16nh.json", EVIDENCE)
    electrical += entry_files("FIRST-ARTICLE.md", ASSEMBLY) + [register_path]
    battery = [BATTERY_SPEC, f"{EVIDENCE}/shallow-clearance.json"]
    battery += entry_files(
        "README.md clearance.json Left-LiPol-section.svg Right-LiPol-section.svg "
        "Left-inert-battery-gauge.stl Right-inert-battery-gauge.stl",
        f"{EVIDENCE}/deeper-pocket-trial")
    battery += entry_files("Left-LiPol-section.svg Right-LiPol-section.svg", EVIDENCE)
    battery += entry_files("Left-inert-battery-gauge.stl Right-inert-battery-gauge.stl",
                           "hardware/case/print/integrated/gauges")
    fabrication = entry_files("ENQUIRY.md JLCPCB-ORDER.md TRAVELLER.md FIRST-ARTICLE.md", ASSEMBLY)
    fabrication += [register_path, f"{INTEGRATED}/stackup.json",
                    str(archive_path.relative_to(ROOT)), str(archive_path.with_suffix(".zip.sha256").relative_to(ROOT))]
    if subprocess.check_output(["git", "status", "--porcelain", "--", *electrical, *battery, *fabrication],
                               cwd=ROOT, text=True).strip():
        raise ValueError("Commit changed handoff files before exporting a revision receipt")

    output.mkdir(parents=True, exist_ok=True)
    circuit = {name: data for name, data in issued.items() if name.startswith("KiCad/")}
    for slug, heading, start, request, selected, extra in (
        ("electrical-review", "independent electrical review", electrical[0],
         "Return signed fault coverage and fixture limits. Review only. Routing and powered work remain held.",
         electrical, circuit),
        ("battery-enquiry", "battery supplier enquiry", battery[0],
         "Quote the exact protected, factory-NTC and keyed pack. Return signed finished/aged drawings and inert harness samples.",
         battery, {}),
        ("pcb-pcba-review", "PCB and PCBA technical review", fabrication[0],
         "Return marked previews, process details and separate quotations. Exception-only CAM review is permitted.",
         fabrication, {}),
    ):
        members = {name: (ROOT / name).read_bytes() for name in selected} | extra
        write_bundle(output / f"Hojicha44-{candidate}-{slug}.zip", heading, start, request, receipt, members)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    export(parser.parse_args().output)
