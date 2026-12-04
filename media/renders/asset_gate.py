"""Verify the cached render assembly against the current fabrication inputs."""
import hashlib
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
HALVES = ("Left", "Right")
MIRROR_MM = 319.5


def hashes(root, paths):
    result = {}
    for path in sorted(paths):
        with (root / path).open("rb") as stream:
            result[str(path)] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def source_hashes(case_dir):
    paths = [Path("media/renders") / name for name in
             ("build_assets.py", "asset_gate.py", "keycaps.sha256")]
    paths.extend(Path(name) for name in (
        "hardware/layout/ergogen/config.yaml",
        "hardware/layout/generated/v2/points/points.yaml",
        "hardware/spec/layout.yaml",
        "hardware/spec/electronics.yaml",
        "hardware/case/params.py",
        "hardware/case/gen_case.py",
        "hardware/case/gen_cover.py",
        "hardware/plate/gen_plate.py",
    ))
    shapes = ROOT / "hardware/pcb/kicad/Hojicha44.3dshapes"
    paths.extend(path.relative_to(ROOT) for path in shapes.iterdir()
                 if path.suffix.lower() in {".step", ".wrl"})
    for half in HALVES:
        paths.extend(Path(name) for name in (
            f"hardware/pcb/kicad/Hojicha44-{half}.kicad_pcb",
            f"hardware/plate/Hojicha44-{half}-plate.dxf",
            f"hardware/plate/Hojicha44-{half}-lands.json",
        ))
    result = hashes(ROOT, paths)
    result.update(hashes(case_dir, [Path(f"Hojicha44-{half}-{part}.step")
                                   for half in HALVES for part in ("tub", "cover")]))
    return result


def asset_hashes(assets):
    return hashes(assets, [path.relative_to(assets) for path in assets.rglob("*")
                           if path.is_file() and path.name != "PROVENANCE.json"])


def check_registration(assets):
    placements = json.loads((assets / "placements.json").read_text())
    cutouts = json.loads((assets / "cutouts.json").read_text())
    by_half = {}
    for half in HALVES:
        switches = [p for p in placements[half] if re.fullmatch(r"SW_[LR]\d\d", p["ref"])]
        holes = [hole for hole in cutouts[half] if hole["switch"]]
        if len(placements[half]) != 52 or len(cutouts[half]) != 24:
            raise ValueError(f"{half}: unexpected PCB footprint or total plate opening inventory")
        if {p["ref"] for p in switches} != {f"SW_{half[0]}{i:02d}" for i in range(21)}:
            raise ValueError(f"{half}: switch reference set does not match the 42-key candidate")
        used = set()
        worst = 0
        worst_angle = 0
        for switch in switches:
            distances = [math.hypot(switch["x"] - h["x"], switch["y"] - h["y"])
                         for h in holes]
            nearest = min(range(len(holes)), key=distances.__getitem__)
            used.add(nearest)
            worst = max(worst, distances[nearest])
            angle_error = abs((holes[nearest]["angle"] - switch["rot"] + 45) % 90 - 45)
            worst_angle = max(worst_angle, angle_error)
        if len(switches) != 21 or len(holes) != 21 or len(used) != 21 or worst > 0.05 or worst_angle > 0.03:
            raise ValueError(f"{half}: expected 21 registered switches, offset {worst:.4f} mm, rotation mismatch {worst_angle:.3f}°")
        by_half[half] = switches
        print(f"{half}: 21/21 openings, offset {worst:.4f} mm, rotation mismatch {worst_angle:.3f}°")
    for left, right in zip(sorted(by_half["Left"], key=lambda p: p["ref"]),
                           sorted(by_half["Right"], key=lambda p: p["ref"])):
        if (abs(left["x"] + right["x"] - MIRROR_MM) > 0.03
                or abs(left["y"] - right["y"]) > 0.03):
            raise ValueError(f"mirror registration failed: {left['ref']}, {right['ref']}")


def verify(assets, case_dir):
    provenance = json.loads((assets / "PROVENANCE.json").read_text())
    if provenance.get("sources") != source_hashes(case_dir):
        raise ValueError("render assets are stale against fabrication sources")
    if provenance.get("artifacts") != asset_hashes(assets):
        raise ValueError("render asset files differ from the generated manifest")
    check_registration(assets)
