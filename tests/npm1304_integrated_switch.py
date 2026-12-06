#!/usr/bin/env python3
"""Exercise the two poles of the slide switch with the unmodified protection SPICE model."""
import re
import subprocess
import tempfile
from pathlib import Path

from npm1304_reverse_protection import CIRCUIT, Case, deck

EDGES = (.1, .35, .45, .65)


def contacts(offset, initial):
    times = (edge + offset for edge in EDGES)
    edges = " ".join(
        f"{time:.6f} {1-state} {time + 1e-6:.6f} {state}"
        for time, state in zip(times, (1-initial, initial, 1-initial, initial))
    )
    return f"PWL(0 {initial} {edges})"


def verify(path, reverse, usb, skew):
    load = 0 if usb else .020
    contact_edges = tuple(sorted(time for edge in EDGES for time in (edge, edge + skew)))
    case = Case("integration power switch", reverse=reverse, usb=usb, witness=contacts(0, 0),
                charge=.046, prebias=4.25 if usb else 0, load=load,
                contact_edges=contact_edges)
    measurements = """
.meas tran pack_before AVG V(icell) FROM=.08 TO=.09
.meas tran pack_on AVG V(icell) FROM=.30 TO=.34
.meas tran pack_reon AVG V(icell) FROM=.58 TO=.63
.meas tran pack_after AVG V(icell) FROM=.75 TO=.79
"""
    off_contact = f"Vctl_off co 0 {contacts(skew, 1)}\nSoff gate common co 0 contact\n"
    fixture = deck(case)
    # Bring both SPICE subcircuit nodes out to the modeled dry contact.
    tapped = path.with_name("switch-protector.cir")
    tapped.write_text(CIRCUIT.read_text().replace(
        ".subckt protect pack gnd pilot vbat params:",
        ".subckt protect pack gnd pilot vbat gate common params:"
    ))
    fixture = fixture.replace(str(CIRCUIT), str(tapped))
    fixture = fixture.replace("vbat protect params:", "vbat gate common protect params:")
    fixture = fixture.replace("Xprotect", off_contact + "Xprotect", 1)
    fixture = re.sub(r"xprotect\.(gate|common)\b", r"\1", fixture)
    path.write_text(fixture.replace(".end\n", measurements + ".end\n"))
    result = subprocess.run(["ngspice", "-b", str(path)], check=True, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    values = {
        name: float(value)
        for name, value in re.findall(
            r"^(pack_\w+|vmin|vmax|(?:draw|chg|edge)_\d+)\s*=\s*([+\-\.\deE]+)",
            result.stdout, re.M
        )
    }
    if re.search(r"error:|failed!|aborted|timestep too small", result.stdout, re.I):
        raise RuntimeError(result.stdout)
    expected = 0 if reverse else -.046 if usb else load
    off_draw = max(abs(values["pack_before"]), abs(values["pack_after"]))
    peak_draw = max(values[f"draw_{i}"] for i in range(len(contact_edges)))
    peak_charge = min(values[f"chg_{i}"] for i in range(len(contact_edges)))
    transient_charge = max(values[f"edge_{i}"] for i in range(len(contact_edges)))
    valid = (
        off_draw < 15e-6
        and max(abs(values["pack_on"] - expected), abs(values["pack_reon"] - expected))
        < (15e-6 if reverse else .001)
        and -.30 <= values["vmin"] <= values["vmax"] <= 4.65
        and peak_draw <= (.001 if reverse else .260)
        and peak_charge >= (-.001 if reverse else -.130)
        and (not reverse or transient_charge < .5e-6)
    )
    label = f"reverse={reverse} USB={usb} gate-contact lag={skew*1000:+.0f} ms"
    if not valid:
        raise ValueError(f"{label}: power-switch acceptance criteria failed: {values}")
    print(f"PASS {label}, VBAT {values['vmin']:.3f} to {values['vmax']:.3f} V, "
          f"ON {values['pack_on']*1000:+.4f} mA, OFF ≤{off_draw*1e6:.2f} µA")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="hojicha-switch-") as tmp:
        fixture = Path(tmp) / "switch.cir"
        for reverse, usb in ((False, False), (False, True), (True, False), (True, True)):
            for skew in (-.005, .005):
                verify(fixture, reverse, usb, skew)
