from pathlib import Path
import concurrent.futures
import re
import subprocess
import sys
sys.path.insert(0, 'hardware/pcb/integrated')
from fault_check import deck

out = Path('out/v0.7.3/trial')
out.mkdir(exist_ok=True)
cases = [('hot', 'reverse_while_on', 60, 12, 2.2, 15),
         ('cold', 'reverse_while_on_no_usb', -20, 8, 1, 10)]
def run(case, cbat_scale, c11, clamp_nh):
    name, scenario, temp, delay, cap, loop = case
    path = out / f'{name}-{cbat_scale}-{c11}-tvs{clamp_nh}n.cir'
    text = deck(scenario, temp, delay, .05, cap*cbat_scale, 500, .8,
                bypass_nf=c11, bypass_nh=loop, preroll_us=1)
    if clamp_nh:
        # Upper 25 C SMF8.5A breakdown/clamp-point chord, with explicitly
        # assumed TVS capacitance and local mounting loop. Diagnostic only.
        shunts = "".join(f"""Lds{i} d{i} c_ds{i} {clamp_nh}n
Rds{i} c_ds{i} tvs_ds{i} 30m
Bds{i} tvs_ds{i} common I={{max(0,(v(tvs_ds{i},common)-10.4)/.288)}}
Cds{i} tvs_ds{i} common 300p
""" for i in (1, 2))
        text = text.replace(".options", shunts + ".options")
    path.write_text(text[:text.index('.tran')] + '''
.tran 1n 36u 0 .5n
.meas tran low MIN v(vbat)
.meas tran fet MAX v(fet_vds)
.end
''')
    r = subprocess.run(['ngspice','-b',str(path)],capture_output=True,text=True)
    return path.stem, re.findall(r'(?m)^(?:low|fet)\s+=\s+[+e\-.0-9]+',r.stdout), r.returncode
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    jobs = [pool.submit(run,c,cb,9.4,nh) for c in cases for cb in [1,2] for nh in [1,3,8,15]]
    for result in jobs:
        print(*result.result())
