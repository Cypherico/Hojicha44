#!/usr/bin/env python3
"""Independently inspect the committed CAM package for the active candidate."""
import io
import json
import re
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_archive import checksums, digest, inventory, verify
from engineering_receipt import INPUTS, ROOT
from verify import check_hardware
from verify_cam import check_assembly, check_cam, usb_geometry

sys.path.insert(0, str(ROOT / "hardware"))
from qualification import integrated, read_register

# Release tooling and engineering notes can advance after a CAM cut. These
# inputs must still agree with the released design before calling it current.
# Preserve the published v0.7.6 binary set across tooling-only changes.
# Its archived build receipt has ELF digests, but the archive carries HEX only.
ISSUED_ARCHIVES = {"v0.7.6": "f52c7cf9a6a3c28f51a79d0b8c2b1279b2aa8d539a1edf205f1b1d3c0efb979a"}

DESIGN_FILES = ("firmware/", "hardware/case/", "hardware/layout/", "hardware/plate/",
                "hardware/pcb/integrated/kicad/", "hardware/pcb/integrated/footprints/",
                "hardware/pcb/integrated/routing/", "hardware/pcb/integrated/stackup.json",
                "hardware/pcb/integrated/design.py", "hardware/pcb/integrated/generate.py",
                "hardware/pcb/integrated/specctra.py", "hardware/pcb/kicad/",
                "hardware/spec/layout.yaml", "hardware/spec/electronics.yaml")


def snapshot(commit, paths):
    if len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
        raise ValueError("Invalid full source commit")
    if subprocess.run(["git", "merge-base", "--is-ancestor", commit, "HEAD"], cwd=ROOT).returncode:
        raise ValueError("Released source commit is outside this checkout's history")
    # Read blobs through Git; no checkout, source overwrite or timestamp-dependent hashes.
    try:
        data = subprocess.check_output(["git", "archive", commit, "--", *paths], cwd=ROOT,
                                       stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as error:
        raise ValueError("Archived source inventory cannot be read at the claimed Git commit") from error
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        return {member.name: digest(archive.extractfile(member).read())
                for member in archive if member.isfile()}


def verify_firmware_receipt(build, expected_dependencies):
    if build["dependencies"] != expected_dependencies:
        raise ValueError("Archived firmware dependency lock differs from reviewed source")
    for target in build["targets"]:
        reset = target["target"] == "settings_reset"
        half = "either" if reset else target["target"].removeprefix("hojicha44_")
        if (target["board"], target["programmer"], target["programmer_half"]) != (
                "hojicha44_integrated", "SWD nRF52840", half):
            raise ValueError("Archived firmware board or programming identity differs")
        expected_files = {"zephyr/.config", "zephyr/include/generated/autoconf.h",
                          "zephyr/zephyr.dts", "zephyr/zmk.elf", "CMakeCache.txt"}
        if not reset:
            expected_files.add("input.keymap")
        resolved = target["resolved_build_files"]
        if set(resolved) != expected_files or any(
                not re.fullmatch(r"[a-f0-9]{64}", sha) for sha in resolved.values()):
            raise ValueError("Archived firmware receipt lacks exact resolved-build evidence")


def verify_sources(files, candidate, register):
    engineering = json.loads(files["ENGINEERING-RECEIPT.json"])
    if engineering["source_revision"] != candidate:
        raise ValueError("Archived candidate differs from the active candidate")
    source = snapshot(engineering["base_commit"], INPUTS)
    if engineering["source_sha256"] != source:
        raise ValueError("Archived engineering source inventory differs from its Git commit")
    # Inspect the entire inventory, including removed and newly tracked design inputs.
    current = snapshot(subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), INPUTS)
    def design(items):
        return {name: value for name, value in items.items() if name.startswith(DESIGN_FILES)
                and Path(name).suffix not in {".md"}}
    if design(current) != design(source):
        raise ValueError("Current PCB, mechanical or firmware design differs from the archived cut")
    firmware = json.loads(files["Firmware/SOURCE.json"])
    if firmware["sources"] != snapshot(firmware["commit"], ("firmware",)):
        raise ValueError("Archived firmware source inventory differs from its Git commit")
    if firmware["sources"] != {name: sha for name, sha in source.items() if name.startswith("firmware/")}:
        raise ValueError("Archived firmware belongs to different engineering inputs")
    lock = subprocess.check_output(
        ["git", "show", f'{firmware["commit"]}:firmware/integrated-west-lock.json'], cwd=ROOT)
    verify_firmware_receipt(json.loads(files["Firmware/BUILD-RECEIPT.json"]), json.loads(lock))
    issued_register = json.loads(files["Verification/qualification.json"])
    if (digest(files["Verification/qualification.json"]) != source["hardware/spec/qualification.json"]
            or integrated(issued_register, candidate) != integrated(register, candidate)):
        raise ValueError("Archived qualification differs from the governing register")
    issued_holds = issued_register["integrated_development"]
    current_holds = register["integrated_development"]
    for key in ("audit_holds", "blockers"):
        if issued_holds[key] != current_holds[key]:
            raise ValueError(f"Current {key} differs from the issued candidate holds")
    return source


def verify_mechanical(files, source):
    for folder, prefix in (("Enclosure", "hardware/case/print/integrated/"),
                           ("Plate", "hardware/plate/integrated/")):
        actual = {prefix + name.removeprefix(f"Mechanical/{folder}/"): digest(data)
                  for name, data in files.items() if name.startswith(f"Mechanical/{folder}/")}
        expected = {name: sha for name, sha in source.items() if name.startswith(prefix)}
        if not expected or actual != expected:
            raise ValueError(f"Archived {folder} files differ from the committed CAD exports")


def inspect_outputs(files, candidate, source):
    verify_mechanical(files, source)
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        for name, data in files.items():
            if name.startswith(("KiCad/", "PCBA/", "Bare-PCB/")):
                path = root / name
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(data)
        for half in ("Left", "Right"):
            stem = f"Hojicha44-Integrated-{half}"
            for suffix in ("kicad_sch", "kicad_pro"):
                name = f"{stem}.{suffix}"
                if digest(files[f"KiCad/{name}"]) != source[f"hardware/pcb/integrated/kicad/{name}"]:
                    raise ValueError(f"{half}: archived {suffix} differs from committed design")
            for drawing in ("substrate", "PCB-finished-max"):
                data = files[f"Mechanical/{stem}-{drawing}.step"]
                if not data.startswith(b"ISO-10303-21;") or not data.rstrip().endswith(b"END-ISO-10303-21;"):
                    raise ValueError(f"{half}: invalid PCB mechanical {drawing} export")
            boards = root / "KiCad"
            cam = root / "Bare-PCB" / half
            check_hardware(boards, half, candidate.removeprefix("v"))
            usb_geometry(boards / f"{stem}.kicad_pcb")
            check_cam(cam, stem, half, candidate.removeprefix("v"))
            check_assembly(boards / stem, root / "PCBA" / half, half, cam)
            print(f"{half}: archived schematic, PCB, CAM, drills, paste, placement and BOM verified")


def verify_outer_digest(path, candidate):
    actual = digest(path.read_bytes())
    if checksums(path.with_suffix(".zip.sha256").read_text()) != {path.name: actual}:
        raise ValueError("Released archive differs from its SHA-256 sidecar")
    if candidate not in ISSUED_ARCHIVES:
        raise ValueError("Current candidate lacks an independently pinned issued archive")
    if actual != ISSUED_ARCHIVES[candidate]:
        raise ValueError("Archive differs from the originally issued binary package")


def main():
    register = read_register()
    candidate = register["integrated_development"]["candidate"]
    integrated(register, candidate, require_actions=True)
    name = f"Hojicha44-{candidate}-engineering-CAM"
    path = ROOT / "hardware/pcb/releases" / candidate / f"{name}.zip"
    verify_outer_digest(path, candidate)
    with ZipFile(path) as archive:
        files = inventory(archive, name + "/")
    count = verify(files)
    source = verify_sources(files, candidate, register)
    inspect_outputs(files, candidate, source)
    print(f"{candidate}: {count} payloads and nine firmware images verified at the committed cut")


if __name__ == "__main__":
    main()
