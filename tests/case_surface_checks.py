"""Exercise geometric comparison independently of OpenCascade tessellation."""
from pathlib import Path
import sys

import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware/case"))
from export_case_stls import compare_surfaces

name = Path("control.stl")
box = trimesh.creation.box(extents=[10, 10, 1])
subdivided = box.subdivide()
compare_surfaces(name, box, subdivided)
for displacement in (0.019, 0.021):
    shifted = subdivided.copy().apply_translation([0, 0, displacement])
    try:
        compare_surfaces(name, box, shifted)
    except ValueError:
        assert displacement > 0.02
    else:
        assert displacement < 0.02
