"""Replay archived hot failures without modifying either manufacturer subcircuit."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from fault_check import BAT_MAX, BAT_MIN, FET_LIMITS, FET_VDS_DESIGN_MAX, METRICS, deck
from protection_review import reconcile

MODELS = {
    "DMN2056U": "35184db61364bea945a449b6cb81ea470888904f9a6809f5e32e9fed6101001d",
    "DMN3023L": "c3b721d56bfa433d4acc97de76a4e03c07b713dcdd218a3d058e4ce413e47691",
}


def manufacturer_subcircuit(path, part):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MODELS[part]:
        raise ValueError(f"{part}: file does not match the reviewed manufacturer model")
    match = re.search(rf"(?mis)^\.subckt {part} 10 20 30[^\n]*\n.*?^\.ends[^\n]*",
                      raw.decode().replace("\r\n", "\n"))
    if not match:
        raise ValueError(f"{part}: expected drain, gate and source pins")
    return match[0]


def run_deck(netlist, metrics):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "screen.cir"
        path.write_text(netlist)
        try:
            run = subprocess.run(["ngspice", "-n", "-b", path.name], cwd=directory,
                                 capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            return {"status": "model_failure", "error": "90 s timeout"}
    values = {name: float(value) for name, value in re.findall(
        rf"(?m)^({'|'.join(metrics)})\s*=\s*([-+.\de]+)", run.stdout)}
    if (run.returncode or values.keys() != set(metrics) or
            not all(map(math.isfinite, values.values())) or
            re.search(r"(?i)abort|timestep too small", run.stdout + run.stderr)):
        return {"status": "model_failure", "error": (run.stderr.strip() or run.stdout[-800:])}
    return {"status": "converged", "metrics": values}


def device_spot_check(part, model, temp, gate_v, current_a, max_ohm):
    return {
        "part": part, "temperature_C": temp, "gate_V": gate_v, "drain_A": current_a,
        "datasheet_max_ohm_at_25C": max_ohm,
        **run_deck(f"""Manufacturer model single-device bias screen
{model}
Iload 0 d {current_a}
Vgate g 0 {gate_v}
X1 d g 0 {part}
.temp {temp}
.control
op
let rds_ohm = v(d) / {current_a}
print rds_ohm
quit
.endc
.end
""", ("rds_ohm",)),
    }


def classify(result):
    if result["status"] == "model_failure":
        return result
    m = result["metrics"]
    violations = []
    if not BAT_MIN <= m["low"] <= m["high"] <= BAT_MAX:
        violations.append("VBAT range")
    if max(m["q1_vds"], m["q2_vds"]) > FET_VDS_DESIGN_MAX:
        violations.append("v0.7.6 per-device VDS limit")
    if m["fet_vgs"] >= FET_LIMITS["vgs"]:
        violations.append("v0.7.6 external VGS screen")
    return {**result, "status": "limit_violation" if violations else "diagnostic_only",
            "limit_violations": violations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "alternative", "bounded", "baseline", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    version = subprocess.check_output(["ngspice", "--version"], text=True)
    if "Compiled with KLU" not in version:
        raise ValueError("The diagnostic replay requires ngspice built with KLU support")
    original = manufacturer_subcircuit(args.original, "DMN2056U")
    alternative = manufacturer_subcircuit(args.alternative, "DMN3023L")
    bounded = json.loads(args.bounded.read_text())
    vendor = json.loads(args.baseline.read_text())
    if vendor["vendor_model_sha256"] != MODELS["DMN2056U"]:
        raise ValueError("Archived baseline uses a different model")
    disposition = reconcile(bounded, vendor)
    alternate_wiring = f"{alternative}\n.SUBCKT DMN2056U d g s\nXdevice d g s DMN3023L\n.ENDS"

    def replay(row):
        c = row["conditions"]

        def fixture(model):
            return deck(c["scenario"], c["temperature_c"], c["delay_us"], c["source_ohms"],
                        c["effective_vbat_uf"], c["harness_nh"], vendor["fuse_ohms"], model,
                        bypass_nf=c["bypass_nf"], bypass_nh=c["bypass_loop_nh"],
                        damper_ohm=c["damper_ohm"], damper_nh=c["damper_loop_nh"],
                        snubber_nf=c["snubber_nf"], snubber_nh=c["snubber_loop_nh"])

        original_deck = fixture(original).replace(".options method=gear", ".options klu method=gear", 1)
        return {"case": row["case"], "original_error": row["error"],
                "unchanged_KLU": classify(run_deck(original_deck, METRICS)),
                "alternate_SPARSE": classify(run_deck(fixture(alternate_wiring), METRICS))}

    hot = [row for row in vendor["cases"] if row["status"] == "model_failure" and
           row["conditions"]["temperature_c"] == 60]
    with ThreadPoolExecutor(max_workers=4) as pool:
        cases = list(pool.map(replay, hot))
    spots = [device_spot_check(part, model, temp, gate, current, limit)
             for part, model, current, limit in (("DMN2056U", original, 3.1, .045),
                                                   ("DMN3023L", alternative, 2.5, .068))
             for temp, gate in ((25, 2.5), (60, 2.5))]
    result = {"scope": "Numerical diagnosis and transistor-only sensitivity using the archived gate command",
              "simulator": next(line.strip("* ") for line in version.splitlines() if "ngspice-" in line),
              "model_sha256": MODELS, "baseline": disposition,
              "on_resistance_spot_checks": spots, "cases": cases,
              "statuses": {name: dict(Counter(case[name]["status"] for case in cases))
                           for name in ("unchanged_KLU", "alternate_SPARSE")}}
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["statuses"]))


if __name__ == "__main__":
    main()
