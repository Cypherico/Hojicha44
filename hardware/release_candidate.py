#!/usr/bin/env python3
"""Validate and package the exact Hojicha44 engineering-candidate artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "media/renders"))
from asset_gate import hashes, verify
sys.path.insert(0, str(ROOT / "firmware"))
from source_receipt import receipt
from qualification import integrated, read_register

HALVES = ("Left", "Right")
STUDIO = {
    "bright": ("hero", "top", "exploded", "orbit_02", "orbit_08"),
    "dark": ("hero", "top", "orbit_02", "orbit_08"),
    "env": ("mat",),
    "play/bright": ("hero",),
    "artisan/bright": ("artisan",),
}
RENDER_OUTPUTS = [
    *(f"{setup}/{shot}.png" for setup, shots in STUDIO.items() for shot in shots),
    *(f"pcb/Hojicha44-{half}-{shot}.png" for half in HALVES
      for shot in ("top", "bottom", "populated-iso")),
]
PREVIEW_OUTPUTS = [f"previews/{name}.webp" for name in (
    "base-keymap", "hero-bright", "exploded-bright", "top-bright", "hero-dark", "hero-play")]
FIRMWARE_OUTPUTS = [
    *(f"{variant}/hojicha44_{half.lower()}.uf2"
      for variant in ("mac_left", "mac_right", "win_left", "win_right")
      for half in HALVES),
    "settings_reset.uf2",
]


def verify_uf2(path):
    data = path.read_bytes()
    if not data or len(data) % 512:
        raise ValueError(f"{path}: incorrect UF2 length")
    total = len(data) // 512
    seen = set()
    addresses = set()
    for offset in range(0, len(data), 512):
        magic0, magic1, flags, address, size, index, count, family = struct.unpack_from(
            "<8I", data, offset)
        end, = struct.unpack_from("<I", data, offset + 508)
        if ((magic0, magic1, end) != (0x0A324655, 0x9E5D5157, 0x0AB16F30)
                or not flags & 0x2000 or family != 0xADA52840
                or count != total or index >= total or index in seen
                or size != 256 or address % size or address in addresses or address < 0x26000
                or address + size > 0xEC000):
            raise ValueError(f"{path}: invalid nRF52840 UF2 block at {offset}")
        seen.add(index)
        addresses.add(address)


def tracked_sources():
    names = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "hardware", "firmware", "media/renders", "tests", ".github/workflows", "package.json",
         "package-lock.json"],
        cwd=ROOT).decode().split("\0")
    return [Path(name) for name in names if name and not name.startswith((
        "hardware/pcb/releases/", "hardware/case/print/", "media/renders/output/"))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-bundle", action="store_true",
                        help="package verified fabrication and firmware for review, without presentation renders")
    candidate = parser.add_mutually_exclusive_group()
    candidate.add_argument("--candidate", help="Explicit design revision (defaults to historical carrier)")
    candidate.add_argument("--candidate-from-register", action="store_true",
                           help="use the integrated development candidate from the register")
    parser.add_argument("--static", action="store_true", help="verify committed fabrication manifests only")
    parser.add_argument("--firmware", type=Path)
    parser.add_argument("--firmware-build-log", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--case-build", type=Path)
    args = parser.parse_args()
    from pcb import make_release  # imported via this script's hardware directory

    tag = "v" + make_release.spec_version()
    qualification = read_register()
    if args.candidate_from_register:
        args.candidate = qualification["integrated_development"]["candidate"]
        if args.candidate == tag:
            raise ValueError("The integrated revision cannot select the historical carrier")
    if args.candidate and args.candidate != tag:
        gates = integrated(qualification, args.candidate, require_actions=args.candidate_from_register)
        command = [sys.executable, "hardware/pcb/integrated/verify.py",
                   "hardware/pcb/integrated/kicad"]
        if args.static:
            subprocess.run(command, cwd=ROOT, check=True)
            print(f"{args.candidate}: integrated connectivity and gate consistency checked")
            print(json.dumps(gates, indent=2))
            return
        if not args.firmware or not args.output:
            parser.error("integrated CAM review requires --firmware and --output")
        if args.firmware_build_log or args.case_build:
            parser.error("legacy firmware and case arguments cannot be used for the integrated candidate")
        subprocess.run(["bash", "hardware/pcb/integrated/package_prototype.sh",
                        str(args.output.resolve()), str(args.firmware.resolve())], cwd=ROOT, check=True)
        return
    if qualification.get("candidate") != tag:
        raise ValueError("qualification status is for a different release")
    gates = ("first_article_fabrication", "controlled_powered_bringup",
             "complete_sample_assembly", "pilot", "public_distribution")
    if set(qualification["blockers"]) != set(gates):
        raise ValueError("qualification record must account for every release gate")
    prerequisite_blocked = False
    for gate in gates:
        if qualification.get(gate) != "blocked":
            raise ValueError(f"{gate}: historical qualification has no current approval protocol")
        blockers = qualification["blockers"][gate]
        if blockers and qualification.get(gate) != "blocked":
            raise ValueError(f"{gate}: open blockers require blocked qualification status")
        if prerequisite_blocked and qualification.get(gate) != "blocked":
            raise ValueError(f"{gate}: earlier qualification gate is still blocked")
        prerequisite_blocked = qualification.get(gate) == "blocked"
    if args.static:
        for command in (["npm", "test"],
                        [sys.executable, "hardware/pcb/make_release.py", "--check"],
                        [sys.executable, "tests/release_checks.py"]):
            subprocess.run(command, cwd=ROOT, check=True)
        print(f"{tag}: static fabrication and qualification metadata checks passed")
        return
    if not all((args.firmware, args.firmware_build_log, args.output, args.case_build)):
        parser.error("full verification requires --firmware, --firmware-build-log, --output and --case-build")
    subprocess.run(["git", "diff", "--quiet", "HEAD"], cwd=ROOT, check=True)
    case = ROOT / "hardware/case/out"
    assets = ROOT / "media/renders/output/assets"
    renders = ROOT / "media/renders/output" / tag
    pcb = ROOT / "hardware/pcb/releases" / tag
    if make_release.manifest_value(make_release.manifest_lines(pcb), "working design sha256"):
        raise ValueError("local working-tree CAM cannot be used for a release bundle")
    print_manifest = ROOT / "hardware/case/print" / tag / "MANIFEST.txt"

    for command in (
        ["npm", "test"],
        [sys.executable, "hardware/pcb/make_release.py", "--check"],
        [sys.executable, "hardware/pcb/generators/check_board.py"],
        [sys.executable, "hardware/pcb/generators/check_netlist.py"],
        [sys.executable, "hardware/pcb/generators/audit_silk.py"],
        [sys.executable, "hardware/plate/gen_plate.py", "--check"],
        [sys.executable, "hardware/case/export_case_stls.py", "--check"],
        [sys.executable, "hardware/case/check_case_exports.py", str(args.case_build.resolve())],
    ):
        subprocess.run(command, cwd=ROOT, check=True)
    render_tools = None
    if not args.review_bundle:
        subprocess.run([sys.executable, "media/renders/manifest.py", str(renders), "--check"],
                       cwd=ROOT, check=True)
        verify(assets, case)
        provenance = json.loads((assets / "PROVENANCE.json").read_text())
        canonical = provenance["sources"]
        for name, digest in provenance["case_steps"].items():
            if digest != canonical[name]:
                raise ValueError(f"{name}: conflicting case source provenance")
        for half, digest in provenance["boards"].items():
            if digest != canonical[f"hardware/pcb/kicad/Hojicha44-{half}.kicad_pcb"]:
                raise ValueError(f"{half}: conflicting board source provenance")
        render_tools = {
            **provenance["tools"],
            "blender": json.loads((renders / "MANIFEST.json").read_text())["renderer"],
        }
    pcb_files = [line.split()[1] for line in print_manifest.read_text().splitlines()
                 if line and not line.startswith("#")]
    files = {name: ROOT / name for name in pcb_files}
    files[str(print_manifest.relative_to(ROOT))] = print_manifest
    for name in ("hardware/layout/fit-sheet-a3.svg", "hardware/spec/first-article.md",
                 "hardware/pcb/MANUFACTURING.md", "hardware/pcb/BOM_ORDER.md",
                 f"hardware/spec/remediation-{tag}.md", "hardware/spec/qualification.json",
                 "hardware/plate/coupons/choc-v1.dxf", "hardware/spec/compliance.md",
                 "hardware/spec/case.md", "hardware/spec/bom.md", "media/renders/README.md",
                 "LICENSE", "TOOLING-LICENSE"):
        files[name] = ROOT / name
    for path in sorted(pcb.rglob("*")):
        if path.is_file():
            files[str(path.relative_to(ROOT))] = path
    if not args.review_bundle:
        files[str((renders / "MANIFEST.json").relative_to(ROOT))] = renders / "MANIFEST.json"
        files[str((renders / "README.md").relative_to(ROOT))] = renders / "README.md"
        for name in RENDER_OUTPUTS:
            file = renders / name
            expected = (1960, 1400) if name.startswith("pcb/") else (3200, 2000)
            with file.open("rb") as stream:
                header = stream.read(24)
            if header[:16] != b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" or struct.unpack(
                    ">II", header[16:24]) != expected:
                raise ValueError(f"{file}: wrong format or size")
            files[str(file.relative_to(ROOT))] = file
        for name in PREVIEW_OUTPUTS:
            file = renders / name
            files[str(file.relative_to(ROOT))] = file
        for name in (*provenance["artifacts"], "PROVENANCE.json"):
            path = assets / name
            files[str(path.relative_to(ROOT))] = path
    firmware_receipt = args.firmware / "SOURCE.json"
    if json.loads(firmware_receipt.read_text()) != receipt():
        raise ValueError("firmware build source does not match candidate revision")
    files[f"firmware/{tag}/SOURCE.json"] = firmware_receipt
    recorded = {}
    for line in (args.firmware / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        recorded[name.removeprefix("./")] = digest
    if recorded != hashes(args.firmware, map(Path, FIRMWARE_OUTPUTS)):
        raise ValueError("firmware outputs do not match the nine recorded checksums")
    build_root = args.firmware.parent
    source_conf = ROOT / "firmware/config"
    files_in_config = ("west.yml", "hojicha44.conf", "hojicha44_left.conf",
                       "hojicha44_right.conf", *(str(path.relative_to(source_conf))
                                              for path in sorted((source_conf / "variants").glob("*.keymap"))))
    for name in files_in_config:
        if (build_root / "config" / name).read_bytes() != (source_conf / name).read_bytes():
            raise ValueError(f"firmware build used stale configuration: {name}")
    for name in FIRMWARE_OUTPUTS:
        variant, _, target = name.rpartition("/")
        shield = Path(target).stem
        build = build_root / "build" / (variant or "reset") / shield / "zephyr"
        candidate = args.firmware / name
        if candidate.read_bytes() != (build / "zmk.uf2").read_bytes():
            raise ValueError(f"{candidate}: does not match the corresponding fresh build")
        config = (build / ".config").read_text().splitlines()
        reset = "CONFIG_ZMK_SETTINGS_RESET_ON_START=y" in config
        if reset != (shield == "settings_reset"):
            raise ValueError(f"{candidate}: incorrect settings-reset behavior")
        if shield.startswith("hojicha44_"):
            central = "CONFIG_ZMK_SPLIT_ROLE_CENTRAL=y" in config
            usb = "CONFIG_ZMK_USB=y" in config
            serial = re.search(r"\buart0:\s+(?:[\w-]+:\s+)*uart@[\da-f]+\s*\{([^}]+)\}",
                               (build / "zephyr.dts").read_text())
            if not serial or 'status = "disabled";' not in serial[1]:
                raise ValueError(f"{candidate}: UART0 is not disabled")
            if (central != shield.endswith("_left") or usb != central
                    or "CONFIG_ZMK_SPLIT_BLE=y" not in config):
                raise ValueError(f"{candidate}: incorrect split role or host transport settings")
        verify_uf2(candidate)
        files[f"firmware/{tag}/{name}"] = args.firmware / name
    files[f"firmware/{tag}/SHA256SUMS"] = args.firmware / "SHA256SUMS"
    files[f"firmware/{tag}/build.log"] = args.firmware_build_log
    sources = hashes(ROOT, tracked_sources())
    digest = {name: hashes(path.parent, [Path(path.name)])[path.name]
              for name, path in sorted(files.items())}
    firmware_log = args.firmware_build_log.read_text()
    firmware_tools = {}
    for tool, pattern in {
        "zmk_commit": r"^zmk [a-f0-9]{40} ([a-f0-9]{40})$",
        "zephyr_commit": r"^zephyr \S+ ([a-f0-9]{40})$",
        "west": r"^West version: v(\S+)$",
        "cmake": r"^cmake version (\S+)$",
        "gnu_arm_gcc": r"^-- The C compiler identification is GNU (\S+)$",
    }.items():
        match = re.search(pattern, firmware_log, re.MULTILINE)
        if not match:
            raise ValueError(f"missing {tool} toolchain evidence in the firmware log")
        firmware_tools[tool] = match[1]
    manifest = {
        "version": tag,
        "qualification": qualification,
        "status": ("engineering review bundle; fabrication/power holds apply"
                   if args.review_bundle else "engineering candidate; qualification status applies"),
        "scope": "fabrication and firmware review" if args.review_bundle else "full artifact verification",
        "pcb_source_commit": make_release.board_commit(),
        "source_sha256": sources,
        "render_toolchain": render_tools,
        "firmware_toolchain": firmware_tools,
        "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"],
                                                    cwd=ROOT, text=True).strip(),
        "artifact_sha256": digest,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        archive = Path(temp) / args.output.name
        with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
            bundle.writestr("RELEASE-MANIFEST.json", json.dumps(manifest, indent=2) + "\n")
            for name, path in sorted(files.items()):
                bundle.write(path, name)
        with ZipFile(archive) as bundle:
            if set(bundle.namelist()) != set(digest) | {"RELEASE-MANIFEST.json"}:
                raise ValueError("archive inventory does not match the manifest")
            for name, expected in digest.items():
                with bundle.open(name) as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                        raise ValueError(f"{name} changed while assembling the archive")
        if archive.stat().st_size > 500_000_000:
            raise ValueError("candidate archive exceeds 500 MB")
        archive.replace(args.output)
    print(f"Verified and packaged {len(files)} artifacts in {args.output}")


if __name__ == "__main__":
    main()
