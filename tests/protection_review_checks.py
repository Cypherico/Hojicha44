"""Guard analytics and simulated evidence must fail closed."""
import json
from pathlib import Path
import sys
import unittest

INTEGRATED = Path(__file__).resolve().parents[1] / "hardware/pcb/integrated"
sys.path.insert(0, str(INTEGRATED))
from protection_review import dc_screen, hotspot_thermal_limit, reconcile
from screen_guard_models import classify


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
        self.assertAlmostEqual(worst["proposed_forward_breaker_max_trip"]["fault_W"], .703217)
        self.assertEqual(dc_screen()["breaker_trip_A"]["forward"], [.120012, .183655])
        self.assertEqual(dc_screen()["breaker_trip_A"]["reverse"], [.126013, .177533])
        self.assertAlmostEqual(hotspot_thermal_limit(.703217, 60, 85), 35.55, places=2)
        with self.assertRaises(ValueError):
            hotspot_thermal_limit(.703217, 85, 85)

    def test_diagnostic_checks_both_devices_and_vbat_without_relaxing_limits(self):
        metrics = {"low": -.301, "high": 4.5, "q1_vds": 16.001, "q2_vds": 15, "fet_vgs": 6}
        result = classify({"status": "converged", "metrics": metrics})
        self.assertEqual(result["status"], "limit_violation")
        self.assertEqual(set(result["limit_violations"]), {"VBAT range", "v0.7.6 per-device VDS limit"})

    def test_every_archived_hot_failure_retained_in_alternate_screen(self):
        archived = {row["case"]: row["error"] for row in self.vendor["cases"]
                    if row["status"] == "model_failure" and row["conditions"]["temperature_c"] == 60}
        receipt = json.loads((INTEGRATED / "evidence/v0.7.6/guard-model-screen.json").read_text())
        self.assertEqual(len(receipt["cases"]), len(archived))
        self.assertEqual({row["case"]: row["original_error"] for row in receipt["cases"]}, archived)
        self.assertEqual(receipt["statuses"]["unchanged_KLU"], {"model_failure": 29})
        self.assertEqual(receipt["statuses"]["alternate_SPARSE"],
                         {"model_failure": 27, "diagnostic_only": 2})
        for row in receipt["cases"]:
            for replay in ("unchanged_KLU", "alternate_SPARSE"):
                result = row[replay]
                if result["status"] == "model_failure":
                    self.assertTrue(result["error"])
                    self.assertNotIn("metrics", result)
                else:
                    self.assertEqual(classify({"status": "converged", "metrics": result["metrics"]}), result)
        for row in receipt["on_resistance_spot_checks"]:
            self.assertEqual(row["status"], "converged")
            if row["temperature_C"] == 25:
                self.assertGreater(row["metrics"]["rds_ohm"], 0)
                self.assertLessEqual(row["metrics"]["rds_ohm"], row["datasheet_max_ohm_at_25C"])



if __name__ == "__main__":
    unittest.main()
