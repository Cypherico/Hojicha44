"""Run ERC, DRC and connectivity on fresh exports from both current source boards."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
INTEGRATED = ROOT / "hardware/pcb/integrated"
sys.path.insert(0, str(INTEGRATED))
from verify_cam import usb_geometry


def check(kicad, folder):
    boards = folder / "KiCad"
    shutil.copytree(INTEGRATED / "kicad", boards)
    for hand in ("Left", "Right"):
        stem = boards / f"Hojicha44-Integrated-{hand}"
        sch = stem.with_suffix(".kicad_sch")
        pcb = stem.with_suffix(".kicad_pcb")
        for args in (
            ("sch", "erc", "--severity-all", "--format", "json", "--exit-code-violations",
             "-o", folder / f"{hand}-ERC.json", sch),
            ("sch", "export", "netlist", "--format", "kicadxml", "-o", stem.with_suffix(".xml"), sch),
            ("pcb", "drc", "--refill-zones", "--save-board", "--schematic-parity",
             "--severity-all", "--format", "json", "--exit-code-violations",
             "-o", folder / f"{hand}-DRC.json", pcb),
        ):
            subprocess.run([kicad, *args], check=True)
        usb_geometry(pcb)
    subprocess.run([sys.executable, "-B", INTEGRATED / "verify.py", boards,
                    "--erc", folder, "--drc", folder], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad", default="kicad-cli")
    parser.add_argument("--output", type=Path, help="preserve fresh boards for archive replay")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir()
        check(args.kicad, args.output)
    else:
        with TemporaryDirectory() as scratch:
            check(args.kicad, Path(scratch))
