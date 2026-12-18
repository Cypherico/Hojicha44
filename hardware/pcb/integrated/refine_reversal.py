#!/usr/bin/env python3
"""Adversarial timestep replay of the audit's two reverse-while-on cases."""
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

from fault_check import BAT_MIN, BAT_MAX, FET_LIMITS, FET_VDS_DESIGN_MAX, deck


def sweep(case, temp, delay, cap, loop, output):
    # The model is already in DC equilibrium at t=0. Keep the original
    # one millisecond preroll as a separate cross-check at the 1 ns point.
    metrics = ("vbat_low", "vbat_high", "q1", "q2", "vgs")
    results = []
    for preroll, step in [(1_000, 2_000), (1_000, 1), (1, 2), (1, 1), (1, .5), (1, .1)]:
        source = deck(case, temp, delay, .05, cap, 500, .8, bypass_nf=9.4,
                      bypass_nh=loop, preroll_us=preroll)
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
        results.append({"max_step_ns": step, "preroll_us": preroll, **findings})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--accept", action="store_true", help="return failure if a model or voltage screen fails")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as scratch:
        cases = [("reverse_while_on", 60, 12, 2.2, 15),
                 ("reverse_while_on_no_usb", -20, 8, 1.0, 10)]
        data = {case[0]: sweep(*case, Path(scratch)) for case in cases}
        args.output.write_text(json.dumps(data, indent=2) + "\n")
    if args.accept and not all(result.get("voltage_screen_pass") is True
                               for sweeps in data.values() for result in sweeps):
        raise SystemExit("Refined reversal has electrical limit violations or model failures")
