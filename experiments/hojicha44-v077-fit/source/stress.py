"""Negative controls for the proposed pack detector. No physical latch is assumed proven."""

import json
import math
import re
import subprocess
import sys
from pathlib import Path

directory = Path(sys.argv[1]) / "Battery"
template = (directory / "ten_ohm.cir").read_text()
out = directory / "stress"
out.mkdir(exist_ok=True)
results = {}


def replay(
    name,
    resistance,
    *,
    drive=None,
    usb=False,
    bypass=False,
    blind=False,
    quick=False,
    step=1,
):
    text = template.replace(" / ten_ohm /", f" / {name} /")

    def change(key, value):
        nonlocal text
        text, n = re.subn("(?m)^" + re.escape(key) + " .*$", value, text)
        if n != 1:
            raise ValueError(key)

    change("Rfault", f"Rfault local neg {resistance}")
    change("Bpower", f"Bpower watt 0 V=v(local,neg)^2/{resistance}")
    if drive:
        change("Vfault", "Vfault cmd 0 " + drive)
    if quick:
        text = (
            text.replace(">.033", ">.027")
            .replace(">.011", ">.009")
            .replace("/375u", "/125u")
            .replace("/24m", "/16m")
        )
        change("Rshunt", "Rshunt neg 0 .153")
    if blind:
        change("Rshunt", "Rshunt neg 0 .0001")
    if bypass:
        text = text.replace(".tran", "Rstuck supply wire .001\n.tran")
    if usb or name.endswith("no_usb"):
        # Same bounded CV current source as fault_check, at the post-R11 node.
        change("Rboard", "Rboard wire pin 5.287")
    if usb:
        text = text.replace(
            ".tran", "Bcharger neg pin I=max(0,min(46m,(4.1-v(pin,neg))*10))\n.tran"
        )
    change(".tran", f".tran {step}u 32m 0 {step}u")
    text = text.replace(
        ".end",
        """.meas tran heat AVG v(watt) FROM=2m TO=32m
.meas tran finalheat AVG v(watt) FROM=30m TO=32m
.meas tran enabled FIND v(en) AT=31.9m
.end""",
    )
    path = out / (name + ".cir")
    path.write_text(text)
    run = subprocess.run(
        ["ngspice", "-b", str(path)],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    vals = {
        k: float(z)
        for k, z in re.findall(r"(?m)^(\w+)\s*=\s*([-+0-9.eE]+)", run.stdout)
    }
    if (
        not {"heat", "finalheat", "enabled", "peakcs", "ontime", "endcurrent", "energy"}
        <= vals.keys()
        or not all(map(math.isfinite, vals.values()))
        or re.search("abort|timestep too small", run.stdout + run.stderr, re.I)
    ):
        raise ValueError(name, run.stderr)
    results[name] = vals
    print(name, vals["enabled"], vals["heat"], vals["finalheat"], vals["endcurrent"])
    return vals


for step in [1, 0.25]:
    for quick in [False, True]:
        key = f"{step}us_" + ("early" if quick else "late")

        def case(name, r, **kwargs):
            return replay(key + "_" + name, r, step=step, quick=quick, **kwargs)

        normal = case("continuous", 10)
        pulse = case("pulsed", 10, drive="PULSE(0 1 1m .1u .1u 100u 150u)")
        stuck = case("stuck", 10, bypass=True)
        shunt = case("shunt_short", 10, blind=True)
        usb = case("usb_after_trip", 20, usb=True)
        masked = case("usb_masked", 45, usb=True)
        # A sustained 45 ohm fault at VBAT with the charger absent.
        off = case("no_usb", 45)
        if not (
            off["enabled"] == 0
            and normal["enabled"] == 0
            and normal["finalheat"] < 1e-6
            and pulse["enabled"] == 1
            and pulse["heat"] > 0.45
            and stuck["enabled"] == 0
            and stuck["heat"] > 0.7
            and shunt["enabled"] == 1
            and shunt["heat"] > 0.7
            and usb["enabled"] == 0
            and usb["finalheat"] > 0.035
            and masked["enabled"] == 1
            and masked["heat"] > 0.25
        ):
            raise ValueError(key)
for key, result in results.items():
    if key.startswith("1us_"):
        finer = results[key.replace("1us_", "0.25us_")]
        if abs(result["energy"] - finer["energy"]) > 0.01 * finer["energy"]:
            raise ValueError("refine timestep", key)
(out / "results.json").write_text(json.dumps(results, indent=2) + "\n")
