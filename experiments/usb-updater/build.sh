#!/usr/bin/env bash
# Development kit experiment only. This script never invokes a programmer.
set -euo pipefail
poc="$(cd "$(dirname "$0")" && pwd)"
workspace="$(cd "$1" && pwd)"
mcuboot="$(cd "$2" && pwd)"
dest="$(cd "$(dirname "$3")" && pwd)/$(basename "$3")"
test "$(git -C "$workspace/zephyr" rev-parse HEAD)" = dacab4875df72109b96cc8977547a0dc04875bcd
test "$(git -C "$mcuboot" rev-parse HEAD)" = 13767d0b72eb14ce42eb8aad1e5a133ef66afc54
umask 077
mkdir "$dest"
mkdir "$dest/keys"
cd "$workspace"

imgtool=(python3 "$mcuboot/scripts/imgtool.py")
for half in left right; do
    key="$dest/keys/$half.pem"
    "${imgtool[@]}" keygen -k "$key" -t ecdsa-p256
    west build -b nrf52840dk_nrf52840 -d "$dest/boot-$half" "$mcuboot/boot/zephyr" -- \
        "-DZEPHYR_EXTRA_MODULES=$mcuboot" \
        "-DDTC_OVERLAY_FILE=$poc/partitions.overlay;$poc/recovery.overlay" \
        "-DEXTRA_CONF_FILE=$poc/recovery.conf" "-DCONFIG_BOOT_SIGNATURE_KEY_FILE=\"$key\""
done

west build -b nrf52840dk_nrf52840 -d "$dest/application" zephyr/samples/subsys/mgmt/mcumgr/smp_svr -- \
    "-DZEPHYR_EXTRA_MODULES=$mcuboot" \
    "-DDTC_OVERLAY_FILE=$poc/partitions.overlay;$poc/app.overlay" \
    "-DEXTRA_CONF_FILE=overlay-cdc.conf;$poc/application.conf"

for half in left right; do
    for version in 0.0.1 0.0.2; do
        "${imgtool[@]}" sign -k "$dest/keys/$half.pem" --version "$version" --align 4 \
            --header-size 0x200 --slot-size 0x70000 \
            "$dest/application/zephyr/zephyr.bin" "$dest/$half-$version.bin"
    done
done
python3 "$poc/verify.py" "$mcuboot/scripts/imgtool.py" "$dest"
