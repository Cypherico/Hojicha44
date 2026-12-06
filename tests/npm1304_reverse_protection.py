#!/usr/bin/env python3
"""Run standalone Hojicha44 LP272247 / nPM1304 VBAT ngspice envelopes."""
from __future__ import annotations

import argparse
import concurrent.futures
import itertools
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from pathlib import Path

CIRCUIT = (Path(__file__).resolve().parents[1] / "hardware/pcb/circuits"
           / "npm1304-reverse-protection.cir")
CONNECT = "PWL(0 0 1m 0 1.001m 1)"
END = 0.8
REINSERT = .25


@dataclass(frozen=True)
class Case:
    name: str
    cell: float = 3.7
    reverse: bool = False
    usb: bool = False
    charge: float = .08
    vbus: float = 5
    cv: float = 4.25
    prebias: float = 0
    cap: str = "2.2u"
    esr: str = ".03"
    rpack: float = .12
    lead: str = "150n"
    load: float = 0
    positive: str = CONNECT
    negative: str = CONNECT
    witness: str = CONNECT
    adapter: str = "normal"
    transition: bool = False
    late: float = .00099
    stop: float = END
    precharge: bool = False
    knobs: str = ""
    temp: float = 25
    expected: str = "normal"
    contact_edges: tuple[float, ...] = ()


def deck(case):
    normal_controls = ("0 0", "0 0") if case.reverse else ("cp 0", "cn 0")
    reverse_edge = f"PWL(0 0 {REINSERT} 0 {REINSERT + 1e-6} 1)"
    sense_from = "black" if case.adapter != "upstream_reversed" else "red"
    charge = case.charge if case.usb else 0
    reverse_positive = reverse_edge if case.transition else case.positive if case.reverse else "0"
    reverse_negative = reverse_edge if case.transition else case.negative if case.reverse else "0"
    trickle = "* (.1+.9*min(max((V(vbat)-2.9)*1k,0),1))" if case.precharge else ""
    edges = case.contact_edges or (case.late + 10e-6,)
    measurements = []
    for index, edge in enumerate(edges):
        next_edge = edges[index + 1] - 10e-6 if index + 1 < len(edges) else case.stop
        window = f"FROM={edge + 50e-6} TO={next_edge}"
        measurements.extend((
            f".meas tran draw_{index} MAX V(icell) {window}",
            f".meas tran chg_{index} MIN V(icell) {window}",
            f".meas tran edge_{index} INTEG V(abs_current) FROM={edge - 10e-6} TO={edge + 50e-6}",
        ))
    contact_measures = "\n".join(measurements)
    # Nordic USB-valid headroom implemented with the stricter rising
    # threshold; always-allowed full CC below CV bounds pack exposure above
    # the documented charger trickle/disabled modes. No negative pin clamp.
    return f"""* {case.name}
.include "{CIRCUIT}"
.temp {case.temp}
.options reltol=0.001 abstol=1e-11 method=gear
Vcell cell black {case.cell}
Rcell cell wire {case.rpack}
Lwire wire red {case.lead}
Rwire_damp wire red 200
Rloose_red red 0 100g
Rloose_black black 0 100g
Vpack_meter shell raw 0
Vctl_p cp 0 {case.positive}
Vctl_n cn 0 {case.negative}
Vctl_id ci 0 {case.witness}
Snormalp red shell {normal_controls[0]} contact
Snormaln black 0 {normal_controls[1]} contact
Sreversep black shell cr 0 contact
Sreversen red 0 cgnd 0 contact
Vctl_r cr 0 {reverse_positive}
Vctl_g cgnd 0 {reverse_negative}
.model contact SW(RON=.015 ROFF=1e10 VT=.5 VH=.08)
R1 {sense_from} witness 100k
Switness witness id ci 0 contact
Xprotect raw 0 id vbat protect params: {case.knobs}
Rcap vbat capacitance {case.esr}
Cvbat capacitance 0 {case.cap} IC={case.prebias}
Cfixture raw 0 25p
Cwire red black 30p
Rmonitor vbat 0 1g
Vusb usb 0 {case.vbus if case.usb else 0}
Bcharger 0 vbat I={charge}*min(max(({case.cv}-V(vbat))*10,0),1)
+ *min(max((V(usb)-V(vbat)-.21)*10,0),1) {trickle}
* Do not draw the VSYS load during POR or when the PMIC brownout has reset.
Bload vbat 0 I={case.load}*min(max((V(vbat)-2.3)*1k,0),1)
Bcell_i icell 0 V=-I(Vcell)
* Integrate the contact edge and settling interval separately.
Babs abs_current 0 V=abs(V(icell))
Bprotect_drop drop 0 V=V(raw,vbat)
Bds1 ds1 0 V=abs(V(raw,xprotect.mid))
Bds3 ds3 0 V=abs(V(xprotect.mid,xprotect.common))
Bds2 ds2 0 V=abs(V(vbat,xprotect.common))
Bgs gs 0 V=max(abs(V(xprotect.gate,xprotect.common)),abs(V(xprotect.gate1,xprotect.mid)))
.ic V(vbat)={case.prebias} V(xprotect.common)={max(case.prebias-.4,0)}
+ V(xprotect.gate)={max(case.prebias-.4,0)}
.tran 20u {case.stop} 0 20u uic
.meas tran vmin MIN V(vbat) FROM=.0009 TO={case.stop}
.meas tran vmax MAX V(vbat) FROM=.0009 TO={case.stop}
.meas tran vfinal FIND V(vbat) AT={case.stop-.002}
.meas tran iq AVG V(icell) FROM={case.stop-.004} TO={case.stop-.001}
.meas tran peakdraw MAX V(icell) FROM={case.late} TO={case.stop}
.meas tran peakcharge MIN V(icell) FROM={case.late} TO={case.stop}
.meas tran drop FIND V(drop) AT={case.stop-.002}
.meas tran idfinal FIND V(id) AT={case.stop-.002}
{contact_measures}
.meas tran valid_final FIND V(xprotect.valid) AT={case.stop-.002}
.meas tran ds1 MAX V(ds1) FROM=.0009 TO={case.stop}
.meas tran ds2 MAX V(ds2) FROM=.0009 TO={case.stop}
.meas tran ds3 MAX V(ds3) FROM=.0009 TO={case.stop}
.meas tran gs MAX V(gs) FROM=.0009 TO={case.stop}
.end
"""


MEASURE = re.compile(
    r"^(vmin|vmax|vfinal|iq|peakdraw|peakcharge|drop|idfinal|ds[123]|gs|valid_final|"
    r"(?:draw|chg|edge)_\d+)\s*=\s*([-+.\deE]+)", re.M)


def vendor_circuit(library, directory):
    """Use a supplied Diodes D-G-S model without redistributing it."""
    match = re.search(r"^\s*\.subckt\s+DMP2035U\b[^\n]*\n(.*?)^\.ends\b[^\n]*",
                      library.read_text(errors="replace"), re.I | re.M | re.S)
    if not match:
        raise ValueError("DMP2035U subcircuit missing from supplied file")
    model = ".subckt DMP2035U 10 20 30\n" + match[1] + ".ends DMP2035U\n"
    circuit = CIRCUIT.read_text()
    circuit = re.sub(r"pmos params: ron=\{ron\} vt=\{vt\} beta=\{beta\} cf=\{cf\}( leak=\{leak\})?",
                     "DMP2035U", circuit)
    path = directory / "dmp2035-vendor-circuit.cir"
    path.write_text(circuit + "\n" + model)
    return path


def check_kicad_netlist(path):
    """Match every simulation component's pin nodes to the exported schematic."""
    expected = {
        "ADAPTER_MINUS": "J1.2 J2.3 R1.1",
        "ADAPTER_PLUS": "J1.1 J2.1",
        "ADAPTER_WITNESS": "J2.2 R1.2",
        "COMMON": "C2.2 Q2.2 Q3.2 R10.1 R8.1",
        "GATE": "C2.1 Q2.1 Q3.1 R8.2 R9.2",
        "GATE1": "C3.1 D1.1 Q1.1 R11.2 R12.2",
        "GND": "C1.2 D1.2 J3.3 J4.2 R5.2 U1.2",
        "GUARD": "D2.1 Q4.3",
        "IN_MINUS": "R3.2 R4.2 R5.1 U1.4",
        "IN_PLUS": "R6.2 R7.2 U1.3",
        "MID": "C3.2 Q1.2 Q3.3 R11.1",
        "OUT": "R9.1 U1.1",
        "PACK": "J3.1 Q1.3 Q4.1 R2.1 R3.1",
        "PILOT": "J3.2 Q4.2 R2.2 R6.1",
        "REF": "R4.1 R7.1 U1.5",
        "SINK1": "D2.2 R12.1",
        "SUPPLY": "C1.1 R10.2 U1.6",
        "VBAT": "J4.1 Q2.3",
    }
    root = ET.parse(path)
    actual = {
        net.get("name").lstrip("/"): {f"{node.get('ref')}.{node.get('pin')}" for node in net}
        for net in root.findall("./nets/net")
    }
    nodes = {net: set(pins.split()) for net, pins in expected.items()}
    if actual != nodes:
        different = sorted(k for k in actual.keys() | nodes.keys() if actual.get(k) != nodes.get(k))
        raise ValueError(f"schematic pin assignment mismatch at {', '.join(different)}")
    print(f"KiCad netlist matches all {len(nodes)} expected nets")


def run(case, directory, circuit=CIRCUIT):
    path = directory / f"{case.name}.cir"
    fixture = deck(case).replace(str(CIRCUIT), str(circuit), 1)
    if circuit != CIRCUIT:
        # Let the macromodel's internal capacitor/diode nodes reach a
        # consistent DC state. USB establishes the prebias before t=0.
        fixture = re.sub(r"^\.ic .+\n\+ V\(xprotect.gate\).+\n", "", fixture, flags=re.M)
        fixture = fixture.replace(" 0 20u uic", " 0 20u")
    path.write_text(fixture)
    result = subprocess.run(["ngspice", "-b", str(path)], text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
    output = result.stdout
    if result.returncode or re.search(r"error:|failed!|aborted|timestep too small", output, re.I):
        raise RuntimeError(f"{case.name}:\n{output}")
    values = {name: float(value) for name, value in MEASURE.findall(output)}
    edge_count = len(case.contact_edges) or 1
    if len(values) != 13 + 3 * edge_count:
        raise RuntimeError(f"{case.name}: missing measurements\n{output}")
    values["maxdraw_after"] = max(values[f"draw_{i}"] for i in range(edge_count))
    values["maxcharge_after"] = min(values[f"chg_{i}"] for i in range(edge_count))
    values["first_charge"] = max(values[f"edge_{i}"] for i in range(edge_count))
    return case, values


def violations(case, v):
    problems = []
    isolated = case.expected in ("isolated", "control_fail")
    limits = [
        (v["vmin"] >= -.30 and v["vmax"] <= 4.65, "VBAT envelope"),
        (max(v["ds1"], v["ds2"], v["ds3"]) < 16 and v["gs"] < 8, "FET voltage"),
        (v["maxdraw_after"] <= .001 and v["maxcharge_after"] >= -.001
         if isolated else v["peakdraw"] <= .260 and v["peakcharge"] >= -.130,
         "pack current between contact edges" if isolated else "pack current"),
    ]
    if isolated:
        limits.extend([(abs(v["iq"]) < 15e-6, "reverse DC leakage"),
                       (v["valid_final"] < .05 or "forced_on" in case.knobs, "false polarity approval"),
                       (v["first_charge"] < .5e-6, "contact displacement charge")])
    elif case.expected in ("charge", "trickle", "cv", "usb_dropout"):
        if case.expected == "trickle":
            current = .1 * case.charge
        elif case.expected == "cv":
            # CV fixture slope is 10 * ICHG A/V. Include 0.35 ohm
            # nominal pack, contacts and conducting MOSFETs.
            gain = 10 * case.charge
            current = min(case.charge, gain * (case.cv - case.cell) / (1 + gain * .35))
        elif case.expected == "usb_dropout":
            current = 0
        else:
            current = case.charge
        limits.extend([(abs(v["iq"] + current) < .001, "charge convergence"),
                       (abs(v["drop"]) <= .055, "charge series drop")])
    elif case.load:
        limits.extend([(v["vfinal"] >= 2.50, "loaded VBAT"),
                       (abs(v["iq"] - case.load) < .001, "delivered discharge"),
                       (abs(v["drop"]) <= .55 * case.load, "discharge series drop")])
    else:
        limits.extend([(v["vfinal"] >= 2.50, "cold startup"),
                       (0 <= v["iq"] < 10e-6, "protection IQ")])
    for passed, label in limits:
        if not passed:
            problems.append(label)
    return problems


def cases():
    cold = Case("cold_min_100mA", cell=2.75, load=.1)
    charge = Case("prebiased_min", cell=2.75, usb=True, prebias=4.25,
                  charge=.084, expected="charge")
    rev = Case("reverse_usb", cell=4.25, usb=True, prebias=4.25, reverse=True,
               expected="isolated", late=.00099)
    yield cold
    yield charge
    yield replace(charge, name="usb_first_cap_empty", prebias=0)
    yield replace(charge, name="charge_75mA_3V7", cell=3.7, charge=.075)
    yield replace(charge, name="usb_prebias_trickle_2V75", precharge=True, expected="trickle")
    yield replace(charge, name="charge_cv_taper", cell=4.18, cv=4.2, prebias=4.20,
                  charge=.08, expected="cv")
    yield replace(charge, name="usb_headroom_insufficient", cell=4.1, vbus=4.0,
                  prebias=4.1, expected="usb_dropout")
    yield replace(cold, name="battery_path_ceiling_210mA", cell=3.7, load=.21)
    yield replace(cold, name="cold_small_effective_cap", cap="1u")
    yield replace(cold, name="battery_minus20C_and_q4_high_threshold", temp=-20,
                  knobs="q4vt=1.6 cg1=12n")
    yield replace(rev, name="reverse_dark_minus20C", temp=-20, usb=False, prebias=0)
    yield replace(charge, name="usb_small_effective_cap", cap="1u")
    yield Case("standby_room", cell=4.25)
    yield Case("standby_hot", cell=4.25, temp=60, knobs="ibias=3.1u")
    yield replace(rev, name="reverse_dark", prebias=0, usb=False)
    yield rev
    yield replace(rev, name="reverse_empty_cap", prebias=0)
    yield replace(rev, name="reverse_discharged_pack", cell=2.75)
    yield replace(rev, name="upstream_swapped_wires", adapter="upstream_reversed")
    yield replace(cold, name="open_witness", witness="0", expected="isolated")
    yield replace(rev, name="reverse_witness_first", positive=CONNECT.replace("1m", "2m").replace("1.001m", "2.00001m"),
                  negative="PWL(0 0 50m 0 50.001m 1)", contact_edges=(.001, .002, .05))
    yield replace(rev, name="reverse_witness_last", witness="PWL(0 0 50m 0 50.00001m 1)", contact_edges=(.001, .05))
    yield replace(rev, name="pcm_open", reverse=False, positive="0", negative="0", witness="0")
    drop = "PWL(0 0 1m 0 1.001m 1 .15 1 .150001 0)"
    reconnect = drop.removesuffix(")") + f" {REINSERT} 0 {REINSERT + 1e-6} 1)"
    yield replace(rev, name="unplug_then_reverse_usb", reverse=False,
                  positive=drop, negative=drop, witness=reconnect, transition=True, late=REINSERT-10e-6)
    yield replace(charge, name="unplug_then_correct_reinsert", positive=reconnect,
                  negative=reconnect, witness=reconnect, stop=1.0)
    yield replace(rev, name="shorted_pmic_facing_fet", knobs="q2short=.01")
    for name, pilot in (("open", drop), ("present", reconnect)):
        yield replace(rev, name=f"stuck_low_reinsert_hot_pilot_{name}", reverse=False,
                      positive=drop, negative=drop, witness=pilot, transition=True, late=REINSERT-10e-6,
                      knobs="forced_on=1 cg=96n cg1=12n cf=2 vt=.28 beta=35 q4vt=.35", temp=60,
                      rpack=.05, lead="400n", cap="2.64u")
    yield replace(rev, name="bypassed_barrier", knobs="bypass=.01", expected="control_fail")
    yield replace(rev, name="shorted_pack_facing_fet", knobs="q1short=.01")
    yield replace(rev, name="shorted_second_pack_fet", knobs="q3short=.01")
    yield replace(rev, name="driver_stuck_low", knobs="forced_on=1")
    yield replace(rev, name="veto_fet_shorted", knobs="q4short=.01")
    yield replace(rev, name="witness_pullup_shorted", knobs="r2=.01")
    yield replace(rev, name="reverse_with_input_leakage",
                  knobs="inp_leak=20n inm_leak=-20n vref=1.22 leak=8u", temp=60)
    yield replace(charge, name="prebias_with_input_leakage",
                  knobs="inp_leak=-20n inm_leak=20n vref=1.264 vtrip=.023", temp=0)
    yield replace(rev, name="driver_stuck_low_reinsert", knobs="forced_on=1",
                  reverse=False, positive=drop, negative=drop, witness=reconnect,
                  transition=True, late=REINSERT-10e-6)
    for kind, corner, temp in itertools.product((cold, charge, rev), ("fast", "slow"), (0, 60)):
        knobs = ("cg=60n cg1=7.5n rg=217.8k ron=.028 vt=.28 beta=35 cf=2"
                 if corner == "fast" else
                 "cg=96n cg1=12n rg=222.2k ron=.064 vt=1.03 beta=8 cf=.6")
        if kind == rev:
            knobs += " leak=8u porch=2m cdec=80n"
        yield replace(kind, name=f"{kind.name}_{corner}_{temp}", temp=temp, cap="2.64u",
                      rpack=.05 if corner == "fast" else .2, lead="400n", knobs=knobs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Keep generated SPICE decks in this directory")
    parser.add_argument("--netlist", type=Path, help="Check a KiCad kicadxml netlist")
    parser.add_argument("--dmp2035-model", type=Path, help="Optional Diodes DMP2035U SPICE text")
    args = parser.parse_args()
    if args.netlist:
        check_kicad_netlist(args.netlist)
    if not shutil.which("ngspice"):
        parser.error("ngspice is required")
    with tempfile.TemporaryDirectory(prefix="hojicha-vbat-") as temp:
        directory = (args.out or Path(temp)).resolve()
        directory.mkdir(parents=True, exist_ok=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            fixtures = list(cases())
            results = list(pool.map(lambda case: run(case, directory), fixtures))
            if args.dmp2035_model:
                model = vendor_circuit(args.dmp2035_model, directory)
                names = {"cold_min_100mA", "prebiased_min", "unplug_then_correct_reinsert",
                         "reverse_dark", "reverse_usb", "driver_stuck_low_reinsert"}
                typical = [replace(case, name=f"vendor_{case.name}") for case in fixtures
                           if case.name in names]
                results.extend(pool.map(lambda case: run(case, directory, model), typical))
    failed = 0
    for case, v in results:
        problems = violations(case, v)
        passed = ({"VBAT envelope", "reverse DC leakage", "contact displacement charge"}
                  <= set(problems) if case.expected == "control_fail" else not problems)
        failed += not passed
        print(f"{'PASS' if passed else 'FAIL'} {case.name:36s} "
              f"VBAT {v['vmin']:+.3f}..{v['vmax']:.3f} V "
              f"end {v['vfinal']:.3f} V  Iend {v['iq']*1e3:+.4f} mA "
              f"peak {v['peakdraw']*1e3:+.2f}/{v['peakcharge']*1e3:+.2f} mA "
              f"drop {v['drop']*1e3:+.2f} mV  edge {v['first_charge']*1e6:.3f} µC"
              + (f"  ({', '.join(problems)})" if problems else ""))
    print(f"{len(results)-failed}/{len(results)} cases matched acceptance or negative-control expectations")
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
