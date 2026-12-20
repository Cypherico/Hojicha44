"""Replay only the failed vendor cases with two integration methods."""
import argparse
from pathlib import Path
import hashlib
import json
import re
import subprocess
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
from fault_check import deck

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("model", type=Path)
parser.add_argument("baseline", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
vendor = args.model.read_bytes()
model = re.search(r"(?mis)^\.subckt DMN2056U 10 20 30[^\n]*\n.*?^\.ends[^\n]*",
                  vendor.decode().replace("\r\n", "\n"))
if not model:
    raise ValueError("Could not find the unmodified DMN2056U subcircuit")
model = model[0]
record = json.loads(args.baseline.read_text())
if (record["model"] != "unchanged_vendor" or
        hashlib.sha256(vendor).hexdigest() != record["vendor_model_sha256"]):
    raise ValueError("Baseline and manufacturer model differ")
modes={"original":".options method=gear reltol=.002",
       "trapezoidal":".options method=trap reltol=.002"}
failed=[case for case in record["cases"] if case["status"]=="model_failure"]
def replay(row):
    c=row["conditions"]
    base=deck(c["scenario"], c["temperature_c"], c["delay_us"], c["source_ohms"],
              c["effective_vbat_uf"], c["harness_nh"], record["fuse_ohms"], model,
              bypass_nf=c["bypass_nf"], bypass_nh=c["bypass_loop_nh"],
              damper_ohm=c["damper_ohm"], damper_nh=c["damper_loop_nh"],
              snubber_nf=c["snubber_nf"], snubber_nh=c["snubber_loop_nh"])
    with TemporaryDirectory() as folder:
        result={}
        for name,opt in modes.items():
            path=Path(folder)/"fixture.cir"
            text=base.replace(modes["original"],opt,1)
            path.write_text(text)
            try:
                run = subprocess.run(["ngspice", "-n", "-b", str(path)], cwd=folder,
                                     text=True, capture_output=True, timeout=90)
            except subprocess.TimeoutExpired:
                result[name] = {"converged": False, "stderr": "Timeout after 90 seconds"}
                continue
            metrics={key:float(value) for key,value in re.findall(
                r"(?m)^(low|high|q1_vds|q2_vds|fet_vgs)\s*=\s*([-.+\de]+)",run.stdout)}
            result[name]={"converged":run.returncode==0 and len(metrics)==5 and
                          not re.search("abort|timestep too small",run.stdout+run.stderr,re.I),
                          "metrics_if_found":metrics,"stderr":run.stderr[:1800]}
    return {"case":row["case"],"solver":result}
with ThreadPoolExecutor(max_workers=4) as pool:
    cases=list(pool.map(replay,failed))
data={"model_sha256":record["vendor_model_sha256"],"cases":cases,
      "method":"unchanged manufacturer subcircuit and board; only integration method changed; diagnostic replay of originally failed cases",
      "converged":{mode:sum(row["solver"][mode]["converged"] for row in cases) for mode in modes}}
args.output.write_text(json.dumps(data,indent=2)+"\n")
print(data["converged"])
