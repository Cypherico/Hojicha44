"""Exercise the compiled Hojicha44 keymap contract on a host.

This exercises resolved Zephyr data and a small layer dispatch model. It
does not emulate ZMK scheduling, BLE transport, debounce, or hold-tap timing.
"""
import argparse
from pathlib import Path
import re
import unittest


VARIANTS = ("mac_left", "mac_right", "win_left", "win_right")
LAYERS = ("default_layer", "lower_layer", "raise_layer", "adjust_layer")


def node(dts, name):
    match = re.search(rf"(?ms)^(\t+)(?:\w+: )?{name} \{{(.*?)^\1\}};", dts)
    if not match:
        raise ValueError(f"Missing compiled node {name}")
    return match[2]


def bindings(dts_node, prop):
    expression = re.search(rf"(?m)^\s*{prop} = (.+);$", dts_node)
    if not expression:
        raise ValueError(f"Missing {prop}")
    return [tuple(record.split()) for record in re.findall(r"&[^&>,]+", expression[1])]


def lookup(layers, position, held):
    # Resolve the two momentary layer switches plus the Adjust condition.
    active = set(held)
    if {1, 2} <= active:
        active.add(3)
    for index in sorted(active | {0}, reverse=True):
        action = layers[index][position]
        if action != ("&trans",):
            return action
    raise ValueError("Unbound base position")


class CompiledKeymaps(unittest.TestCase):
    def test_all_hands_and_variants(self):
        for variant in VARIANTS:
            maps = []
            for hand in ("left", "right"):
                with self.subTest(variant=variant, hand=hand):
                    dts = (self.build / variant / f"hojicha44_{hand}" / "zephyr/zephyr.dts").read_text()
                    layout = [bindings(node(dts, layer), "bindings") for layer in LAYERS]
                    maps.append(layout)
                    self.check_layout(dts, layout, variant)
                    local, peer = node(dts, f"encoder_{hand}"), node(
                        dts, "encoder_right" if hand == "left" else "encoder_left")
                    self.assertIn('status = "okay";', local)
                    self.assertIn('status = "disabled";', peer)
                    self.assertIn("sensors = < &left_encoder &right_encoder >;", dts)
            self.assertEqual(maps[0], maps[1])

    def check_layout(self, dts, layers, variant):
        self.assertEqual([len(layer) for layer in layers], [48] * 4)
        adjust = node(dts, "adjust_cond")
        self.assertIn("if-layers = < 0x1 0x2 >;", adjust)
        self.assertIn("then-layer = < 0x3 >;", adjust)
        self.assertEqual(lookup(layers, 36, ()), ("&mo", "0x1"))
        self.assertEqual(lookup(layers, 42, ()), ("&mo", "0x2"))
        space, enter = ("&kp", "0x7002c"), ("&kp", "0x70028")
        thumb_actions = [lookup(layers, position, ()) for position in (38, 44)]
        self.assertEqual(thumb_actions, [space, enter] if variant.endswith("left") else [enter, space])
        self.assertEqual(lookup(layers, 0, ()), ("&kp", "0x70014"))  # Q
        self.assertEqual(lookup(layers, 0, (1,)), ("&kp", "0x7001e"))  # 1
        self.assertEqual(lookup(layers, 0, (2,)), ("&kp", "0x70029"))  # Esc
        self.assertEqual(lookup(layers, 37, (1,)), ("&kp", "0x7002b"))  # transparent Tab
        self.assertEqual(lookup(layers, 2, (1, 2)), ("&sys_reset",))
        self.assertEqual(lookup(layers, 3, (1, 2)), ("&bt", "0x0", "0x0"))  # clear bond
        self.assertEqual(lookup(layers, 24, (2,)),
                         ("&kp", "0x807001d" if variant.startswith("mac") else "0x107001d"))
        modifiers = [int(lookup(layers, position, ())[1], 16) & 0xff
                     for position in (12, 13, 14, 15, 18, 19, 20, 21)]
        self.assertEqual(modifiers, [0xe0, 0xe2, 0xe3, 0xe1, 0xe4, 0xe6, 0xe7, 0xe5]
                         if variant.startswith("mac") else
                         [0xe3, 0xe2, 0xe0, 0xe1, 0xe7, 0xe6, 0xe4, 0xe5])
        for side, other_positions in (
            ("home_row_mod_left", set(range(6, 12)) | set(range(18, 24)) | set(range(30, 36)) | {42, 43, 44}),
            ("home_row_mod_right", set(range(0, 6)) | set(range(12, 18)) | set(range(24, 30)) | {36, 37, 38}),
        ):
            hold = node(dts, side)
            triggers = re.search(r"hold-trigger-key-positions = < ([^>]+) >;", hold)
            self.assertIsNotNone(triggers)
            self.assertEqual({int(pos, 16) for pos in triggers[1].split()}, other_positions)
            self.assertIn("hold-trigger-on-release;", hold)
        for idx, motion in enumerate((
            ("&inc_dec_kp", "0xc00e9", "0xc00ea"), ("&dial_scroll",),
            ("&inc_dec_kp", "0xc00b6", "0xc00b5"), ("&inc_dec_kp", "0xc00e9", "0xc00ea"),
        )):
            self.assertEqual(bindings(node(dts, LAYERS[idx]), "sensor-bindings"), [motion, motion])
            for position in (46, 47):
                self.assertEqual(layers[idx][position], ("&kp", "0xc00e2"))

    def test_settings_reset_has_no_split_role(self):
        config = set((self.build / "reset/settings_reset/zephyr/.config").read_text().splitlines())
        self.assertTrue({"CONFIG_ZMK_SETTINGS_RESET_ON_START=y",
                         "CONFIG_HOJICHA44_CHARGING_DISABLED=y"} <= config)
        self.assertFalse({"CONFIG_ZMK_SPLIT=y", "CONFIG_ZMK_BLE=y",
                          "CONFIG_BOOTLOADER_MCUBOOT=y"} & config)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("firmware_build", type=Path)
    args = parser.parse_args()
    CompiledKeymaps.build = args.firmware_build / "build"
    unittest.main(argv=[__file__])
