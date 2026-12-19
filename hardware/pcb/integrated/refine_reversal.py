#!/usr/bin/env python3
"""Adversarial timestep replay of the audit's two reverse-while-on cases."""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

from fault_check import BAT_MIN, BAT_MAX, FET_LIMITS, FET_VDS_DESIGN_MAX, GUARD_DAMPING_OHM, GUARD_SNUBBER_NF, deck


STEPS = ((1000, 2000), (1000, 1), (1, 2), (1, 1), (1, .5), (1, .1))


def sweep(case, temp, delay, cap, loop, output, *, snubber_nf=0, snubber_nh=2, steps=STEPS, damper_ohm=0, fuse_ohm=.8, harness_nh=500):
    # The model is already in DC equilibrium at t=0. Keep the original
    # one millisecond preroll as a separate cross-check at the 1 ns point.
    metrics = ("vbat_low", "vbat_high", "q1", "q2", "vgs")
    results = []
    for preroll, step in steps:
        source = deck(case, temp, delay, .05, cap, harness_nh, fuse_ohm, bypass_nf=9.4,
                      bypass_nh=loop, preroll_us=preroll, snubber_nf=snubber_nf, snubber_nh=snubber_nh,
                      damper_ohm=damper_ohm, damper_nh=10)
        short = source[:source.index(".tran")]
        text = short + f""".tran 0.25u {preroll + 35}u 0 {step}n
.meas tran vbat_low MIN v(vbat)
.meas tran vbat_high MAX v(vbat)
.meas tran q1 MAX v(q1_vds)
.meas tran q2 MAX v(q2_vds)
.meas tran vgs MAX v(fet_vgs)
.end
"""
        path = output / f"{case}-{temp}-{preroll}-{step}.cir"
        path.write_text(text)
        run = subprocess.run(["ngspice", "-b", str(path)], text=True, capture_output=True, timeout=60)
        findings = {k: float(v) for k, v in re.findall(
            rf"(?m)^({'|'.join(metrics)})\s+=\s+([-+0-9.eE]+)", run.stdout)}
        if (run.returncode or len(findings) != len(metrics)
                or not all(map(math.isfinite, findings.values()))
                or re.search(r"(?i)abort|timestep too small", run.stdout + run.stderr)):
            findings = {"model_failure": run.stderr.strip()}
        else:
            findings["voltage_screen_pass"] = (
                BAT_MIN <= findings["vbat_low"] <= findings["vbat_high"] <= BAT_MAX
                and max(findings["q1"], findings["q2"]) <= FET_VDS_DESIGN_MAX
                and findings["vgs"] < FET_LIMITS["vgs"])
        results.append({"max_step_ns": step, "preroll_us": preroll, "effective_vbat_uf": cap,
                        "temperature_c": temp, "gate_delay_us": delay,
                        "snubber_nf": snubber_nf, "snubber_loop_nh": snubber_nh,
                        "damper_ohm": damper_ohm, "fuse_ohm": fuse_ohm, "harness_nh": harness_nh,
                        **findings})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--accept", action="store_true", help="return failure if a model or voltage screen fails")
    legacy = parser.add_mutually_exclusive_group()
    legacy.add_argument("--legacy-v074", action="store_true",
                        help="replay original v0.7.4 component bounds")
    legacy.add_argument("--legacy-v075", action="store_true", help="replay the undamped v0.7.5 guard")
    parser.add_argument("--snubber-loop-nh", type=float, default=8.0,
                        help="effective series loop inductance including package ESL")
    args = parser.parse_args()
    if not math.isfinite(args.snubber_loop_nh) or args.snubber_loop_nh <= 0:
        parser.error("snubber loop inductance must be positive and finite")
    with tempfile.TemporaryDirectory() as scratch:
        cases = [("reverse_while_on", 60, 12, 2.2 if args.legacy_v074 else 3.3, 15),
                 ("reverse_while_on_no_usb", -20, 8, 1.0 if args.legacy_v074 else 2.0, 10)]
        snubber = 0 if args.legacy_v074 else round(GUARD_SNUBBER_NF * .94, 3)
        damper = 0 if args.legacy_v074 or args.legacy_v075 else GUARD_DAMPING_OHM * .98
        data = {case[0]: sweep(*case, Path(scratch), snubber_nf=snubber, snubber_nh=args.snubber_loop_nh,
                               damper_ohm=damper)
                for case in cases}
        if not args.legacy_v074:
            data["reverse_while_on_no_usb_combined_corner"] = sweep(
                "reverse_while_on_no_usb", -20, 12, 2.0, 15, Path(scratch),
                snubber_nf=snubber, snubber_nh=args.snubber_loop_nh, damper_ohm=damper)
        if damper:
            for case, temp in (("reverse_while_on", 60), ("reverse_while_on_no_usb", -20)):
                data[case + "_reduced_fuse_long_lead"] = sweep(
                    case, temp, 12, 2.0, 15, Path(scratch), snubber_nf=snubber,
                    snubber_nh=max(12, args.snubber_loop_nh), damper_ohm=damper,
                    fuse_ohm=.4, harness_nh=1000, steps=((1, 2), (1, .5), (1, .1)))
        args.output.write_text(json.dumps(data, indent=2) + "\n")
    if args.accept and not all(result.get("voltage_screen_pass") is True
                               for sweeps in data.values() for result in sweeps):
        raise SystemExit("Refined reversal has electrical limit violations or model failures")
