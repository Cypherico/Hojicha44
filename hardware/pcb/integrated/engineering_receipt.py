#!/usr/bin/env python3
"""Record exact engineering inputs and generated outputs in the CAM review package."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from design import REVISION

ROOT = Path(__file__).resolve().parents[3]
INPUTS = (
    "firmware", "hardware/pcb/integrated", "hardware/pcb/generators", "hardware/pcb/kicad",
    "hardware/case", "hardware/spec", "hardware/plate", "hardware/layout",
    "hardware/release_candidate.py", "hardware/qualification.py", "tests", ".github/workflows",
)


def hashes(paths, root):
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(paths) if path.is_file()}


def git(*args):
    return subprocess.check_output(("git", "-C", str(ROOT), *args), text=True)


def inputs():
    files = git("ls-files", "-z", "-c", "-o", "--exclude-standard", "--", *INPUTS).split("\0")
    return hashes({ROOT / file for file in files if file}, ROOT)


def write(package, kicad):
    if git("status", "--porcelain", "--", *INPUTS):
        raise ValueError("Commit the engineering inputs before issuing a CAM receipt")
    sources = inputs()
    outputs = hashes((file for file in package.rglob("*") if file.is_file()), package)
    record = {
        "base_commit": git("rev-parse", "HEAD").strip(),
        "source_revision": "v" + REVISION,
        "source_worktree_dirty": False,
        "source_sha256": sources,
        "generated_sha256": outputs,
        "toolchain": {"kicad": subprocess.check_output([kicad, "version"], text=True).strip()},
        "signoff": "technical_cam_review_only",
    }
    (package / "ENGINEERING-RECEIPT.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("kicad")
    args = parser.parse_args()
    write(args.package, args.kicad)
