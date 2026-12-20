"""Screen sustained fault coverage separately from transient SPICE evidence."""
import argparse
from collections import Counter
from itertools import product
import math
import json
from pathlib import Path

from fault_check import LIMIT_LABELS, METRICS, SCENARIOS

# Same conservative DC path terms as guard_limits. A sensitivity envelope
# with the fuse held closed cannot establish the physical fuse clearing time.
SOURCE_V = 4.2
BASE_OHM = 0.05 + 0.10 + 1.47   # pack/lead, power switch and R12
R11_MIN_OHM = 3.267
RATED_FUSE_A = .200
OVERLOAD_TEST_A = .400
SHUNT_OHM = .33
SHUNT_TOLERANCE = .01
# ADI LTC4368 Rev C, electrical characteristics with VOUT = VIN.
# The hard short row at 12 V uses a different test condition.
FORWARD_SENSE_V = (.040, .060)
REVERSE_SENSE_V = (.042, .058)


def power_under_limit(series_ohm, limit_a):
    # P_fault = I*(V - I*R_series). Its maximum on an allowed current
    # interval is the parabola vertex or its right endpoint.
    current = min(limit_a, SOURCE_V / (2 * series_ohm))
    voltage = SOURCE_V - current * series_ohm
    return {"current_A": round(current, 6), "fault_ohm": round(voltage / current, 6),
            "fault_W": round(current * voltage, 6)}


def dc_screen():
    cases = []
    shunt_low = SHUNT_OHM * (1 - SHUNT_TOLERANCE)
    shunt_high = SHUNT_OHM * (1 + SHUNT_TOLERANCE)
    forward_max = FORWARD_SENSE_V[1] / shunt_low
    thresholds = {"fuse_rated_current": RATED_FUSE_A,
                  "lowest_published_overload_test_current": OVERLOAD_TEST_A,
                  "proposed_forward_breaker_max_trip": forward_max}
    for fuse_r, series_r11 in product((.40, 1.10), (0, R11_MIN_OHM)):
        resistance = BASE_OHM + fuse_r + series_r11
        cases.append({"assumed_fuse_ohm": fuse_r, "downstream_of_R11": bool(series_r11),
                      "maximum_sustained_fault_sensitivity": {
                          name: power_under_limit(resistance, ceiling)
                          for name, ceiling in thresholds.items()}})
    return {"cases": cases,
            "breaker_trip_A": {
                direction: [round(low / shunt_high, 6), round(high / shunt_low, 6)]
                for direction, (low, high) in (("forward", FORWARD_SENSE_V),
                                               ("reverse", REVERSE_SENSE_V))},
            "breaker_note": "Near-equal VIN/VOUT only. Omitting the shunt from series damping "
                            "conservatively raises local fault power. Startup, large voltage "
                            "differential and dynamic timing require separate review."}


def hotspot_thermal_limit(fault_watts, ambient_c, limit_c):
    """Maximum steady hotspot-to-ambient K/W for an assumed material limit."""
    if fault_watts <= 0 or ambient_c >= limit_c:
        raise ValueError("A positive heat source and a temperature allowance are required")
    return (limit_c - ambient_c) / fault_watts


def reconcile(bounded, vendor):
    allowed = {"converged_no_screen_violation", "qualification_hold", "limit_violation", "model_failure"}
    def indexed(report):
        cases = {json.dumps(row["conditions"], sort_keys=True): row for row in report["cases"]}
        temperatures = (-20, 25, 60)
        expected = {(scenario, temperature): 7 if "reverse" in scenario else 1
                    for scenario, temperature in product(SCENARIOS, temperatures)}
        actual = Counter((row["conditions"]["scenario"], row["conditions"]["temperature_c"])
                         for row in cases.values())
        if len(cases) != len(report["cases"]) or actual != expected:
            raise ValueError("Duplicate or missing fault cases in the full sweep")
        counts = Counter(row["status"] for row in cases.values())
        if counts != report["counts"] or not counts.keys() <= allowed:
            raise ValueError("Fault status receipt is inconsistent")
        for row in cases.values():
            if row["status"] == "model_failure":
                if row.get("metrics") or not row.get("error"):
                    raise ValueError("Aborted fault case lacks distinct diagnostic evidence")
            else:
                metrics = row.get("metrics", {})
                findings = row.get("findings", [])
                if set(METRICS) - metrics.keys() or not all(map(math.isfinite, metrics.values())):
                    raise ValueError("Converged fault case lacks complete finite measurements")
                status = ("limit_violation" if set(findings) & set(LIMIT_LABELS) else
                          "qualification_hold" if findings else "converged_no_screen_violation")
                if row["status"] != status:
                    raise ValueError("Fault case classification disagrees with findings")
        return cases
    b, v = indexed(bounded), indexed(vendor)
    if (bounded["model"], vendor["model"]) != ("bounded_switch", "unchanged_vendor") or b.keys() != v.keys() or (
            bounded["hardware_revision"], bounded["fuse_ohms"]) != (
            vendor["hardware_revision"], vendor["fuse_ohms"]):
        raise ValueError("Fault comparison needs matched bounded and unmodified-vendor sweeps")
    return {
        "bounded_status": bounded["counts"],
        "vendor_status": vendor["counts"],
        "hold_reasons": dict(Counter(reason for row in b.values()
                                    if row["status"] == "qualification_hold"
                                    for reason in row["findings"])),
        "vendor_abort_temperature_C": dict(Counter(row["conditions"]["temperature_c"]
                                                    for row in v.values()
                                                    if row["status"] == "model_failure")),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bounded", type=Path)
    parser.add_argument("vendor", type=Path)
    args = parser.parse_args()
    dc = dc_screen()
    worst = dc["cases"][0]["maximum_sustained_fault_sensitivity"]
    thermal = {name: round(hotspot_thermal_limit(case["fault_W"], 60, 85), 2)
               for name, case in worst.items()}
    print(json.dumps({"dc": dc, "illustrative_hotspot_K_per_W_at_60C_for_85C": thermal,
                      "sweep": reconcile(
        json.loads(args.bounded.read_text()), json.loads(args.vendor.read_text()))}, indent=2))
