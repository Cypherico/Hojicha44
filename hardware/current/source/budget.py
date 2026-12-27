import json
import sys
from pathlib import Path

from power_budget import calculate

base = json.loads(Path("hardware/pcb/integrated/power-budget.json").read_text())
results = {}
for capacity, pcm in [(260, 2), (150, 8), (100, 8), (150, 20)]:
    base["pack"].update(nominal_mah=capacity, pcm_ua=pcm)
    results[f"{capacity}mAh {pcm}uA PCM"] = calculate(base)
(Path(sys.argv[1]) / "Battery/runtime.json").write_text(
    json.dumps(results, indent=2) + "\n"
)
