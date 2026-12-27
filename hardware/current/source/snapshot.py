"""Refresh the development snapshot from a completed, locally generated review build."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parents[1]
build = Path(sys.argv[1]).resolve()
if build == here or not (build / "SHA256SUMS").is_file():
    raise SystemExit("Supply a separate completed review build")
files = {}
for entry in (build / "SHA256SUMS").read_text().splitlines():
    expected, name = entry.split("  ", 1)
    src = build / name
    if (
        not src.resolve().is_relative_to(build)
        or hashlib.sha256(src.read_bytes()).hexdigest() != expected
    ):
        raise SystemExit(f"Invalid build input {name}")
    group = Path(name).parts[0]
    if group == "source":
        if src.read_bytes() != (here / name).read_bytes():
            raise SystemExit(f"Generator changed after build: {name}")
    elif (
        group
        in {
            "KiCad",
            "Mechanical",
            "Verification",
            "Battery",
        }
        and src.suffix != ".xml"
        and not (group == "Battery" and src.suffix in {".md", ".txt", ".svg"})
    ):
        dst = here / name
        if dst.suffix == ".log":
            dst = dst.with_suffix(".txt")
        files[dst] = src
for key in (
    "Battery/screen.json",
    "Verification/board.json",
    "Battery/stress/results.json",
    "Battery/stress/guard.json",
):
    if here / key not in files:
        raise SystemExit(f"Missing evidence {key}")
# Avoid overwriting edits to the previous generated snapshot.
manifest = here / "SHA256SUMS"
if manifest.exists():
    for line in manifest.read_text().splitlines():
        sha, name = line.split("  ", 1)
        old = here / name
        if (
            old in files
            and old.exists()
            and hashlib.sha256(old.read_bytes()).hexdigest() != sha
        ):
            raise SystemExit(f"Edited generated file: {name}")
for dst, src in files.items():
    dst.parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(src, dst)
    if dst.name == "README.md" and dst.parent.name == "Hojicha44.3dshapes":
        dst.write_text(
            dst.read_text().replace("../../../kicad/", "../../../pcb/kicad/")
        )
tracked = set(files) | {
    p for p in (here / "source").iterdir() if p.suffix in {".sh", ".py", ".sha256"}
}
manifest.write_text(
    "".join(
        f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(here).as_posix()}\n"
        for f in sorted(tracked)
    )
)
subprocess.run(
    [sys.executable, "-B", str(here / "source/check_current.py")], check=True
)
