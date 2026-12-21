"""Cross-check the published bay evidence using an independent installed-stack budget."""
import json
import math
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / "hardware/pcb/integrated/evidence/v0.7.6"
BOARD_MAX_MM = 1.32
TRAVEL_MM = .40
INSTALLATION_MM = .25 + .20 + .25
GROWTH_SCREEN_MM = .30
REQUIRED_AIR_MM = .35 + .20
PLANFORM_MM = [48, 22.5]


class BatteryBayToleranceTests(unittest.TestCase):
    def test_both_hands_and_depths_derive_the_same_limits_from_clearance(self):
        for file, floor, fresh_screen, gauge in (
            ("shallow-clearance.json", -6.30, 3.03, 4.03),
            ("deeper-pocket-trial/clearance.json", -6.60, 3.33, 4.33),
        ):
            evidence = json.loads((CAD / file).read_text())
            for side in ("Left", "Right"):
                with self.subTest(file=file, side=side):
                    bay = evidence[side]["mockups"]["LiPol"]
                    self.assertEqual(bay["limiting_obstruction"], "PCB")
                    self.assertAlmostEqual(bay["pocket_z_mm"], floor)
                    ceiling = -BOARD_MAX_MM - TRAVEL_MM
                    self.assertAlmostEqual(bay["full_travel_ceiling_z_mm"], ceiling)
                    self.assertAlmostEqual(bay["floor_and_wall_mm"], 1.70)
                    opening = ceiling - floor
                    aged_limit = opening - INSTALLATION_MM - REQUIRED_AIR_MM
                    self.assertAlmostEqual(aged_limit - GROWTH_SCREEN_MM, fresh_screen)
                    self.assertEqual(bay["max_finished_pack_mm"], [*PLANFORM_MM, fresh_screen])
                    self.assertAlmostEqual(aged_limit + INSTALLATION_MM, gauge)
                    self.assertEqual(bay["inert_gauge_body_mm"], [*PLANFORM_MM, gauge])
                    for thickness, result in bay["finished_thickness_cases_mm"].items():
                        air = opening - (float(thickness) + GROWTH_SCREEN_MM + INSTALLATION_MM)
                        self.assertAlmostEqual(result["residual_air_mm"], air, places=3)
                        self.assertEqual(result["passes"], air + 1e-8 >= REQUIRED_AIR_MM)

    def test_stock_harness_does_not_reach_either_planar_corridor(self):
        for file in ("shallow-clearance.json", "deeper-pocket-trial/clearance.json"):
            evidence = json.loads((CAD / file).read_text())
            for side, route_mm in (("Left", 67.96), ("Right", 70.60)):
                with self.subTest(file=file, side=side):
                    bay = evidence[side]["mockups"]["LiPol"]
                    corridor = bay["wire_corridor"]
                    length = sum(math.dist(a, b) for a, b in zip(
                        corridor["waypoints_mm"], corridor["waypoints_mm"][1:]))
                    self.assertAlmostEqual(length, route_mm, places=2)
                    self.assertAlmostEqual(corridor["floor_route_mm"], route_mm, places=2)
                    self.assertGreater(length, 53)  # 50 ±3 mm stock lead, before mating
                    self.assertEqual(bay["inert_gauge_lead_probe_mm"], [4.5, 5, 1.35])


if __name__ == "__main__":
    unittest.main()
