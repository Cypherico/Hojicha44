"""Build the E33 type 45 cap. The underside seats on the shaft shoulder."""
import argparse
from pathlib import Path

import cadquery as cq

from export_case_stls import export_and_check
from params import ENC_KNOB_D, ENC_KNOB_H


def knob():
    # The 4.50 mm square carries torque. An axial M2 screw holds the cap on.
    return (cq.Workplane("XY").circle(ENC_KNOB_D / 2).extrude(ENC_KNOB_H)
            .edges("%Circle and >Z").chamfer(0.5)
            .faces(">Z").workplane().cboreHole(2.2, 4.2, 1.2)
            .faces("<Z").workplane().rect(4.65, 4.65).cutBlind(-5.15))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    target = parser.parse_args().directory / "Hojicha44-E33-knob"
    target.parent.mkdir(parents=True, exist_ok=True)
    step, stl = target.with_suffix(".step"), target.with_suffix(".stl")
    cq.exporters.export(knob(), str(step))
    export_and_check(step, stl)
