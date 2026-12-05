"""Check the active battery header without an installed KiCad library."""
import os
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hardware" / "plate"))
import gen_plate
import gen_pcb

os.environ.pop("KICAD_STOCK_FP", None)
lib = "Connector_JST"
name = "JST_PH_S3B-PH-K_1x03_P2.00mm_Horizontal"
with patch.object(gen_pcb, "STOCK_FP", "/no-system-kicad"):
    source = gen_plate.fp_source(lib, name)

stock = ROOT / "hardware" / "pcb" / "stock" / f"{lib}.pretty" / f"{name}.kicad_mod"
expected = gen_pcb.frame.mirror_geometry(stock.read_text())
assert source == expected, f"{name}: plate and PCB footprint geometry differs"
print(f"{name}: resolved from pcb/stock without a KiCad installation")
