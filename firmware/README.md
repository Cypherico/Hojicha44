# Hojicha44 firmware

The [ZMK shield](boards/shields/hojicha44/) defines the two halves. The left half is central and the right half connects over BLE. The [build matrix](build.yaml) produces both halves and a settings-reset image in GitHub Actions.

The [keymap guide](keymap.md) describes the layers, knob bindings, and four variants for macOS or Windows/Linux with Space under either thumb. The [keymap generator](config/gen_keymap.py) reads the [layout specification](../hardware/spec/layout.yaml). See the [GPIO map](gpio-map.md) for controller pin assignments.
