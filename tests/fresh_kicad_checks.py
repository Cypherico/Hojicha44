#!/usr/bin/env python3
"""Regenerate KiCad outputs and verify both boards in a disposable copy."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "hardware/pcb/generators"), str(ROOT / "hardware/pcb")]

import audit_silk
import check_board
import check_netlist
import gen_pcb
import gen_schematic
import make_release


def verify(kicad_data, board_dir, cam_dir, *, regenerate):
    gen_schematic.STOCK_SYM = str(kicad_data / "symbols")
    gen_schematic.STOCK_FP = gen_pcb.STOCK_FP = str(kicad_data / "footprints")
    for module in (gen_schematic, gen_pcb, check_board, audit_silk, make_release):
        module.PCB_DIR = str(board_dir)
    check_netlist.PCB_DIR = board_dir
    gen_schematic.SYM_LIB = str(board_dir / "Hojicha44.kicad_sym")
    gen_schematic.SYM_TABLE = str(board_dir / "sym-lib-table")
    gen_pcb.HAND_FILE = str(board_dir / "hand-copper.txt")

    if regenerate:
        try:
            gen_schematic.main()
        except SystemExit as result:
            if result.code != 0:
                raise
        points = gen_pcb.load_points()
        for tag in gen_pcb.HALVES:
            gen_pcb.build_board(tag, points)
            if check_board.check(tag, points):
                raise SystemExit(f"{tag}: regenerated board failed the placement gate")

    for half in ("Left", "Right"):
        check_netlist.check_half(half, gen_pcb.KICAD_CLI, cam_dir)
        make_release.export_half(half, str(cam_dir / half))
    problems = make_release.verify_release(str(cam_dir), with_manifest=False)
    if problems:
        raise SystemExit("\n".join(problems))
    print("Fresh KiCad ERC, DRC, connectivity and CAM gates passed both halves.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kicad_data", type=Path, help="directory with KiCad symbols and footprints")
    parser.add_argument("--check-placed", action="store_true",
                        help="verify the working boards and freshly export CAM")
    args = parser.parse_args()
    version = subprocess.check_output([gen_pcb.KICAD_CLI, "version"], text=True).strip()
    if version != "10.0.6":
        raise SystemExit(f"KiCad 10.0.6 required, found {version}")
    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        source = ROOT / "hardware/pcb/kicad"
        board_dir = scratch / "kicad"
        shutil.copytree(source, board_dir,
                        ignore=shutil.ignore_patterns(".*", "*-drc.rpt", "*-erc.rpt",
                                                      "*.kicad_prl", "~*"))
        verify(args.kicad_data, board_dir, scratch, regenerate=not args.check_placed)


if __name__ == "__main__":
    main()
