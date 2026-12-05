#!/usr/bin/env bash
# Run from the repository root with west and the pinned toolchain on PATH.
set -euo pipefail
root="$PWD"
workspace="$(cd "$1" && pwd)"
mkdir -p "$2"
dest="$(cd "$2" && pwd)"
receipt_args=("${@:3}")
if [[ -e "$dest/config" || -e "$dest/firmware" || -e "$dest/build" ]]; then
  echo "Use an empty build directory: $dest" >&2
  exit 1
fi
python3 firmware/config/gen_keymap.py --check
mkdir -p "$dest/firmware" "$dest/config"
python3 firmware/source_receipt.py "${receipt_args[@]}" > "$dest/firmware/SOURCE.json"
cp -R firmware/config/. "$dest/config/"
cd "$workspace"
pinned="$(awk '/^    revision:/ {print $2; exit}' "$dest/config/west.yml")"
test "$(git -C zmk rev-parse HEAD)" = "$pinned"
west list -f '{path} {revision}' | while read -r path revision; do
  if [[ "$path" != config ]]; then
    commit="$(git -C "$path" rev-parse HEAD)"
    test "$commit" = "$(git -C "$path" rev-parse 'manifest-rev^{commit}')"
    test -z "$(git -C "$path" status --porcelain --untracked-files=no)"
    printf '%s %s %s\n' "$path" "$revision" "$commit"
  fi
done
west --version
cmake --version
export Zephyr_DIR="$workspace/zephyr/share/zephyr-package/cmake"
for variant in mac_left mac_right win_left win_right reset; do
  if [[ "$variant" == reset ]]; then
    shields=(settings_reset)
  else
    cp "$root/firmware/config/variants/hojicha44_$variant.keymap" "$dest/config/hojicha44.keymap"
    shields=(hojicha44_left hojicha44_right)
  fi
  for shield in "${shields[@]}"; do
    if [[ "$variant" == reset ]]; then
      target="$dest/firmware/settings_reset.uf2"
    else
      mkdir -p "$dest/firmware/$variant"
      target="$dest/firmware/$variant/$shield.uf2"
    fi
    build="$dest/build/$variant/$shield"
    west build -b nice_nano_v2 -d "$build" "$workspace/zmk/app" -- \
      -DSHIELD="$shield" -DZMK_CONFIG="$dest/config" -DZMK_EXTRA_MODULES="$root/firmware"
    case "$shield" in
      hojicha44_left) grep -qx 'CONFIG_ZMK_USB=y' "$build/zephyr/.config" ;;
      hojicha44_right)
        if grep -qx 'CONFIG_ZMK_USB=y' "$build/zephyr/.config"; then
          echo "Peripheral unexpectedly enabled USB HID" >&2
          exit 1
        fi
        ;;
    esac
    cp "$build/zephyr/zmk.uf2" "$target"
  done
done
cd "$dest/firmware"
find . -name '*.uf2' -print | LC_ALL=C sort | while IFS= read -r file; do
  shasum -a 256 "$file"
done > SHA256SUMS
python3 "$root/firmware/source_receipt.py" "${receipt_args[@]}" | cmp "$dest/firmware/SOURCE.json" -
