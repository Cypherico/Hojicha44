#!/usr/bin/env python3
"""Protection bias regression and optional vendor-model contact simulations.

For SPICE, supply the Diodes Inc. DMP1045U and DMN2004K model files.
The pack, PPTC and charger are approximations. Large modeled contact
currents remain a qualification finding regardless of this regression.
"""
import argparse
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware/pcb/generators"))
from battery_circuit import PARTS

BASELINE = 10000, 10000, 4700, 22e-9


def values():
    installed = {part.reference.format("L"): part.value for part in PARTS}
    resistors = [float(installed[f"R_L{i}"].removesuffix("k")) * 1000 for i in (4, 5, 6)]
    return *resistors, float(installed["C_L1"].removesuffix("nF")) * 1e-9


def bias(terminal_v, parts, tolerance=1.0):
    r4, r5, r6, _ = parts
    return terminal_v / tolerance * (1/r4 + 1/(1000+r5) + 1/r6)


def spice(pm, nm, parts, scenario, temp, *, diagnostics=False):
    r4, r5, r6, cap = parts
    if scenario == "off":
        supply = "Vbat cell 0 3.7\nRpack cell pack 0.35\nRid pack id_gate 1k"
        switch, usb = "1e12", 0
    elif scenario.startswith("reverse-"):
        sense_release = "0.50m 3.8 0.501m 0" if scenario == "reverse-sense-first" else (
            "1.50m 3.8 1.501m 0")
        supply = f"""Vbat cell 0 PWL(0 3.8 1m 3.8 1.001m -4.2 15m -4.2)
Rpack cell pack 0.35
Vid pack_id 0 PWL(0 3.8 {sense_release} 15m 0)
Rid pack_id id_gate 1k"""
        switch, usb = "0.1", int(scenario != "reverse-no-usb")
    else:
        supply = """Vbat cell 0 4.2
Rpack cell pack 0.35
Rid pack id_gate 1k"""
        switch, usb = "0.1", 0
    source_current = "-i(Vbat)-i(Vid)" if scenario.startswith("reverse-") else "-i(Vbat)"
    extra = """
Bpulse pulse 0 V=u(i(Vbat)-0.260)
.measure tran pulse_seconds INTEG v(pulse) FROM=1m TO=1.1m
.measure tran q1_vgs_min MIN par('v(gate)-v(common)') FROM=1m TO=1.1m
.measure tran q1_vds_min MIN par('v(pack)-v(common)') FROM=1m TO=1.1m
.measure tran q2_vds_max MAX par('v(polarity)-v(common)') FROM=1m TO=1.1m
""" if diagnostics else ""
    deck = f"""Hojicha44 battery protection {scenario}
.include "{pm}"
.include "{nm}"
{supply}
Ridg id_gate 0 {r5}
Rfused pack 0 {r4}
XQ1 pack gate common DMP1045U
XQ2 polarity gate common DMP1045U
XQ3 gate id_gate enable DMN2004K
XQ4 enable pack 0 DMN2004K
Rg common gate {r6}
Cg common gate {cap}
RPTC polarity fused 0.65
Rsw fused raw {switch}
Craw raw 0 4.7u
Bcharger 0 raw I={usb}*max(0,min(0.1,(4.141-v(raw))*10))
Rload raw 0 {220 if scenario == "operating" else 1000000}
Bstress stress 0 V=i(Vbat)*i(Vbat)
.options method=gear reltol=0.005
.temp {temp}
.tran 1u 15m
.measure tran total AVG par('{source_current}') FROM=12m TO=14m
.measure tran raw_min MIN v(raw) FROM=1m TO=2m
.measure tran raw_final AVG v(raw) FROM=12m TO=14m
.measure tran peak_reverse MAX i(Vbat) FROM=1m TO=2m
.measure tran stress_i2t INTEG v(stress) FROM=1m TO=1.1m
{extra}
.end
"""
    with TemporaryDirectory() as folder:
        path = Path(folder) / "protection.cir"
        path.write_text(deck)
        run = subprocess.run(["ngspice", "-b", str(path)], text=True, capture_output=True)
    readings = {name: float(value) for name, value in
                re.findall(r"^(\w+)\s+=\s+([+\-\d.eE]+)", run.stdout, re.MULTILINE)}
    expected = {"total", "raw_min", "raw_final", "peak_reverse", "stress_i2t"}
    if diagnostics:
        expected |= {"pulse_seconds", "q1_vgs_min", "q1_vds_min", "q2_vds_max"}
    missing = expected - readings.keys()
    if run.returncode or missing or re.search(r"aborted|timestep too small", run.stderr, re.I):
        raise RuntimeError(f"ngspice exit {run.returncode}, missing {sorted(missing)}: "
                           f"{run.stderr.strip()}")
    return {name: readings[name] for name in sorted(expected)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spice-models", nargs=2, type=Path, metavar=("PMOS", "NMOS"))
    parser.add_argument("--reverse-diagnostics", action="store_true",
                        help="also compare contact order and USB presence at 25 °C")
    args = parser.parse_args()
    if args.reverse_diagnostics and not args.spice_models:
        parser.error("--reverse-diagnostics requires --spice-models")
    design = values()
    print(f"3.7 V nominal resistive bias: {1e6*bias(3.7, BASELINE):.2f} µA baseline, "
          f"{1e6*bias(3.7, design):.2f} µA prototype")
    print(f"4.2 V with −1% resistors: {1e6*bias(4.2, design, 0.99):.2f} µA "
          "prototype, excluding semiconductor leakage")
    assert bias(4.2, design, 0.99) < 180e-6, "interim protection bias budget exceeded"
    assert bias(4.2, BASELINE, 0.99) > 180e-6, "baseline negative control must fail"
    assert 30e-6 <= design[2] * design[3] <= 120e-6, "discrete turn-off RC drift"
    if not args.spice_models:
        return
    pm, nm = [path.resolve(strict=True) for path in args.spice_models]
    failures = []
    for temp in (-10, 25, 60):
        for scenario in ("off", "operating", "reverse-skew"):
            readings = []
            for name, parts in (("baseline", BASELINE), ("prototype", design)):
                try:
                    result = spice(pm, nm, parts, scenario, temp)
                except RuntimeError as error:
                    failure = f"{temp:+} °C {scenario} {name}: integration failed: {error}"
                    print(failure)
                    failures.append(failure)
                    continue
                print(f"{temp:+} °C {scenario} {name}: {result}")
                readings.append(result)
            if len(readings) != 2:
                continue
            before, after = readings
            if scenario == "off":
                assert after["total"] < 0.12 * before["total"]
            if scenario == "operating":
                assert after["raw_final"] > 4.0
            if scenario == "reverse-skew":
                assert after["raw_final"] >= 4.10
                assert after["raw_min"] >= before["raw_min"] - 0.05
                assert after["stress_i2t"] <= before["stress_i2t"] * 1.05
                if after["peak_reverse"] > 0.26:
                    print("  QUALIFICATION HOLD: transient exceeds normal LiPol discharge rating.")
    if args.reverse_diagnostics:
        for scenario in ("reverse-skew", "reverse-sense-first", "reverse-no-usb"):
            try:
                result = spice(pm, nm, design, scenario, 25, diagnostics=True)
            except RuntimeError as error:
                failures.append(f"{scenario}: {error}")
                print(failures[-1])
            else:
                energy = 0.35 * result["stress_i2t"]
                print(f"Diagnostic {scenario}: {result}; model source resistor {energy:.3g} J")
    if failures:
        raise SystemExit(f"Electrical simulation incomplete: {len(failures)} failed runs")


if __name__ == "__main__":
    main()
