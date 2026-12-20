"""Reject a valid STEP file with a moved feature and unchanged outer dimensions."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hardware/pcb/integrated"))
from replay_release import compare_cam, compare_solid


class ReplayChecks(unittest.TestCase):
    def test_drill_edit_with_valid_format_is_rejected(self):
        original = b"M48\n; DRILL file KiCad 10.0.6 date 2026-12-19T01:00:00\nT01\nX2.5Y8.0\nM30\n"
        later = original.replace(b"01:00:00", b"02:00:00")
        compare_cam(later, original, "fixture")
        with self.assertRaisesRegex(ValueError, "CAM geometry"):
            compare_cam(later.replace(b"Y8.0", b"Y8.1"), original, "fixture")

    def test_valid_step_with_shifted_hole_is_rejected(self):
        with TemporaryDirectory() as scratch:
            left, right = (Path(scratch) / name for name in ("ref.step", "changed.step"))
            for offset, file in ((1, left), (2, right)):
                board = cq.Workplane("XY").box(12, 10, 1.2).faces(">Z")
                cq.exporters.export(board.workplane().center(offset, 0).hole(2), str(file))
            compare_solid(left, left)
            with self.assertRaisesRegex(ValueError, "STEP solid differs"):
                compare_solid(left, right)


if __name__ == "__main__":
    unittest.main()
