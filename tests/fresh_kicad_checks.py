#!/usr/bin/env python3
"""Regenerate and verify the KiCad design in a disposable full-history checkout."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "hardware/pcb/generators"), str(ROOT / "hardware/pcb")]

import check_netlist
import gen_pcb
import gen_schematic
import make_release


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kicad_data", type=Path, help="directory containing symbols and footprints")
    args = parser.parse_args()

    # Keep generation and fabrication checks on the same pinned stock library.
    gen_schematic.STOCK_SYM = str(args.kicad_data / "symbols")
    gen_schematic.STOCK_FP = str(args.kicad_data / "footprints")
    gen_pcb.STOCK_FP = gen_schematic.STOCK_FP

    for generate in (gen_schematic.main, gen_pcb.main):
        try:
            generate()
        except SystemExit as result:
            if result.code != 0:
                raise

    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        for half in ("Left", "Right"):
            check_netlist.check_half(half, gen_pcb.KICAD_CLI, scratch)
            make_release.export_half(half, str(scratch / half))
        problems = make_release.verify_release(str(scratch), with_manifest=False)
        if problems:
            raise SystemExit("\n".join(problems))
        print("Fresh fabrication exports passed both halves' manufacturing checks.")


if __name__ == "__main__":
    main()
