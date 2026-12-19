"""Exercise the unchanged VDS/VBAT limits at the reported reversal corners."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hardware/pcb/integrated"))
from refine_reversal import sweep


class ReversalTests(unittest.TestCase):
    def test_legacy_violation_reproduces(self):
        with TemporaryDirectory() as scratch:
            value, = sweep("reverse_while_on_no_usb", -20, 8, 1.0, 10,
                           Path(scratch), steps=((1, .1),))
        self.assertLess(value["vbat_low"], -.3)
        self.assertGreater(value["q2"], 20)

    def test_improved_loop_and_high_inductance_hold(self):
        with TemporaryDirectory() as scratch:
            parameters = ("reverse_while_on", 60, 12, 3.3, 15, Path(scratch))
            qualified_screen, = sweep(*parameters, snubber_nf=9.4, snubber_nh=2.5, steps=((1, .1),))
            parasitic_stress, = sweep(*parameters, snubber_nf=9.4, snubber_nh=8, steps=((1, .1),))
        self.assertTrue(qualified_screen["voltage_screen_pass"])
        self.assertGreater(parasitic_stress["q2"], 16)
        self.assertFalse(parasitic_stress["voltage_screen_pass"])

    def test_series_damper_leaves_margin_with_longer_leads(self):
        for case, temperature in (("reverse_while_on", 60), ("reverse_while_on_no_usb", -20)):
            for loop_nh in (8, 12, 16):
                with self.subTest(case=case, loop_nh=loop_nh), TemporaryDirectory() as scratch:
                    value, = sweep(case, temperature, 12, 2.0, 15, Path(scratch),
                                   snubber_nf=9.4, snubber_nh=loop_nh, steps=((1, .1),),
                                   damper_ohm=1.47, fuse_ohm=.4, harness_nh=1000)
                    self.assertTrue(value.get("voltage_screen_pass"), value)
                    self.assertLess(max(value["q1"], value["q2"]), 16)
                    self.assertGreaterEqual(value["vbat_low"], -.3)

    def test_deep_guard_delay_with_the_reservoir(self):
        with TemporaryDirectory() as scratch:
            value, = sweep("reverse_while_on_no_usb", -20, 12, 2.0, 15, Path(scratch),
                           snubber_nf=9.4, snubber_nh=2.5, steps=((1, .1),))
        self.assertGreater(value["vbat_low"], -.3)
        self.assertTrue(value["voltage_screen_pass"])


if __name__ == "__main__":
    unittest.main()
