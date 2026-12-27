"""Check the masking example against the carrier deck with the guard conducting."""

import itertools
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from fault_check import deck

out = Path(sys.argv[1]) / "Battery" / "stress"
out.mkdir(parents=True, exist_ok=True)
rows = []
for temp, cell, limit in itertools.product([-20, 25, 60], [3.6, 4.2], [0, 46]):
    # Use existing post-R11 step fault, 220-ohm running load and guard network.
    s = deck(
        "energized_partial_short",
        temp,
        2,
        0.05 + 2.94 + 0.147,
        5.17,
        500,
        0.4,
        bypass_nf=10.6,
        snubber_nf=10.6,
        damper_ohm=1.47,
    ).split(".tran")[0]
    for old, new in [
        ("Vcell cell 0 4.20", f"Vcell cell 0 {cell}"),
        ("fault SW(Ron=10 ", "fault SW(Ron=45 "),
        ("Bchg 0 vbat I={ 0 *", f"Bchg 0 vbat I={{ {int(bool(limit))} *"),
    ]:
        if s.count(old) != 1:
            raise ValueError(old)
        s = s.replace(old, new)
    s += """
Blocal loss 0 V=v(vbat)^2/45
.tran 1u 27m 0 2u
.meas tran imin MIN i(Vcell) FROM=2m TO=27m
.meas tran imax MAX i(Vcell) FROM=2m TO=27m
.meas tran localw AVG v(loss) FROM=2m TO=27m
.meas tran vinmin MIN v(vin) FROM=2m TO=27m
.meas tran vbatmin MIN v(vbat) FROM=2m TO=27m
.end
"""
    f = out / f"guard_{temp}_{cell}_{limit}.cir"
    f.write_text(s)
    r = subprocess.run(
        ["ngspice", "-b", str(f)],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    m = {
        k: float(z)
        for k, z in re.findall(
            r"(?m)^(imin|imax|localw|vinmin|vbatmin)\s*=\s*([-+0-9.eE]+)", r.stdout
        )
    }
    if (
        len(m) != 5
        or not all(map(math.isfinite, m.values()))
        or re.search("abort|timestep too small", r.stdout + r.stderr, re.I)
    ):
        raise ValueError(f)
    if not (
        m["vinmin"] > 2.77
        and (-m["imin"] < 0.009 / 0.153 if limit else -m["imax"] > 0.011 / 0.147)
    ):
        raise ValueError(f, m)
    rows.append(dict(temperature_C=temp, cell_V=cell, charger_limit_mA=limit, **m))
    print(rows[-1])
(out / "guard.json").write_text(json.dumps(rows, indent=2) + "\n")
