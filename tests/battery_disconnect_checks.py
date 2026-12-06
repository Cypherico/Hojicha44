#!/usr/bin/env python3
"""Exercise the experimental battery disconnect in ngspice.

Supply the Diodes Inc. DMP1045U vendor library as the positional argument.
A behavioral timing sweep is a screen, not a substitute for fixture data.
"""
import argparse
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

CIRCUIT = Path(__file__).resolve().parents[1] / "hardware/pcb/circuits/battery-disconnect.cir"
MEASUREMENTS = {"rail_min", "rail_final", "pack_idle", "peak", "exposure", "energy", "reverse_final", "pulse_us"}
CASES = {
    "off": ("3.7", "3.7", "0", "1G"),
    "off-full": ("4.2", "4.2", "0", "1G"),
    "discharge-low": ("2.75", "2.75", "0", "72"),
    "charge-low": ("2.75", "2.75", "1", "1G"),
    "reverse-start": ("-4.2", "-4.2", "1", "1G"),
    "reverse-short-q1": ("-4.2", "-4.2", "1", "1G"),
    "reverse-skew": ("PWL(0 3.8 1m 3.8 1.001m -4.2)", "PWL(0 3.8 1.5m 3.8 1.501m 0)", "1", "1G"),
    "reverse-no-usb": ("PWL(0 4.2 1m 4.2 1.001m -4.2)", "PWL(0 4.2 1.5m 4.2 1.501m 0)", "0", "105"),
    "sense-bounce": ("3.7", "PWL(0 3.7 1m 3.7 1.001m 0 1.03m 0 1.031m 3.7)", "1", "1G"),
    "usb-bounce": ("3.7", "3.7", "V(usb)", "105"),
}


def simulate(vendor, case, temperature, lag, *, adverse=False):
    pack, sense, usb, load = CASES[case]
    off = case.startswith("off")
    bias_window = "FROM=0.8 TO=0.9" if off else "FROM=0.7m TO=0.9m"
    step, stop = ("10u", "1") if off else ("0.2u", "3m")
    deck = f"""Hojicha44 experimental battery disconnect: {case}
.include "{vendor}"
.include "{CIRCUIT}"
Vpack cell 0 {pack}
Rpack cell pin 0.2
Vsense id_source 0 {sense}
Rsense id_source id 1k
Xguard pin id rail 0 battery_disconnect lag={lag}u iq={4 if adverse else 1}u ballast={2.178 if adverse else 2.2} fault_q1={0.001 if case == "reverse-short-q1" else "1T"}
Rswitch rail raw {"1T" if off else "0.1"}
Crail raw 0 {2.2 if adverse else 4.7}u
Cpad rail 0 20p
Rload raw 0 {load}
Vusb usb 0 PWL(0 0 1m 0 1.001m 1 1.7m 1 1.701m 0)
Bcharger 0 rail I={usb}*max(0,min(0.1,(4.141-v(raw))*10))
Bstress stress 0 V=max(0,i(Vpack))^2
Bpulse pulse 0 V=5e5*(1+tanh((i(Vpack)-0.26)/0.005))
Benergy energy 0 V=abs(v(pin,rail)*i(Vpack))
.options method=gear reltol=0.002
.temp {temperature}
.tran {step} {stop} 0 {step}
.measure tran rail_min MIN v(raw) FROM=1m TO=2m
.measure tran rail_final AVG v(raw) FROM=2.7m TO=2.9m
.measure tran pack_idle AVG par('-i(Vpack)-i(Vsense)') {bias_window}
.measure tran peak MAX i(Vpack) FROM=1m TO=2m
.measure tran exposure INTEG v(stress) FROM=1m TO=1.1m
.measure tran energy INTEG v(energy) FROM=1m TO=1.1m
.measure tran pulse_us INTEG v(pulse) FROM=1m TO=1.1m
.measure tran reverse_final AVG i(Vpack) FROM=2.7m TO=2.9m
.end
"""
    with TemporaryDirectory() as directory:
        path = Path(directory) / "test.cir"
        path.write_text(deck)
        result = subprocess.run(["ngspice", "-b", str(path)], capture_output=True, text=True, timeout=30)
    readings = {key: float(value) for key, value in
                re.findall(r"^(\w+)\s+=\s+([+\-\d.eE]+)", result.stdout, re.MULTILINE)
                if key in MEASUREMENTS}
    if result.returncode or readings.keys() != MEASUREMENTS or "aborted" in result.stderr.lower():
        raise RuntimeError(result.stderr.strip() or f"missing {MEASUREMENTS - readings.keys()}")
    return readings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vendor", type=Path)
    args = parser.parse_args()
    vendor = args.vendor.resolve(strict=True)
    failures = []
    for temperature, lag in ((-10, 3), (25, 3), (60, 3), (60, 10)):
        for case in CASES:
            label = f"{temperature:+} °C, {lag} µs response, {case}"
            try:
                readings = simulate(vendor, case, temperature, lag, adverse=lag == 10)
            except RuntimeError as error:
                failures.append(f"{label}: {error}")
                continue
            print(label, readings)
            if case.startswith("off") and not 0 < readings["pack_idle"] < 10e-6:
                failures.append(f"{label}: protection bias outside budget")
            if case == "discharge-low" and readings["rail_final"] < 2.5:
                failures.append(f"{label}: loaded output below 2.5 V screening floor")
            if case == "charge-low" and readings["pack_idle"] > -0.09:
                failures.append(f"{label}: failed to carry charger current")
            if case == "reverse-short-q1":
                if readings["reverse_final"] < 0.09:
                    failures.append(f"{label}: expected unprotected charger fault path missing")
                continue
            if case.startswith("reverse") and readings["reverse_final"] > 10e-6:
                failures.append(f"{label}: sustained reverse current exceeds 10 µA")
            if case.startswith("reverse") and readings["rail_min"] < -0.3:
                failures.append(f"{label}: protected rail fell below -0.3 V screening floor")
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
