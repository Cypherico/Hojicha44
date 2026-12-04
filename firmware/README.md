# Hojicha44 firmware

The [ZMK shield](boards/shields/hojicha44/) defines the two halves. The left half is central and the right half connects over BLE. The [build matrix](build.yaml) produces both halves and a settings-reset image in GitHub Actions.

The [keymap guide](keymap.md) describes the layers, knob bindings, and four variants for macOS or Windows/Linux with Space under either thumb. The [keymap generator](config/gen_keymap.py) reads the [layout specification](../hardware/spec/layout.yaml). See the [GPIO map](gpio-map.md) for controller pin assignments.

## Clean candidate builds

Use a west workspace initialized from the pinned [manifest](config/west.yml).
For the local v0.6.1 build use Python 3.12, west 1.5.0, and Arm GNU
13.2.Rel1. With the toolchain selected and the west environment active, run
`bash firmware/build_candidate.sh /path/to/west-workspace out/firmware-candidate`
from the repository root to build both shields for all four variants and
settings reset into fresh directories. Keep the log with the UF2 checksums.

The suffixes in `mac_right` and `win_right` select the Space thumb.
The left controller remains central in each supported variant.
The debug jack is fitted on both boards. Connect or disconnect it only
with both battery switches off and both USB cables unplugged.

### Experimental sleep builds

The verified default leaves deep sleep disabled. For a separate bench
build, add `-DEXTRA_CONF_FILE=<absolute path to firmware/experimental/sleep.conf>`
to the CMake arguments for each half in a fresh build directory. Use the
same variant on both halves and apply the
[first-article wake checklist](../hardware/spec/first-article.md).
