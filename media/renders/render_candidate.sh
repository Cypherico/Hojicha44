#!/usr/bin/env bash
# Run from the repository root after building and verifying the asset cache.
set -euo pipefail
blender="${H44_BLENDER:-blender}"
out="${1:-media/renders/output/v0.6.1}"
studio() {
  "$blender" -b --python-exit-code 1 --python media/renders/scene.py -- \
    --res 3200x2000 "$@"
}
studio --colourway bright --setups bright --shots hero,exploded,orbit,top \
  --stack-colors --samples 16 --out "$out"
studio --colourway dark --setups dark --shots hero,orbit,top --samples 16 --out "$out"
studio --colourway play --setups bright --shots hero --samples 24 --out "$out/play"
studio --colourway artisan --setups bright --shots artisan --samples 24 --out "$out/artisan"
"$blender" -b --python-exit-code 1 --python media/renders/scene_env.py -- \
  --shots mat --res 3200x2000 --samples 32 --out "$out"
H44_PCB_RENDER_OUT="$out/pcb" python3 media/renders/render_pcb.py all
bash media/renders/build_previews.sh "$out"
python3 media/renders/manifest.py "$out"
