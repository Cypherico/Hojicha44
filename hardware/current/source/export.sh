#!/bin/bash
set -eu
out=$1
py=$2
ki=$3
hardware=$PWD/hardware
root=$hardware/pcb/integrated
mkdir -p "$out/Verification" "$out/Mechanical"
for half in Left Right; do
    name="Hojicha44-Integrated-$half"
    stem="$out/KiCad/$name"
    bare="$out/Bare-PCB/$half"
    assy="$out/PCBA/$half"
    checks="$out/Verification"
    mkdir -p "$bare" "$assy"
    "$ki" sch erc --severity-all --format json --exit-code-violations -o "$checks/$half-ERC.json" "$stem.kicad_sch"
    "$ki" sch export netlist --format kicadxml -o "$stem.xml" "$stem.kicad_sch"
    "$ki" pcb drc --refill-zones --save-board --schematic-parity --severity-all --format json \
        --exit-code-violations -o "$checks/$half-DRC.json" "$stem.kicad_pcb"
    "$ki" pcb export gerbers --check-zones \
        -l 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,F.Paste,B.Paste,Edge.Cuts' \
        -o "$bare/" "$stem.kicad_pcb"
    "$ki" pcb export drill --drill-origin absolute --excellon-separate-th \
        --generate-report --generate-map --map-format svg -o "$bare/" "$stem.kicad_pcb"
    "$ki" pcb export ipcd356 -o "$bare/$name.d356" "$stem.kicad_pcb"
    "$ki" sch export bom --fields 'Reference,Value,MPN,Footprint,${QUANTITY}' \
        --labels 'Refs,Value,MPN,Footprint,Qty' --group-by 'MPN,Footprint' \
        --exclude-dnp -o "$assy/$half-BOM.csv" "$stem.kicad_sch"
    "$ki" pcb export pos --format csv --units mm --smd-only --exclude-dnp \
        -o "$assy/$half-positions.raw.csv" "$stem.kicad_pcb"
    PYTHONPATH="$root" "$py" -B -c \
        'import sys; from pathlib import Path; from gerber_assembly import export; export(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])' \
        "$bare" "$assy" "$half"
    "$ki" sch export svg -o "$assy/" "$stem.kicad_sch"
    "$ki" pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet \
        --sketch-pads-on-fab-layers -l 'F.Fab,Edge.Cuts' -o "$assy/$half-front.svg" "$stem.kicad_pcb"
    "$ki" pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet --mirror \
        --sketch-pads-on-fab-layers -l 'B.Fab,Edge.Cuts' -o "$assy/$half-back.svg" "$stem.kicad_pcb"
    "$ki" pcb export step --board-only -o "$out/Mechanical/$name-substrate.step" "$stem.kicad_pcb"
    "$py" -B "$hardware/case/pcb_datum.py" "$out/Mechanical/$name-substrate.step" \
        "$out/Mechanical/$name-PCB-finished-max.step"
done
