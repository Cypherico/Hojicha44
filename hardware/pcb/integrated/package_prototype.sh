#!/usr/bin/env bash
# Export the reviewed revision from the checked-in design. Run from the repository root.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
hardware="$(cd "$root/../.." && pwd)"
out="${1:?Provide a fresh output directory}"
fw="$(cd "${2:?Provide the charging-disabled firmware build output}" && pwd)"
ki="${KICAD_CLI:-kicad-cli}"
test ! -e "$out"
mkdir -p "$out"/{Bare-PCB,PCBA,Mechanical,Firmware,KiCad,Verification}
out="$(cd "$out" && pwd)"
cp "$root"/kicad/*.kicad_{pcb,sch,pro,sym} "$root"/kicad/*-lib-table "$out/KiCad/"
cp -R "$root"/kicad/{Integrated.pretty,Hojicha44.3dshapes} "$out/KiCad/"
cp "$root/stackup.json" "$out/Bare-PCB/"
cp "$root"/assembly/{PROTOTYPE,SOURCING,JLCPCB-ORDER,FIRST-ARTICLE}.md "$out/"
cp "$hardware/spec/qualification.json" "$out/Verification/"
cp "$hardware/spec/integrated-battery-enquiry.md" "$out/Verification/"
cp "$root"/evidence/{guard-limits,mechanical-fit,packaging,battery-clearance}.json "$out/Verification/"
cp "$root"/evidence/fault-sweep*.txt "$out/Verification/"
cp "$root/evidence/PRE-FAB-VERIFICATION.md" "$out/Verification/"
cp -R "$root/evidence/v0.7.1" "$out/Verification/"
cp -R "$hardware/case/print/integrated" "$out/Mechanical/Enclosure"
cp -R "$hardware/plate/integrated" "$out/Mechanical/Plate"
cp -R "$fw"/{hex,SHA256SUMS,SOURCE.json} "$out/Firmware/"
(cd "$out/Firmware" && shasum -a 256 --check SHA256SUMS)
for half in Left Right; do
    name="Hojicha44-Integrated-$half"
    stem="$out/KiCad/$name"
    bare="$out/Bare-PCB/$half"
    assy="$out/PCBA/$half"
    checks="$out/Verification"
    mkdir -p "$bare" "$assy"
    "$ki" sch erc --format json --exit-code-violations -o "$checks/$half-ERC.json" "$stem.kicad_sch"
    "$ki" sch export netlist --format kicadxml -o "$stem.xml" "$stem.kicad_sch"
    "$ki" pcb drc --refill-zones --save-board --schematic-parity --format json \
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
        -o "$assy/$half-positions.csv" "$stem.kicad_pcb"
    "$ki" sch export svg -o "$assy/" "$stem.kicad_sch"
    "$ki" pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet \
        --sketch-pads-on-fab-layers -l 'F.Fab,Edge.Cuts' -o "$assy/$half-front.svg" "$stem.kicad_pcb"
    "$ki" pcb export svg --mode-single --fit-page-to-board --exclude-drawing-sheet --mirror \
        --sketch-pads-on-fab-layers -l 'B.Fab,Edge.Cuts' -o "$assy/$half-back.svg" "$stem.kicad_pcb"
    "$ki" pcb export step --board-only -o "$out/Mechanical/$name-PCB.step" "$stem.kicad_pcb"
done
PYTHONUNBUFFERED=1 python3 "$root/verify.py" "$out/KiCad" --firmware "$fw" --drc "$out/Verification"
python3 "$root/verify_cam.py" "$out/KiCad" "$out/Bare-PCB" --assembly "$out/PCBA" \
    > "$out/Verification/cam.json"
for half in Left Right; do
    (cd "$out/Bare-PCB/$half" && zip -q -X "../$half-Gerbers.zip" *.g?? *.g1 *.g2 *.drl)
    unzip -tq "$out/Bare-PCB/$half-Gerbers.zip"
done
find "$out/KiCad" -name '*.kicad_prl' -delete
(cd "$out"; find . -type f ! -path './SHA256SUMS' -print | LC_ALL=C sort | while IFS= read -r f; do shasum -a 256 "$f"; done) > "$out/SHA256SUMS"
