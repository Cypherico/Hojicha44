#!/bin/bash
# Run from an unmodified v0.7.6 integrated hardware tree. Outputs are experimental.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
py=${PYTHON:-python3}
ki=${KICAD_CLI:-kicad-cli}
: "${KICAD10_3DMODEL_DIR:?Set the KiCad 10 3dmodels directory}"
: "${1:?Supply a new output directory}"
[[ ! -e "$1" ]] || { echo "Use a new output directory" >&2; exit 2; }
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/hardware/pcb/integrated:$PWD/hardware/pcb/generators:$PWD/hardware/plate:$PWD/hardware/case"
[[ "$("$py" -c 'print(__debug__)')" == True ]] || exit 2
shasum -a 256 --check "$src/inputs.sha256" > /dev/null
mkdir -p "$1"/{Verification,Battery,Mechanical/{Plate,Enclosure}}
out=$(cd "$1" && pwd)
cp -R "$src" "$out/source"
cp "$src/../README.md" "$out/"
cp "$src/../Battery/"{Protection.md,Enquiry.txt,H44-BAT-01.svg} "$out/Battery/"
"$py" "$src/derive_pcb.py" hardware/pcb/integrated/kicad "$out/KiCad"
bash "$src/export.sh" "$out" "$py" "$ki"
"$py" "$src/check_pcb.py" "$out"
for h in Left Right; do
    "$py" "$src/fit.py" "$out" "$h" | tee "$out/Verification/$h-build.log"
    "$py" "$src/verify_fit.py" "$out" "$h" | tee "$out/Verification/$h-fit.log"
done
"$py" "$src/harness.py" "$out" | tee "$out/Verification/harness.log"
"$py" "$src/protection.py" "$out"
"$py" "$src/stress.py" "$out"
"$py" "$src/charger_overlap.py" "$out"
"$py" "$src/budget.py" "$out"
"$py" "$src/seal.py" "$out"
