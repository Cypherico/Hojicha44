#!/usr/bin/env bash
# Run from the repository root with the pinned west workspace and compiler.
set -euo pipefail
root="$PWD"
workspace="$(cd "$1" && pwd)"
mkdir -p "$2"
dest="$(cd "$2" && pwd)"
if [[ -e "$dest/config" ]]; then
  echo "Use a fresh build destination" >&2
  exit 1
fi
python3 firmware/source_receipt.py --working-tree > "$dest/SOURCE.json"
cp -R firmware/config "$dest/config"
overlay="$root/firmware/boards/arm/hojicha44_integrated/hojicha44_integrated.overlay"
cd "$workspace"
pinned="$(awk '/^[[:space:]]*revision:/ {print $2; exit}' "$dest/config/west.yml")"
test "$(git -C zmk rev-parse HEAD)" = "$pinned"
export Zephyr_DIR="$workspace/zephyr/share/zephyr-package/cmake"
for variant in ${3:-mac_left mac_right win_left win_right reset}; do
  if [[ "$variant" == reset ]]; then
    targets=(settings_reset)
  else
    cp "$root/firmware/config/variants/hojicha44_$variant.keymap" "$dest/config/hojicha44.keymap"
    targets=(hojicha44_left hojicha44_right)
  fi
  for target in "${targets[@]}"; do
    extra=("-DSHIELD=$target" "-DZMK_CONFIG=$dest/config" "-DZMK_EXTRA_MODULES=$root/firmware")
    if [[ "$target" != settings_reset ]]; then
      extra+=("-DEXTRA_DTC_OVERLAY_FILE=$overlay")
    fi
    if [[ -n "${HOJICHA44_INTEGRATED_CONF:-}" ]]; then
      extra+=("-DEXTRA_CONF_FILE=$HOJICHA44_INTEGRATED_CONF")
    fi
    build="$dest/build/$variant/$target"
    west build -b hojicha44_integrated -d "$build" "$workspace/zmk/app" -- "${extra[@]}"
    mkdir -p "$dest/hex/$variant"
    cp "$build/zephyr/zmk.hex" "$dest/hex/$variant/$target.hex"
  done
done
cd "$dest"
find hex -name '*.hex' -print | LC_ALL=C sort | while IFS= read -r file; do
  shasum -a 256 "$file"
done > SHA256SUMS
