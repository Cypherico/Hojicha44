"""Validate archive inventories and provenance for an integrated CAM review bundle."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile

from engineering_receipt import inputs
from verify import VARIANTS


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checksums(text):
    hashes = {}
    for line in text.splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  (.+)", line)
        if match is None:
            raise ValueError("Malformed SHA256SUMS")
        sha, name = match.groups()
        name = name.removeprefix("./")
        if name in hashes:
            raise ValueError(f"Duplicated hash entry for {name}")
        hashes[name] = sha
    return hashes


def inventory(bundle, prefix=""):
    names = [member.filename for member in bundle.infolist() if not member.is_dir()]
    if len(names) != len(set(names)):
        raise ValueError("Duplicate archive member")
    files = {}
    for member in names:
        name = member.removeprefix(prefix)
        path = PurePosixPath(name)
        if (not member.startswith(prefix) or path.is_absolute() or ".." in path.parts
                or "\\" in name or str(path) != name):
            raise ValueError(f"Invalid archive path {member}")
        files[name] = bundle.read(member)
    return files


def verify(files, current=False):
    archived_hashes = {name: digest(data) for name, data in files.items() if name != "SHA256SUMS"}
    if checksums(files["SHA256SUMS"].decode()) != archived_hashes:
        raise ValueError("Archive inventory or payload differs from SHA256SUMS")
    engineering = json.loads(files["ENGINEERING-RECEIPT.json"])
    manifest = {name: sha for name, sha in archived_hashes.items() if name != "ENGINEERING-RECEIPT.json"}
    if engineering["generated_sha256"] != manifest:
        raise ValueError("Engineering receipt is stale or incomplete")
    qualification = json.loads(files["Verification/qualification.json"])["integrated_development"]
    if (engineering["source_revision"] != qualification["candidate"]
            or engineering["signoff"] != "technical_cam_review_only"
            or qualification["release_gates"]["technical_cam_review"] != "permitted_with_exceptions"):
        raise ValueError("CAM archive and release gates disagree")
    if engineering["source_revision"] not in {"v0.7.3", "v0.7.4", "v0.7.5"} and (
            engineering.get("source_worktree_dirty") is not False):
        raise ValueError("CAM archive was issued from uncommitted engineering inputs")
    if current and engineering["source_sha256"] != inputs():
        raise ValueError("Engineering receipt differs from the current source tree")
    build = json.loads(files["Firmware/BUILD-RECEIPT.json"])
    firmware = checksums(files["Firmware/SHA256SUMS"].decode())
    if engineering["source_revision"] not in {"v0.7.3", "v0.7.4"}:
        if build.get("purpose") != "charging_disabled" or any(
                target.get("sleep_enabled") is not False for target in build["targets"]):
            raise ValueError("CAM archive includes a non-release firmware policy")
    if build["source"] != json.loads(files["Firmware/SOURCE.json"]):
        raise ValueError("Firmware source and build receipts disagree")
    expected = {(variant, f"hojicha44_{half}") for variant in VARIANTS for half in ("left", "right")}
    expected.add(("reset", "settings_reset"))
    hashes = {}
    for target in build["targets"]:
        expected.remove((target["variant"], target["target"]))
        image = f"hex/{target['variant']}/{target['target']}.hex"
        if target["image"] != image or target["policy"] != "CONFIG_HOJICHA44_CHARGING_DISABLED=y":
            raise ValueError(f"Wrong binary path or charging policy for {image}")
        hashes[image] = target["hex_sha256"]
    if expected or hashes != firmware or {name for name in files if name.lower().endswith(".hex")} != {
            f"Firmware/{name}" for name in hashes}:
        raise ValueError("Incomplete firmware inventory or unexpected firmware in CAM archive")
    for image, sha in hashes.items():
        if digest(files["Firmware/" + image]) != sha:
            raise ValueError(f"{image}: image differs from firmware receipt")
    for half in ("Left", "Right"):
        with ZipFile(io.BytesIO(files[f"Bare-PCB/{half}-Gerbers.zip"])) as sub:
            gerbers = inventory(sub)
        extensions = {".gtl", ".g1", ".g2", ".gbl", ".gts", ".gbs", ".gto", ".gbo",
                      ".gtp", ".gbp", ".gm1"}
        stem = f"Hojicha44-Integrated-{half}"
        if ({Path(name).suffix for name in gerbers} != extensions | {".drl"}
                or len(gerbers) != 13
                or not {f"{stem}-PTH.drl", f"{stem}-NPTH.drl"} <= gerbers.keys()
                or any(not name.startswith(stem + "-") for name in gerbers)):
            raise ValueError(f"{half}: incomplete or wrong-handed Gerber/drill ZIP")
        for name, data in gerbers.items():
            if files[f"Bare-PCB/{half}/{name}"] != data:
                raise ValueError(f"{half}: inner Gerber/drill ZIP differs from loose files")
    return len(archived_hashes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--current", action="store_true", help="compare source hashes against this worktree")
    args = parser.parse_args()
    if args.artifact.is_dir():
        files = {str(file.relative_to(args.artifact)): file.read_bytes()
                 for file in args.artifact.rglob("*") if file.is_file()}
    else:
        with ZipFile(args.artifact) as archive:
            root, = {member.split("/")[0] for member in archive.namelist()}
            files = inventory(archive, root + "/")
    count = verify(files, current=args.current)
    print(f"Verified {count} archive payloads, nine charging-disabled images and both CAM ZIPs")


if __name__ == "__main__":
    main()
