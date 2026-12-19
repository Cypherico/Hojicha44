#!/usr/bin/env python3
"""Exercise the integrated carrier's battery path with bounded SPICE models.

The gate waveform is a sweep input derived from the LTC4365 delay and drive
assumptions, not a prediction of internal IC behavior. A limit failure stays
a blocker under --accept. Use a simulator for the physical replay.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from design import GUARD_BYPASS_NF, GUARD_DAMPING_OHM, GUARD_DIVIDER_OHM, GUARD_SNUBBER_NF, REVISION

# PMIC design bounds, deliberately inside the upper absolute maximum.
BAT_MIN = -0.3
BAT_MAX = 4.65
R_PACK = 0.20
R_SWITCH = 0.10
R_FUSE = 1.10  # Littelfuse 466 datasheet nominal cold resistance
R_FILTER = 3.30
FUSE_NOMINAL_MELT_I2T = 0.00055
FET_LIMITS = {"vds": 20, "vgs": 8, "pulse_a": 22}
FET_VDS_DESIGN_MAX = 16.0
LIMIT_LABELS = ("VBAT excursion", "FET absolute maximum screen", "FET voltage design margin below 4 V",
                "board OFF >10 μA", "charge current", "battery-powered recovery")
V071_DIVIDER_OHM = (715_000, 68_100, 100_000)
METRICS = ("low", "high", "reverse", "discharge", "final_i", "final_v", "exposure",
           "width", "clamp_energy", "pack_energy", "fet_vds", "fet_vgs", "fet_i", "fet_energy",
           "q1_vds", "q2_vds", "q1_energy", "q2_energy", "input_tvs_energy", "fet_power_peak", "bypass_stress_v", "bypass_peak_a")

SCENARIOS = {
    # Reverse connects with the guard already off after a separate
    # invalid-contact interval. Prebias is supplied by the USB charger.
    "reverse_insert": ("PWL(0 0 999u 0 1m -4.2)", "0", 1, "1e12"),
    # Forced polarity change while conducting, with threshold/turn-off delay.
    "reverse_while_on": ("PWL(0 3.8 1m 3.8 1.001m -4.2)", "late", 1, "220"),
    "reverse_while_on_no_usb": ("PWL(0 3.8 1m 3.8 1.001m -4.2)", "late", 0, "220"),
    "intermittent": ("PWL(0 3.8 1m 3.8 1.010m 0 1.5m 0 1.510m 3.8)", "gap", 1, "220"),
    "contact_open": ("3.8", "gap", 1, "220"),
    "energized_vbat_short": ("4.20", "6", 0, "220"),
    "energized_partial_short": ("4.20", "6", 0, "220"),
    "charge": ("3.60", "6", 1, "1e12"),
    "discharge_low": ("2.75", "6", 0, "68"),
    "absent_usb": ("0", "0", 1, "1e12"),
    "off_usb": ("3.8", "0", 1, "1e12"),
    "off_battery": ("3.8", "0", 0, "1e12"),
    "downstream_short": ("4.20", "6", 0, "0.05"),
    "guard_output_short": ("4.20", "6", 0, "1e12"),
    "inrush": ("PWL(0 0 999u 0 1m 4.2)", "start", 0, "220"),
}


def deck(scenario, temp, delay_us, source_ohms, bat_cap_uf, lead_nh, fuse_ohms, fet_model=None,
         normalize_body=False, bypass_nf=GUARD_BYPASS_NF, bypass_nh=3, preroll_us=1000, *,
         snubber_nf=0, snubber_nh=2, damper_ohm=0, damper_nh=10):
    source, gate, usb, load = SCENARIOS[scenario]
    if gate == "late":
        source = f"PWL(0 3.8 {preroll_us}u 3.8 {preroll_us+1}u -4.2)"
        drop = preroll_us + 0.2 + delay_us
        gate = f"PWL(0 6 {drop}u 6 {drop + 0.25}u 0)"
    elif gate == "gap":
        gate = "PWL(0 6 1003u 6 1005u 0 38m 0 38.010m 6)"
    elif gate == "start":
        gate = "PWL(0 0 27m 0 27.400m 6)"
    elif scenario == "discharge_low":
        gate = "1.5"
    off_switch = 1e9 if scenario.startswith("off_") or scenario == "absent_usb" else R_SWITCH
    initial = ".nodeset v(vbat)=4.1 v(guarded)=4.1" if scenario in {"reverse_insert", "absent_usb", "off_usb"} else ""
    extra = ""
    if scenario == "contact_open":
        # Both the USB and load models remain intact. The source lead truly
        # opens rather than being driven to 0 V as in the historical case.
        extra = """Scontact pack_sw switch_terminal contact 0 relay
Vcontact contact 0 PWL(0 1 1m 1 1.001m 0 1.5m 0 1.501m 1)
.model relay SW(Ron=0.01 Roff=1e9 Vt=.5 Vh=.05)
Ccontact pack_sw switch_terminal 2p"""
    elif scenario.startswith("energized_"):
        # Start powered and allow initial charge on C2 before imposing fault.
        resistance = .05 if scenario == "energized_vbat_short" else 10
        extra = f"""Sfault vbat 0 fault_command 0 fault
Vfault fault_command 0 PWL(0 0 1m 0 1.001m 1)
.model fault SW(Ron={resistance} Roff=1e12 Vt=.5 Vh=.05)"""
    switch_input = "switch_terminal" if scenario == "contact_open" else "pack_sw"
    if scenario.endswith("_short"):
        window = ("0", "42m")
    elif scenario == "contact_open":
        window = ("999u", "42m")
    elif scenario == "inrush":
        window = ("27m", "28m")
    else:
        window = ("999u", "1.100m")
    window_from, window_to = window
    ron = 0.085 if scenario == "discharge_low" else 0.022
    guard = f"""* Low RDS corner screens maximum fault current. The low-battery
* supply case uses the higher datasheet RDS bound at 1.5 V gate drive.
S1 d1 common gate common channel
S2 d2 common gate common channel
.model channel SW(Ron={ron*(1+0.006*(temp-25))} Roff=100meg Vt=1.0 Vh=0.03)
D1 common d1 body
D2 common d2 body
.model body D(Is=1n Rs=0.073 N=1.13 Cjo=223p Bv=20)"""
    if fet_model:
        if normalize_body:
            # Diagnostic only. Isolate the vendor DSUB diode's temperature
            # extrapolation from the rest of the model. Preserve its room
            # temperature parameters at each test temperature.
            fet_model, count = re.subn(r"(?mi)^(\.model DSUB D) ", rf"\1 TNOM={temp} ", fet_model)
            if count != 1:
                raise ValueError("Expected one vendor DSUB body-diode model")
        guard = f"""{fet_model}
X1 d1 gate common DMN2056U
X2 d2 gate common DMN2056U"""
    bypass = f"""Llocal vin c11_esr {bypass_nh}n
Rlocal c11_esr c11 0.030
C11 c11 0 {bypass_nf}n""" if bypass_nf else """Vlocal c11 0 0"""
    bypass_current = "abs(i(Llocal))" if bypass_nf else "0"
    # Effective total series impedance of the Q2-to-C13 commutation loop.
    # The extracted or measured ESL can replace this explicit sensitivity.
    snubber = (f"Lsnubber d2 cs_esr {snubber_nh}n\n"
               f"Rsnubber cs_esr cs_body 0.10\n"
               f"C13 cs_body common {snubber_nf}n") if snubber_nf else ""
    divider = GUARD_DIVIDER_OHM if bypass_nf else V071_DIVIDER_OHM
    if damper_ohm:
        damper = f"Ldamped fuse_out damp_pin {damper_nh}n\nRdamped damp_pin pack_sw {damper_ohm}"
        fuse_out = "fuse_out"
    else:
        damper, fuse_out = "", "pack_sw"
    return f"""Hojicha44 integrated guard {scenario}, {temp} C, {delay_us} us
Vcell cell 0 {source}
Rpack cell rlead {source_ohms}
Llead rlead connector {lead_nh}n
Rfuse connector {fuse_out} {fuse_ohms}
{damper}
Rswitch {switch_input} vin {off_switch}
{extra}
Rbias vin 0 {sum(divider)}
{bypass}
* PESD5V0S1BA high-side screen: 10 V at 1 A, 14 V at 12 A.
* Include the specified 45 pF maximum at zero bias.
Rtv_leak vin 0 1000meg
Ctv vin 0 45p
Ltv vin tv_series 5n
Rtv tv_series tv_sense 50m
Vtv tv_sense tv 0
Btv tv 0 I={{sgn(v(tv))*max(0,(abs(v(tv))-9.64)/0.364)}}
* ADI VIN reverse protection draws current; stylized 250uA positive bias.
Biq vin 0 I=250u*tanh(v(vin))
Vgate gate common {gate}
Vsense1 vin d1 0
Vsense2 guarded d2 0
{guard}
{snubber}
Dclamp 0 clamp clamp_model
Vclamp clamp guarded 0
.model clamp_model D(Is=10u Rs=0.16 N=1.03 Cjo=150p Bv=20)
Rfilter guarded vbat {R_FILTER * (0.99 if "reverse" in scenario else 1.01)}
Rshort guarded 0 {0.05 if scenario == "guard_output_short" else 1e12}
Cbat vbat 0 {bat_cap_uf}u
* The CV source cannot push past 4.10 V. A finite PMIC battery input load
* keeps the absent-battery node well conditioned above the CV setpoint.
Bchg 0 vbat I={{ {usb} * max(0,min(46m,(4.1-v(vbat))*10)) }}
Rpmic vbat 0 1meg
Rload vbat 0 {load}
Bexp exposure 0 V=i(Vcell)^2
Bwidth width 0 V=u(abs(i(Vcell))-0.260)
Bclamp cl_power 0 V=max(0,-v(guarded))*max(0,i(Vclamp))
Bcell cell_power 0 V=abs(v(cell)*i(Vcell))
Bvds1 q1_vds 0 V=abs(v(d1,common))
Bvds2 q2_vds 0 V=abs(v(d2,common))
Bq1 q1_power 0 V=abs(v(d1,common)*i(Vsense1))
Bq2 q2_power 0 V=abs(v(d2,common)*i(Vsense2))
Bvds fet_vds 0 V=max(v(q1_vds),v(q2_vds))
Bvgs fet_vgs 0 V=abs(v(gate,common))
Bfet fet_i 0 V=max(abs(i(Vsense1)),abs(i(Vsense2)))
Bfetp fet_power 0 V=abs(v(d1,common)*i(Vsense1))+abs(v(d2,common)*i(Vsense2))
Bcapv cap_v 0 V=abs(v(c11))
Bcapi cap_i 0 V={{{bypass_current}}}
Btvp tv_power 0 V=abs(v(tv)*i(Vtv))
.options method=gear reltol=.002
{initial}
.temp {temp}
.tran 0.25u 42m 0 2u
.meas tran low MIN v(vbat)
.meas tran high MAX v(vbat)
.meas tran reverse MAX i(Vcell) from=999u to=2m
.meas tran discharge MIN i(Vcell) from=999u to=42m
.meas tran final_i AVG i(Vcell) from=41m to=42m
.meas tran final_v AVG v(vbat) from=41m to=42m
.meas tran exposure INTEG v(exposure) from={window_from} to={window_to}
.meas tran width INTEG v(width) from={window_from} to={window_to}
.meas tran clamp_energy INTEG v(cl_power) from={window_from} to={window_to}
.meas tran pack_energy INTEG v(cell_power) from={window_from} to={window_to}
.meas tran q1_vds MAX v(q1_vds)
.meas tran q2_vds MAX v(q2_vds)
.meas tran q1_energy INTEG v(q1_power) from={window_from} to={window_to}
.meas tran q2_energy INTEG v(q2_power) from={window_from} to={window_to}
.meas tran fet_vds MAX v(fet_vds)
.meas tran fet_vgs MAX v(fet_vgs)
.meas tran fet_i MAX v(fet_i)
.meas tran fet_energy INTEG v(fet_power) from={window_from} to={window_to}
.meas tran input_tvs_energy INTEG v(tv_power) from={window_from} to={window_to}
.meas tran fet_power_peak MAX v(fet_power) from={window_from} to={window_to}
.meas tran bypass_stress_v MAX v(cap_v)
.meas tran bypass_peak_a MAX v(cap_i)
.end
"""


def test(path, scenario, temp, delay_us, source_ohms, bat_cap_uf, lead_nh, fuse_ohms, fet_model,
         normalize_body=False, bypass_nf=GUARD_BYPASS_NF, bypass_nh=3, *, snubber_nf=0, snubber_nh=2, damper_ohm=0, damper_nh=10):
    path.write_text(deck(scenario, temp, delay_us, source_ohms, bat_cap_uf, lead_nh, fuse_ohms,
                         fet_model, normalize_body, bypass_nf, bypass_nh,
                         snubber_nf=snubber_nf, snubber_nh=snubber_nh,
                         damper_ohm=damper_ohm, damper_nh=damper_nh))
    run = subprocess.run(["ngspice", "-b", str(path)], capture_output=True, text=True)
    measured = {(m[1]): float(m[2]) for m in re.finditer(
        rf"(?m)^({'|'.join(METRICS)})\s+=\s+([e.\d+-]+)",
        run.stdout)}
    if (run.returncode or len(measured) != len(METRICS) or
            not all(map(math.isfinite, measured.values())) or
            re.search(r"(?i)abort|timestep too small", run.stderr + run.stdout)):
        raise RuntimeError(run.stderr or run.stdout[-1000:])
    if damper_ohm:
        measured["damper_energy_j"] = damper_ohm * measured["exposure"]
    failures = []
    if not BAT_MIN <= measured["low"] <= measured["high"] <= BAT_MAX:
        failures.append("VBAT excursion")
    if (measured["fet_vds"] >= FET_LIMITS["vds"] or measured["fet_vgs"] >= FET_LIMITS["vgs"] or
        measured["fet_i"] >= FET_LIMITS["pulse_a"]):
        failures.append("FET absolute maximum screen")
    if bypass_nf and measured["fet_vds"] > FET_VDS_DESIGN_MAX:
        failures.append("FET voltage design margin below 4 V")
    if scenario.startswith("off_") and abs(measured["final_i"]) > 10e-6:
        failures.append("board OFF >10 μA")
    if scenario == "charge" and not 0.040 <= measured["final_i"] <= 0.050:
        failures.append("charge current")
    if scenario in {"intermittent", "contact_open", "discharge_low", "inrush"} and measured["final_v"] < 2.3:
        failures.append("battery-powered recovery")
    if scenario == "inrush" and measured["discharge"] < -0.260:
        failures.append("inrush pulse requires pack characterization")
    if scenario in {"intermittent", "contact_open"} and max(measured["reverse"], -measured["discharge"]) > 0.260:
        failures.append("reconnect pulse requires pack characterization")
    if "reverse" in scenario and measured["reverse"] > 0.260:
        failures.append("pack pulse requires time/energy limit")
    if scenario.endswith("_short"):
        # Compare with the melting reference only. This static resistance
        # model cannot predict clearing time at a few times rated current.
        measured["fuse_adiabatic_reference_s"] = FUSE_NOMINAL_MELT_I2T / measured["final_i"]**2
        failures.append("requires actual fuse clearing and guard SOA test")
    return measured, failures


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--accept", action="store_true")
    ap.add_argument("--json", type=Path, help="write exact case conditions, limits and model failures")
    ap.add_argument("--fuse-ohms", type=float, default=R_FUSE, help="cold fuse resistance for sensitivity analysis")
    ap.add_argument("--vendor-fet-model", type=Path, help="cross-check with Diodes' DMN2056U SPICE model")
    ap.add_argument("--vendor-dsub-diagnostic", action="store_true",
                    help="isolate vendor body-diode temperature extrapolation, never for acceptance")
    legacy = ap.add_mutually_exclusive_group()
    legacy.add_argument("--legacy-v071", action="store_true", help="omit C11 and use the v0.7.1 divider")
    legacy.add_argument("--legacy-v074", action="store_true",
                        help="replay v0.7.4 hardware and its original effective capacitance cases")
    legacy.add_argument("--legacy-v075", action="store_true", help="replay v0.7.5 without the series damper")
    ap.add_argument("--extended", action="store_true",
                    help="include fast-path parasitic and slow-turn-off reverse corners")
    args = ap.parse_args()
    if not math.isfinite(args.fuse_ohms) or args.fuse_ohms <= 0:
        ap.error("fuse resistance must be positive")
    if args.vendor_dsub_diagnostic and (not args.vendor_fet_model or args.accept):
        ap.error("DSUB normalization requires the vendor model and is diagnostic only")
    print(f"Cold fuse resistance {args.fuse_ohms:g} ohm")
    fet_model = None
    vendor_model_sha256 = None
    if args.vendor_fet_model:
        vendor_bytes = args.vendor_fet_model.read_bytes()
        vendor_model_sha256 = hashlib.sha256(vendor_bytes).hexdigest()
        source = vendor_bytes.decode("utf-8-sig").replace("\r\n", "\n")
        match = re.search(r"^\.subckt\s+DMN2056U\s+10\s+20\s+30[^\n]*\n.*?^\.ends[^\n]*",
                          source, flags=re.IGNORECASE | re.MULTILINE | re.DOTALL)
        if not match:
            ap.error("expected the Diodes DMN2056U (drain, gate, source) subcircuit")
        fet_model = match[0]
    if args.vendor_dsub_diagnostic:
        print("Diagnostic: DSUB nominal temperature tracks ambient. Use unchanged model for acceptance.")
    default_bypass = 0 if args.legacy_v071 else GUARD_BYPASS_NF
    fitted_snubber = 0 if args.legacy_v071 or args.legacy_v074 else GUARD_SNUBBER_NF
    fitted_damper = 0 if args.legacy_v071 or args.legacy_v074 or args.legacy_v075 else GUARD_DAMPING_OHM
    results = []
    counts = Counter()
    with TemporaryDirectory() as folder:
        path = Path(folder) / "guard.cir"
        for temp in (-20, 25, 60):
            for scenario in SCENARIOS:
                cases = [(2, R_PACK, 2.2, 100)]
                if "reverse" in scenario:
                    cases += [(4, 0.10, 1.0, 100), (4, 0.10, 2.2, 100), (5, 0.10, 1.0, 300)]
                cases = [(*case, default_bypass, 3) for case in cases]
                if args.extended and "reverse" in scenario and default_bypass:
                    # ±6% covers manufacturing and the C0G temperature term.
                    # The loop inductance and timing bounds are fixture assumptions.
                    cases += [(8, 0.05, 1.0, 500, default_bypass * 0.94, 10),
                              (12, 0.05, 2.2, 500, default_bypass * 0.94, 15),
                              (5, 0.05, 2.64, 300, default_bypass * 1.06, 2)]
                for delay, source, cap, nh, bypass_nf, bypass_nh in cases:
                    snubber_nf, snubber_nh = fitted_snubber, 2
                    if fitted_snubber:
                        # The fitted 4.7 uF part is screened at 2.0 uF effective
                        # minimum, 3.3 uF working, and 5.2 uF upper. These are
                        # qualification bounds pending biased-C and PMIC data.
                        cap = {1.0: 2.0, 2.2: 3.3, 2.64: 5.2}[cap]
                        snubber_nf = fitted_snubber * (1.06 if bypass_nh == 2 else .94)
                        snubber_nh = 8 if bypass_nh >= 10 else 2
                    # Favor minimum resistance for fault peaks, maximum
                    # resistance for end-to-end charge and UV recovery.
                    damper = fitted_damper * (1.02 if scenario in {"charge", "discharge_low"} else .98)
                    name = (f"{scenario} {temp:+} C {delay} us / {source} ohm / {cap} uF / {nh} nH"
                            f" / C11 {bypass_nf:g} nF, loop {bypass_nh:g} nH"
                            f" / C13 {snubber_nf:g} nF, loop {snubber_nh:g} nH")
                    conditions = {
                        "scenario": scenario, "temperature_c": temp, "delay_us": delay,
                        "source_ohms": source, "effective_vbat_uf": cap, "harness_nh": nh,
                        "bypass_nf": bypass_nf, "bypass_loop_nh": bypass_nh,
                        "snubber_nf": snubber_nf, "snubber_loop_nh": snubber_nh,
                        "damper_ohm": damper, "damper_loop_nh": 10 if damper else 0,
                    }
                    try:
                        data, failures = test(path, scenario, temp, delay, source, cap, nh,
                                              args.fuse_ohms, fet_model, args.vendor_dsub_diagnostic,
                                              bypass_nf, bypass_nh, snubber_nf=snubber_nf, snubber_nh=snubber_nh,
                                              damper_ohm=damper, damper_nh=10)
                    except RuntimeError as error:
                        status = "model_failure"
                        counts[status] += 1
                        results.append({"case": name, "conditions": conditions, "status": status, "error": str(error)})
                        print(f"{name}: simulation failed: {error}")
                        continue
                    status = ("limit_violation" if set(failures).intersection(LIMIT_LABELS) else
                              "qualification_hold" if failures else "converged_no_screen_violation")
                    counts[status] += 1
                    results.append({"case": name, "conditions": conditions, "status": status, "metrics": data, "findings": failures})
                    print(f"{name}: {data}" + (f" HOLD: {', '.join(failures)}" if failures else ""))
    print(dict(counts))
    if args.json:
        args.json.write_text(json.dumps({
            "hardware_revision": ("v0.7.1" if args.legacy_v071 else
                                  "v0.7.4" if args.legacy_v074 else
                                  "v0.7.5" if args.legacy_v075 else f"v{REVISION}"),
            "configuration": vars(args) | {"json": None, "vendor_fet_model": None},
            "vendor_model_sha256": vendor_model_sha256,
            "solver": next(line.strip() for line in subprocess.check_output(
                ["ngspice", "--version"], text=True).splitlines() if "ngspice-" in line),
            "max_timestep_us": 2.0,
            "gate_model": "prescribed differential VGS; gate-drive limits require physical verification",
            "limits": {"vbat_low_v": BAT_MIN, "vbat_high_v": BAT_MAX, "vds_review_v": FET_VDS_DESIGN_MAX,
                       "fet_absolute": FET_LIMITS},
            "model": "diagnostic_DSUB" if args.vendor_dsub_diagnostic else
                     "unchanged_vendor" if fet_model else "bounded_switch",
            "fuse_ohms": args.fuse_ohms, "counts": counts, "cases": results,
        }, indent=2) + "\n")
    if args.accept and any(row["status"] != "converged_no_screen_violation" for row in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
