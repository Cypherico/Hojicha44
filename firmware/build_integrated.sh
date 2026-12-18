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
if [[ "${H44_WORKING_TREE_BUILD:-0}" == 1 ]]; then
  python3 firmware/source_receipt.py --working-tree > "$dest/SOURCE.json"
else
  python3 firmware/source_receipt.py > "$dest/SOURCE.json"
fi
python3 firmware/integrated_receipt.py "$workspace" --check-workspace
cp -R firmware/config "$dest/config"
board="$root/firmware/boards/arm/hojicha44_integrated"
overlay="$board/hojicha44_integrated.overlay"
config="$board/integrated.conf"
if [[ -n "${HOJICHA44_INTEGRATED_CONF:-}" ]]; then
  config="$config;$HOJICHA44_INTEGRATED_CONF"
fi
cd "$workspace"
pinned="$(awk '/^[[:space:]]*revision:/ {print $2; exit}' "$dest/config/west.yml")"
test "$(git -C zmk rev-parse HEAD)" = "$pinned"
export Zephyr_DIR="$workspace/zephyr/share/zephyr-package/cmake"
for variant in ${3:-mac_left mac_right win_left win_right reset}; do
  if [[ "$variant" == reset ]]; then
    targets=(settings_reset)
  else
    python3 "$root/firmware/integrated_keymap.py" \
      "$root/firmware/config/variants/hojicha44_$variant.keymap" "$dest/config/hojicha44.keymap"
    targets=(hojicha44_left hojicha44_right)
  fi
  for target in "${targets[@]}"; do
    extra=("-DSHIELD=$target" "-DZMK_CONFIG=$dest/config" "-DZMK_EXTRA_MODULES=$root/firmware")
    extra+=("-DEXTRA_CONF_FILE=$config")
    if [[ "$target" == hojicha44_right ]]; then
      extra+=("-DEXTRA_DTC_OVERLAY_FILE=$overlay;$board/hojicha44_integrated_right.overlay")
    elif [[ "$target" == hojicha44_left ]]; then
      extra+=("-DEXTRA_DTC_OVERLAY_FILE=$overlay")
    fi
    build="$dest/build/$variant/$target"
    west build -b hojicha44_integrated -d "$build" "$workspace/zmk/app" -- "${extra[@]}"
    if [[ "$target" != settings_reset ]]; then
      cp "$dest/config/hojicha44.keymap" "$build/input.keymap"
    fi
    mkdir -p "$dest/hex/$variant"
    cp "$build/zephyr/zmk.hex" "$dest/hex/$variant/$target.hex"
  done
done
python3 "$root/firmware/integrated_receipt.py" "$dest" --record "$workspace"
cd "$dest"
find hex -name '*.hex' -print | LC_ALL=C sort | while IFS= read -r file; do
  shasum -a 256 "$file"
done > SHA256SUMS
