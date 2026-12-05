#!/usr/bin/env python3
"""Generate single-station magnetic retention coupons from case parameters."""
from pathlib import Path

import cadquery as cq

from params import COVER_MAG_DEPTH, COVER_T, MAG_DEPTH, MAG_DIA

OUTPUT = Path(__file__).with_name("coupons")
BLOCK_LENGTH, BLOCK_WIDTH = 36, 16
THICKER_DISC_DELTA = 0.5


def coupon(thickness, pocket_depth):
    if thickness - pocket_depth < 1.2:
        raise ValueError("coupon pocket leaves less than 1.2 mm of material")
    block = cq.Workplane("XY").box(BLOCK_LENGTH, BLOCK_WIDTH, thickness,
                                  centered=(True, True, False))
    return block.faces(">Z").workplane().hole(MAG_DIA, depth=pocket_depth)


def main():
    parts = {
        "magnet-tub": (4.0, MAG_DEPTH),
        "magnet-cover-reference": (COVER_T, COVER_MAG_DEPTH),
        "magnet-cover-thicker": (COVER_T, COVER_MAG_DEPTH + THICKER_DISC_DELTA),
    }
    for name, (thickness, depth) in parts.items():
        shape = coupon(thickness, depth).val()
        if not shape.isValid() or len(shape.Solids()) != 1:
            raise ValueError(f"{name}: invalid coupon")
        cq.exporters.export(shape, str(OUTPUT / f"{name}.step"),
                            opt={"write_pcurves": True})
        print(f"{name}: Ø{MAG_DIA} mm × {depth:.2f} mm pocket, "
              f"{thickness-depth:.2f} mm backing")


if __name__ == "__main__":
    main()
