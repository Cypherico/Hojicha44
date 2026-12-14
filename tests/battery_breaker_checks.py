#!/usr/bin/env python3
"""Two-wire breaker regression, comparison, and electrical acceptance.

The fixture bounds VBAT capacitance and drives a limited CV/CC source when
enabled. It does not model nPM1304 die clamps, POR, or error recovery.
"""
import argparse
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from battery_disconnect_checks import CASES, CIRCUIT

BREAKER = CIRCUIT.with_name("battery-breaker.cir")
REVERSE = ("reverse-start", "reverse-skew", "reverse-no-usb")
MEASURES = ("low", "high", "voltage", "supply", "peak", "steady", "i2t", "pulse_us",
            "voltage_q2", "voltage_q3")


def simulate(case, *, vendor=None, fault=0, cold=False, worst=False, prebiased=False):
    pack, sense, usb, load = CASES[case]
    if cold:
        pack = "PWL(0 0 1m 0 1.02m 2.75)"
    if case in ("charge-low", "reverse-skew") and not prebiased:
        # Establish normal discharge first, then energize the charger.
        usb = "v(charge_enable)"
    off = case == "off"
    capacitance = 2.2 if worst else 4.7
    current = 0.1
    iq = 227 if worst else 81.2
    lag = 18 if worst else 3
    temperature = 60 if worst else 25
    if vendor:
        implementation = f'''.include "{vendor}"
.include "{CIRCUIT}"
Vsense id_source 0 {sense}
Rsense id_source id 1k
Xguard pin id port 0 battery_disconnect lag={lag}u
Evoltage2 q2 0 pin port 1
Evoltage3 q3 0 pin port 1
Bconsumption supply_meter 0 V=-i(Vpack)-i(Vsense)'''
        switch_line = f'Rswitch port rail {"1e12" if off else "0.1"}'
    else:
        implementation = f'''.include "{BREAKER}"
Xguard port rail 0 battery_breaker iq={iq}u lag={lag}u fault={fault}
Evoltage2 q2 0 xguard.intermediate xguard.common 1
Evoltage3 q3 0 xguard.sense xguard.intermediate 1
Bconsumption supply_meter 0 V=-i(Vpack)'''
        switch_line = f'Rswitch pin port {"1e12" if off else "0.1"}'
    # Only the breaker has a tens-of-milliseconds POR. Keep the same
    # contact timing and measurement windows for the pulse comparison.
    stop, settle = ("3m", "FROM=2.7m TO=2.9m") if vendor else ("115m", "FROM=109m TO=114m")
    deck = f"""Hojicha44 common battery fixture
Vpack cell 0 {pack}
Rpack cell pin 0.2
{switch_line}
{implementation}
Venable charge_enable 0 PWL(0 0 0.2m 0 0.201m 1)
Crail rail 0 {capacitance}u
Rload rail 0 {load}
Bcharger 0 rail I={usb}*max(0,min({current},(4.141-v(rail))*10))
Bi2t i2t 0 V=max(0,i(Vpack))^2
Bpulse pulse 0 V=5e5*(1+tanh((i(Vpack)-0.26)/0.005))
.options method=gear reltol=0.002
.temp {temperature}
.tran 1u {stop} 0 1u
.measure tran low MIN v(rail) FROM=1m TO=2m
.measure tran high MAX v(rail) FROM=0 TO={stop}
.measure tran voltage AVG v(rail) {settle}
.measure tran supply AVG v(supply_meter) {settle}
.measure tran peak MAX i(Vpack) FROM=1m TO=2m
.measure tran steady AVG i(Vpack) {settle}
.measure tran i2t INTEG v(i2t) FROM=1m TO=1.1m
.measure tran pulse_us INTEG v(pulse) FROM=1m TO=1.1m
.measure tran voltage_q2 MAX par('abs(v(q2))') FROM=0 TO={stop}
.measure tran voltage_q3 MAX par('abs(v(q3))') FROM=0 TO={stop}
.end
"""
    with TemporaryDirectory() as folder:
        path = Path(folder) / "test.cir"
        path.write_text(deck)
        run = subprocess.run(["ngspice", "-b", str(path)], capture_output=True,
                             text=True, timeout=30)
    values = {name: float(value) for name, value in
              re.findall(r"^(\w+)\s+=\s+([+\-\d.eE]+)", run.stdout, re.MULTILINE)
              if name in MEASURES}
    if run.returncode or set(values) != set(MEASURES) or "aborted" in run.stderr.lower():
        raise RuntimeError(run.stderr.strip() or f"Missing {set(MEASURES) - values.keys()}")
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", type=Path, help="DMP1045U library for old topology")
    parser.add_argument("--accept", action="store_true", help="require electrical acceptance")
    args = parser.parse_args()
    failures = []
    for worst in (False, True):
        for case in ("off", "discharge-low", "charge-low", *REVERSE):
            values = simulate(case, worst=worst)
            print(f"breaker {case}, adverse={worst}: {values}", flush=True)
            if case in REVERSE:
                if values["low"] < -0.3 or values["high"] > 4.65 or values["steady"] > 10e-6:
                    failures.append(f"{case}, adverse={worst}: VBAT excursion or sustained current")
                if values["pulse_us"] > 0.01:
                    failures.append(f"{case}, adverse={worst}: pulse envelope awaits pack evidence")
            if case == "off" and abs(values["supply"]) >= 10e-6:
                failures.append("Physical OFF exceeds 10 µA in model")
            if case == "discharge-low" and values["voltage"] < 2.5:
                failures.append("Low battery: VBAT fails the 2.5 V loaded margin target")
            if case == "charge-low" and values["supply"] > -0.09:
                failures.append("Charger path fails to sustain 90 mA")
    values = simulate("charge-low", prebiased=True)
    print(f"charger present before reconnection: {values}", flush=True)
    if values["supply"] > -0.09:
        failures.append("Prebiased charger: charge current fails to establish")
    for fault in (1, 2, 3):
        values = simulate("reverse-start", fault=fault, worst=True)
        print(f"single MOSFET short Q{fault}: {values}", flush=True)
        if values["low"] < -0.3 or values["steady"] > 10e-6:
            failures.append(f"Reversed pack with Q{fault} short bypasses safeguard")
    values = simulate("discharge-low", cold=True, worst=True)
    print(f"cold insertion: {values}", flush=True)
    if values["voltage"] < 2.5:
        failures.append("Cold insertion at 2.75 V latches off or fails loaded margin")
    if args.compare:
        for case in REVERSE:
            print(f"v0.6.7 experiment {case}: {simulate(case, vendor=args.compare.resolve(strict=True))}")
    if args.accept:
        failures.extend(("LTC4368 enabled protection IQ exceeds 10 µA",
                         "Controller timing and PMIC/pack transient SOA remain unqualified"))
    if failures:
        print("Open electrical gates:\n" + "\n".join(failures))
        if args.accept:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
