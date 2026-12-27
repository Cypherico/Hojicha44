"""PCM procurement screen. No cell, FET SOA or thermal qualification inferred."""

import csv
import itertools
import json
import re
import subprocess
import sys
from pathlib import Path

from fault_check import deck
from guard_limits import GUARD_DIVIDER_OHM, divider_bounds

out = Path(sys.argv[1]) / "Battery"
out.mkdir(parents=True, exist_ok=True)
s_min, s_max = 0.147, 0.153
b_min, b_max = 2.94, 3.06
slow_min, slow_max = 0.009 / s_max, 0.011 / s_min
fast_min, fast_max = 0.027 / s_max, 0.033 / s_min
assert 0.046 < slow_min and slow_max < fast_min


# Peak at 4.30 V includes a deliberately conservative overvoltage screen.
def pin(ballast):
    return 4.30 * s_max / (s_max + ballast)


assert pin(0) > 0.30 and pin(b_min) < 0.25
data = {
    "status": "COMPUTATIONAL SCREEN ONLY - BLOCKED",
    "OCD_A": [slow_min, slow_max],
    "SCD_and_OCC_A_magnitude": [fast_min, fast_max],
    "bolted_4.30V_ideal_source_CS_V_without_ballast": pin(0),
    "with_ballast_CS_V": pin(b_min),
    "max_4.30V_bolted_A": 4.30 / (s_min + b_min),
    "unbounded_below_OCD_W_at_4.20": 4.20 * slow_max,
    "extra_drop_46mA_V_excluding_FETs": 0.046 * (s_max + b_max),
    "guard_V": divider_bounds(GUARD_DIVIDER_OHM, 0.01),
}


# Integer worst detection times from TI SLUSCS3M tables. Additional 0.250 ms to
# interrupt is a design requirement, NOT a guaranteed delay.
def band(i):
    if i > fast_max:
        return "SCD", 0.000375
    if i > slow_max:
        return "OCD or faster", 0.024
    return "NO ASSURED TRIP", None


rows = []
for v, series, site, r in itertools.product(
    [3.0, 3.6, 4.2, 4.3],
    [0.98, 1.02],
    ["lead", "before_R11", "after_R11"],
    [0.001, 0.05, 1, 5, 10, 18.98, 20, 30, 40, 50, 55, 60, 75, 100, 150, 250],
):
    z = {"lead": 0.05, "before_R11": 2.02, "after_R11": 5.287}[site]
    i = v / (r + z + 3.15 * series)
    state, delay = band(i)
    t = delay + 0.00025 if delay else None
    rows.append(
        dict(
            v=v,
            scale=series,
            site=site,
            fault_ohm=r,
            pack_A=i,
            local_W=i * i * r,
            class_if_in_spec=state,
            max_detector_s=delay,
            conditional_energy_J=i * i * r * t if t else None,
            ballast_W=i * i * 3 * series,
        )
    )
with (out / "fault-corners.csv").open("w") as f:
    cw = csv.DictWriter(f, fieldnames=rows[0])
    cw.writeheader()
    cw.writerows(rows)
data["10ohm_4.2V_examples"] = [
    r for r in rows if r["fault_ohm"] == 10 and r["v"] == 4.2 and r["scale"] == 0.98
]
data["no_trip_control"] = [
    r for r in rows if r["fault_ohm"] == 100 and r["v"] == 4.2 and r["scale"] == 0.98
][0]
assert not data["no_trip_control"]["max_detector_s"]
data["DC_corner_count"] = len(rows)
# Pack shunt and ballast added to the source resistance in the carrier's bounded
# transient deck. Deliberately do not shut off during pulse susceptibility test.
data["startup"] = []


def run(path, s):
    path.write_text(s)
    run = subprocess.run(
        ["ngspice", "-b", str(path)], capture_output=True, text=True, check=True
    )
    return {
        k: float(z)
        for k, z in re.findall(r"(?m)^(\w+)\s*=\s*([-+0-9.eE]+)", run.stdout)
    }


for temp, cap, lead, source in itertools.product(
    [-20, 25, 60], [2.2, 5.17], [100, 500], [0.05, 0.50]
):
    s = (
        deck(
            "inrush",
            temp,
            2,
            source + s_min + b_min,
            cap,
            lead,
            0.4,
            bypass_nf=10.6,
            snubber_nf=10.6,
            damper_ohm=1.47,
        ).split(".tran")[0]
        + f"""
Bfast fast 0 V=u(-i(Vcell)-{fast_min})
Bslow slow 0 V=u(-i(Vcell)-{slow_min})
.tran .1u 29m 0 .5u
.meas tran peak MIN i(Vcell)
.meas tran tfast INTEG v(fast)
.meas tran tslow INTEG v(slow)
.meas tran finalv FIND v(vbat) AT=28.9m
.end
"""
    )
    z = run(out / "startup.cir", s)
    assert set(z) >= {"peak", "tfast", "tslow", "finalv"}
    data["startup"].append(
        dict(temp_C=temp, cap_uF=cap, lead_nH=lead, source_ohm=source, **z)
    )
data["startup_summary"] = {
    "max_peak_A": max(-r["peak"] for r in data["startup"]),
    "max_total_above_fast_s": max(r["tfast"] for r in data["startup"]),
    "max_total_above_slow_s": max(r["tslow"] for r in data["startup"]),
}
# Behavioral logic fixture. Reset timers whenever current falls below threshold.
# The ideal service latch and current interruption are targets external to the TI part.
data["logic"] = {}
for name, R, extra in [
    ("lead_short", 0.05, 0.05),
    ("ten_ohm", 10, 2.02),
    ("twenty", 20, 2.02),
    ("subtrip", 100, 2.02),
]:
    s = f"""H44 OEM PCM timing target / {name} / no electrothermal or inductive model
Vbat cell 0 4.2
Rballast cell supply 2.94
Sdis supply wire en 0 cut
.model cut SW(Ron=.001 Roff=1e10 Vt=.5 Vh=.01)
Rboard wire pin {extra}
Rload pin neg 1000
Rshunt neg 0 .147
Sfault pin local cmd 0 cut
Vfault cmd 0 PWL(0 0 1m 0 1.0001m 1)
Rfault local neg {R}
Bpower watt 0 V=v(local,neg)^2/{R}
Bfast 0 fast I=(v(neg)>.033 ? 1 : -v(fast)/1e-6)
Cfast fast 0 1
Bslow 0 slow I=(v(neg)>.011 ? 1 : -v(slow)/1e-6)
Cslow slow 0 1
Btrip 0 memory I=(max(v(fast)/375u,v(slow)/24m)>1 ? 1 : 0)
Clatch memory 0 1
Rinit memory 0 1e9
Ben en 0 V=(v(memory)<250u ? 1 : 0)
.tran 1u 32m 0 1u
.meas tran energy INTEG v(watt)
.meas tran endcurrent FIND i(Vbat) AT=31m
.meas tran peakcs MAX v(neg)
.meas tran ontime INTEG v(en) FROM=1m TO=32m
.end
"""
    z = run(out / (name + ".cir"), s)
    assert len(z) >= 4 and (abs(z["endcurrent"]) < 1e-6) == (name != "subtrip"), (
        name,
        z,
    )
    assert (
        abs(
            z["ontime"]
            - dict(
                lead_short=0.000625, ten_ohm=0.000625, twenty=0.02425, subtrip=0.031
            )[name]
        )
        < 5e-6
    ), z
    data["logic"][name] = z
(out / "screen.json").write_text(json.dumps(data, indent=2) + "\n")
print(data["startup_summary"], data["logic"])
