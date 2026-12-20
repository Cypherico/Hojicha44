"""Guard analytics and simulated evidence must fail closed."""
import json
from pathlib import Path
import sys
import unittest

INTEGRATED = Path(__file__).resolve().parents[1] / "hardware/pcb/integrated"
sys.path.insert(0, str(INTEGRATED))
from protection_review import dc_screen, reconcile


class ProtectionReviewTests(unittest.TestCase):
    def setUp(self):
        evidence = INTEGRATED / "evidence/v0.7.6"
        self.bounded = json.loads((evidence / "bounded.json").read_text())
        self.vendor = json.loads((evidence / "vendor-replay.json").read_text())

    def test_both_sweeps_have_the_same_cases(self):
        result = reconcile(self.bounded, self.vendor)
        self.assertEqual(result["vendor_abort_temperature_C"], {-20: 2, 60: 29})
        self.assertEqual(sum(result["hold_reasons"].values()), 63)

    def test_abort_cannot_be_relabelled_clear_even_with_matching_counts(self):
        case = next(case for case in self.vendor["cases"] if case["status"] == "model_failure")
        case["status"] = "converged_no_screen_violation"
        self.vendor["counts"]["model_failure"] -= 1
        self.vendor["counts"]["converged_no_screen_violation"] += 1
        with self.assertRaisesRegex(ValueError, "lacks complete finite measurements"):
            reconcile(self.bounded, self.vendor)

    def test_missing_case_cannot_be_hidden_by_adjusting_counts(self):
        case = self.bounded["cases"].pop()
        self.bounded["counts"][case["status"]] -= 1
        with self.assertRaisesRegex(ValueError, "missing fault cases"):
            reconcile(self.bounded, self.vendor)

    def test_breaker_can_still_leave_a_sustained_hot_fault(self):
        cases = dc_screen()["cases"]
        worst = cases[0]["maximum_sustained_fault_sensitivity"]
        self.assertAlmostEqual(worst["fuse_rated_current"]["fault_W"], .7592)
        self.assertAlmostEqual(worst["proposed_breaker_max_trip"]["fault_W"], .681972)


if __name__ == "__main__":
    unittest.main()
