#!/usr/bin/env python3
"""Convert KiCad's dielectric body export to the mechanical clearance datum."""
import argparse
from pathlib import Path

import cadquery as cq

import params


def pcb_at_finished_max(source, destination):
    substrate = cq.importers.importStep(str(source)).val()
    bounds = substrate.BoundingBox()
    if not (substrate.isValid() and 1.0 < bounds.zlen < params.PCB_THICK_MAX):
        raise ValueError(f"Unexpected substrate from {source}: {bounds.zlen:.6f} mm")
    scale = params.PCB_THICK_MAX / bounds.zlen
    transform = cq.Matrix([[1, 0, 0, 0], [0, 1, 0, 0],
                           [0, 0, scale, -scale * bounds.zmax], [0, 0, 0, 1]])
    envelope = substrate.transformGeometry(transform)
    new = envelope.BoundingBox()
    if (not envelope.isValid() or abs(new.zmax) > .001 or
            abs(new.zmin + params.PCB_THICK_MAX) > .001):
        raise ValueError(f"Invalid mechanical stack envelope: {destination}")
    cq.exporters.export(envelope, str(destination))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("substrate", type=Path)
    parser.add_argument("finished_max", type=Path)
    args = parser.parse_args()
    pcb_at_finished_max(args.substrate, args.finished_max)
