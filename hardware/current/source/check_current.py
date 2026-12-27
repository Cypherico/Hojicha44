"""Verify the default development snapshot separately from issued engineering archives."""

import hashlib
import json
from pathlib import Path

current = Path(__file__).resolve().parents[1]
repo = current.parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(root, manifest):
    entries = set()
    for line in manifest.read_text().splitlines():
        sha, name = line.split("  ", 1)
        file = (root / name).resolve()
        require(file.is_relative_to(root) and name not in entries, name)
        require(
            hashlib.sha256(file.read_bytes()).hexdigest() == sha,
            f"Stale input or output: {name}",
        )
        entries.add(name)
    require(entries, "Empty manifest")
    return entries


verify(repo, current / "source/inputs.sha256")
files = verify(current, current / "SHA256SUMS")
for folder in ("KiCad", "Mechanical", "Verification", "Battery", "source"):
    for f in (current / folder).rglob("*"):
        if f.is_file() and f.suffix in {
            ".kicad_sch",
            ".kicad_pcb",
            ".step",
            ".dxf",
            ".py",
            ".sh",
            ".json",
            ".stl",
        }:
            require(f.relative_to(current).as_posix() in files, f"Unlisted file {f}")
evidence = current / "Verification"
board = json.loads((evidence / "board.json").read_text())
for half in ("Left", "Right"):
    for ext in ("kicad_pcb", "kicad_sch"):
        path = current / "KiCad" / f"Hojicha44-Integrated-{half}.{ext}"
        require('(rev "0.7.7-fit")' in path.read_text(), str(path))
    for part in ("tub", "cover"):
        require(
            f"Mechanical/Enclosure/Hojicha44-Integrated-{half}-{part}.step" in files,
            part,
        )
    require(f"Mechanical/Plate/Hojicha44-{half}-plate.step" in files, half)
    for kind in ("DRC", "ERC"):
        record = json.loads((evidence / f"{half}-{kind}.json").read_text())
        if kind == "DRC":
            require(
                all(
                    record[k] == []
                    for k in ("violations", "unconnected_items", "schematic_parity")
                ),
                half,
            )
        else:
            require(
                record["sheets"] and all(not s["violations"] for s in record["sheets"]),
                half,
            )
    require(board[half]["assembly"]["manual_bottom_sockets"] == 21, half)
    fit = (evidence / f"{half}-fit.txt").read_text()
    require(fit.strip().endswith("DONE " + half) and fit.count("pad ") == 16, half)
battery = current / "Battery"
guard = json.loads((battery / "stress/guard.json").read_text())
require(
    len(guard) == 12
    and sum(
        row["charger_limit_mA"] == 46 and -row["imin"] < 0.009 / 0.153 for row in guard
    )
    == 6,
    "Missing masking evidence",
)
require(
    len(json.loads((battery / "stress/results.json").read_text())) == 28,
    "Missing stress cases",
)
require("HOLD" in (current / "README.md").read_text(), "Missing hardware hold")
print(
    f"Current 0.7.7-fit snapshot verified, {len(files)} files. Fabrication and power remain on hold."
)
