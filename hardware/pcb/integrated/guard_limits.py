#!/usr/bin/env python3
"""Independent LTC4365 divider and fault-energy bounds for the carrier."""
from itertools import product
import json

from design import GUARD_DIVIDER_OHM


def divider_bounds(resistors, tolerance):
    names = ("UV trip", "UV recover", "OV trip", "OV recover")
    values = dict((name, []) for name in names)
    # Independent ±10 nA monitor leakage and threshold/hysteresis limits.
    # ADI Rev B, p. 4.
    for multipliers in product((1 - tolerance, 1 + tolerance), repeat=3):
        top, middle, bottom = (r * scale for r, scale in zip(resistors, multipliers))
        for i_uv, i_ov, trip, hysteresis in product(
                (-1e-8, 1e-8), (-1e-8, 1e-8), (0.4925, 0.5075), (0.020, 0.032)):
            def uv(v_uv):
                v_ov = (v_uv / middle - i_ov) / (1/middle + 1/bottom)
                return v_uv + top * (i_uv + (v_uv - v_ov) / middle)

            def ov(v_ov):
                v_uv = v_ov + middle * (i_ov + v_ov / bottom)
                return v_uv + top * (i_uv + (v_uv - v_ov) / middle)

            for name, value in zip(names, (uv(trip), uv(trip + hysteresis),
                                          ov(trip), ov(trip - hysteresis))):
                values[name].append(value)
    return {name: [round(min(v), 5), round(max(v), 5)] for name, v in values.items()}


def transient_bounds():
    capacitance = 4.7e-6 * 1.10
    vbat = 4.20
    l_lead = 500e-9
    clearing_table_s = 0.2
    # Sensitivity low circuit resistance excludes channel resistance and
    # uses a fixed 50 mΩ downstream fault. Not a pack or fuse specification.
    damper_ohm = 1.47  # 1.5 ohm, including temperature and tolerance budget
    unfiltered_r = 0.05 + 0.8 + 0.10 + 0.05 + damper_ohm
    filtered_r = unfiltered_r + 3.30 * 0.99
    peak_unfiltered = vbat / unfiltered_r
    peak_filtered = vbat / filtered_r
    return {
        "startup_capacitor_max_J": 0.5 * capacitance * vbat**2,
        "C11_stored_energy_at_16V_J": 0.5 * 10.6e-9 * 16**2,
        "C13_stored_energy_at_16V_J": 0.5 * 10.6e-9 * 16**2,
        "harness_inductance_energy_at_unfiltered_short_J": 0.5 * l_lead * peak_unfiltered**2,
        "short_initial_upper_A_guards_on": {"before_R11": peak_unfiltered, "after_R11": peak_filtered},
        "R12_short_initial_W": {"before_R11": peak_unfiltered**2 * damper_ohm,
                                  "after_R11": peak_filtered**2 * damper_ohm},
        "R11_short_initial_W": peak_filtered**2 * 3.30 * 0.99,
        "R11_energy_J_for_illustrative_0.2s": peak_filtered**2 * 3.30 * 0.99 * clearing_table_s,
        "datasheet_25C_fuse_max_s_at_300pct": clearing_table_s,
        "note": "Stored and initial energy bounds do not predict clearing or repetitive SOA. "
                "The 0.2 s table row at 25 C cannot be applied as a clearing time at the calculated current.",
    }


def dc_fault_sensitivity():
    """Hold the fuse closed to screen dissipation before clearing.

    This is deliberately a sensitivity sweep, not a guarantee of pack or fuse
    resistance. Derive transient survival from the time-current/thermal curves
    and current/voltage waveforms on the assembled board.
    """
    fuse_rating_a = 0.200
    results = []
    for fuse_ohm, before_filter, fault_ohm in product(
            (0.40, 0.80, 1.10), (False, True), (0.05, 10.0)):
        combinations = []
        for pack_v, r11, r12 in product((2.75, 4.20), (3.267, 3.333), (1.47, 1.53)):
            # Minimum 50 mΩ assumed pack/lead plus 100 mΩ switch. Excluding
            # MOSFET on-resistance raises the envelope for path dissipation.
            load_r11 = 0 if before_filter else r11
            current = pack_v / (0.05 + fuse_ohm + 0.10 + r12 + load_r11 + fault_ohm)
            combinations.append((current, current**2 * load_r11, current**2 * r12,
                                 current**2 * fault_ohm))
        peaks = [round(max(values), 6) for values in zip(*combinations)]
        results.append({
            "fuse_ohm_assumption": fuse_ohm, "fault_before_R11": before_filter,
            "fault_ohm": fault_ohm, "max_A": peaks[0], "max_R11_W": peaks[1],
            "max_R12_W": peaks[2], "max_fault_W": peaks[3],
            "below_lowest_specified_overload_test_current": peaks[0] < 2 * fuse_rating_a,
        })
    return results


def main():
    before = divider_bounds((715_000, 68_100, 100_000), 0.0145)
    # KOA RN73H 0.1% initial, ±25 ppm/K over 45 K, 0.05% solder-heat
    # shift and 0.1% standard-mode endurance. The ageing term budgets
    # the published accelerated test, with a separate larger drift sweep.
    tolerance = 0.001 + 45 * 25e-6 + 0.0005 + 0.001
    after = divider_bounds(GUARD_DIVIDER_OHM, tolerance)
    larger_drift = divider_bounds(GUARD_DIVIDER_OHM, tolerance - 0.001 + 0.005)
    if not (after["UV trip"][0] >= 2.60):
        raise ValueError(after)
    if not (after["OV trip"][1] <= 4.65):
        raise ValueError(after)
    print(json.dumps({"v0.7.1_guard_V": before, "v0.7.2_guard_V": after,
                      "worst_case_UV_reserve_above_2p5V_V": round(after["UV trip"][0] - 2.5, 5),
                      "resistor_corner_including_aging_fraction": tolerance,
                      "resistor_drift_sensitivity_at_0p5pct_V": larger_drift,
                      "engineering_transient_bounds": transient_bounds(),
                      "closed_fuse_dc_sensitivities": dc_fault_sensitivity()}, indent=2))


if __name__ == "__main__":
    main()
