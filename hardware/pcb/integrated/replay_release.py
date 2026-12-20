"""Regenerate the active archive's CAM exports and compare its PCB solids."""
import argparse
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

from check_archive import inventory
from engineering_receipt import ROOT
from verify_cam import GERBERS

sys.path.insert(0, str(ROOT / "hardware"))
from qualification import integrated, read_register

VOLATILE_CAM = re.compile(
    r"(?:%TF\.CreationDate,[^*]+\*%|"
    r"G04 Created by KiCad \(PCBNEW [\d.]+\) date [^*]+\*|"
    r"; #@! TF\.CreationDate,[^\r\n]+|; DRILL file KiCad [\d.]+ date \S+)"
)


def normalized_cam(data):
    return [line for line in data.decode("ascii").splitlines() if not VOLATILE_CAM.fullmatch(line)]


def compare_cam(actual, expected, label):
    # Keep shapes, apertures, tool dimensions, coordinates, sides and X2
    # attributes. The pinned exporter makes these a deterministic protocol.
    if normalized_cam(actual) != normalized_cam(expected):
        raise ValueError(f"{label}: regenerated CAM geometry or attributes differ")


def compare_solid(fresh, archived):
    sys.path.insert(0, str(ROOT / "hardware/case"))
    import cadquery as cq
    from check_case_exports import changed_volume

    for path in (fresh, archived):
        shape = cq.importers.importStep(str(path)).val()
        if not shape.isValid() or len(shape.Solids()) != 1 or shape.Volume() <= 0:
            raise ValueError(f"{path.name}: expected a valid single PCB solid")
    # Use the existing released enclosure STEP comparison tolerance.
    if changed_volume(fresh, archived) > 0.01:
        raise ValueError(f"{archived.name}: regenerated STEP solid differs")


def archive_payloads():
    register = read_register()
    candidate = register["integrated_development"]["candidate"]
    integrated(register, candidate)
    name = f"Hojicha44-{candidate}-engineering-CAM"
    with ZipFile(ROOT / "hardware/pcb/releases" / candidate / f"{name}.zip") as archive:
        return inventory(archive, name + "/")


def replay_cam(kicad, boards, output, files):
    output.mkdir(parents=True, exist_ok=True)
    for half in ("Left", "Right"):
        stem = f"Hojicha44-Integrated-{half}"
        board = boards / f"{stem}.kicad_pcb"
        plots = output / half
        plots.mkdir()
        for args in (
            ("gerbers", "--check-zones", "-l",
             "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,F.Paste,B.Paste,Edge.Cuts",
             "-o", str(plots) + "/", board),
            ("drill", "--drill-origin", "absolute", "--excellon-separate-th", "-o", str(plots) + "/", board),
            ("step", "--board-only", "-o", output / f"{stem}-substrate.step", board),
        ):
            subprocess.run([kicad, "pcb", "export", *args], check=True)
        names = set()
        for suffix in GERBERS:
            exported, = plots.glob(f"{stem}-*.{suffix}")
            names.add(exported.name)
        names.update(f"{stem}-{kind}.drl" for kind in ("PTH", "NPTH"))
        for name in sorted(names):
            compare_cam((plots / name).read_bytes(), files[f"Bare-PCB/{half}/{name}"], name)
        print(f"{half}: independently regenerated all eleven Gerbers and both drill files")


def replay_geometry(output, files):
    sys.path.insert(0, str(ROOT / "hardware/case"))
    from pcb_datum import pcb_at_finished_max

    archived = output / "Archived-STEP"
    archived.mkdir()
    for half in ("Left", "Right"):
        stem = f"Hojicha44-Integrated-{half}"
        for suffix in ("substrate", "PCB-finished-max"):
            name = f"{stem}-{suffix}.step"
            (archived / name).write_bytes(files[f"Mechanical/{name}"])
        nominal = f"{stem}-substrate.step"
        maximum = f"{stem}-PCB-finished-max.step"
        pcb_at_finished_max(output / nominal, output / maximum)
        for name in (nominal, maximum):
            compare_solid(output / name, archived / name)
        print(f"{half}: regenerated substrate and maximum-stack STEP solids match")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--boards", type=Path, help="freshly refilled and verified KiCad work directory")
    parser.add_argument("--kicad", default="kicad-cli")
    args = parser.parse_args()
    files = archive_payloads()
    if args.boards:
        replay_cam(args.kicad, args.boards, args.output, files)
    else:
        replay_geometry(args.output, files)
