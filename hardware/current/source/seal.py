"""Fail if review inputs or regression evidence are absent. No release authority."""

import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])


def demand(condition, message):
    if not condition:
        raise ValueError(message)


b = json.loads((root / "Verification/board.json").read_text())
for h in ["Left", "Right"]:
    checks = (root / f"Verification/{h}-fit.log").read_text()
    demand(checks.strip().endswith("DONE " + h) and checks.count("pad ") == 16, h)
    demand("control old ledge overlap" in checks, h)
    demand(b[h]["assembly"]["manual_bottom_sockets"] == 21, h)
    for signal in ["USB_DP", "USB_DM"]:
        route = b[h]["usb"][signal]
        demand(
            not route["via count"]
            and not route["centerline outside In1 ground projection mm"],
            signal,
        )
    demand(len(b[h]["tooling_xy_and_edge_mm"]) == 2, h)
    demand(len(list((root / "Mechanical/Enclosure").glob("*" + h + "-*.stl"))) == 2, h)
demand(
    (root / "Verification/harness.log").read_text().count("nominal broken-line") == 2,
    "harness",
)
data = json.loads((root / "Battery/screen.json").read_text())
demand(len(data["startup"]) == 24 and data["DC_corner_count"] == 384, "corners")
demand(abs(data["logic"]["subtrip"]["endcurrent"]) > 0.03, "missing negative control")
demand(abs(data["logic"]["ten_ohm"]["endcurrent"]) < 1e-6, "failed timing target")
demand(
    data["startup_summary"]["max_total_above_fast_s"] < 125e-6, "startup susceptibility"
)
demand(
    data["startup_summary"]["max_total_above_slow_s"] < 16e-3, "startup susceptibility"
)
demand("HOLD" in (root / "README.md").read_text(), "missing hold")
stress = root / "Battery/stress"
logic = json.loads((stress / "results.json").read_text())
guard = json.loads((stress / "guard.json").read_text())
demand(len(logic) == 28 and len(guard) == 12, "incomplete fault study")
for key, values in logic.items():
    demand((stress / (key + ".cir")).is_file(), key)
    if key.endswith("_pulsed"):
        demand(values["heat"] > 0.45 and values["enabled"] == 1, "timer reset control")
for row in guard:
    if row["charger_limit_mA"] == 46:
        demand(
            -row["imin"] < 0.009 / 0.153 and row["localw"] > 0.22,
            "charger masking control",
        )
    else:
        demand(-row["imax"] > 0.011 / 0.147, "uncharged control")
items = []
for f in sorted(root.rglob("*")):
    if (
        f.is_file()
        and f.name != "SHA256SUMS"
        and not f.name.endswith((".kicad_prl", ".lck", ".pyc"))
    ):
        items.append(
            hashlib.sha256(f.read_bytes()).hexdigest()
            + "  "
            + f.relative_to(root).as_posix()
        )
(root / "SHA256SUMS").write_text("\n".join(items) + "\n")
print(len(items), "review files fingerprinted. HOLD all fabrication and power.")
