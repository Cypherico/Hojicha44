#!/usr/bin/env python3
"""Check PHY DC corners and the existing protector's USB trickle envelope."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from npm1304_reverse_protection import Case, run, violations


def lockout(threshold, high, low, leakage):
    return threshold * (1 + high / low) + leakage * high


def check_usb():
    starts, trips, releases = [], [], []
    for a, b, c in product((.998, 1.002), repeat=3):
        upper, middle, lower = 28_700*a, 6_040*b, 9_310*c
        # Allow both input leakage currents to shift the shared divider.
        for leakage in (-.2e-6, .2e-6):
            starts.extend(lockout(t, upper, middle+lower, leakage) for t in (1.18, 1.22))
            trips.extend(lockout(t, upper+middle, lower, leakage) for t in (1.17, 1.22))
            releases.extend(lockout(t, upper+middle, lower, leakage) for t in (1.08, 1.13))
    assert max(starts) < 4.4 and min(trips) > 5.5 and max(trips) < 5.8
    # 350 mV upstream droop at 100 mA, 131 mΩ switch, 100 mΩ board.
    resistance = .131 + .100
    for source, upstream_drop, phy_load in product((4.75, 5.5), (0, .350), (.00017, .020)):
        connector = source - upstream_drop
        phy = connector - resistance * phy_load
        assert 4.35 <= phy <= 5.5
    assert 3.5 + resistance < 6
    print(f"USB: minimum PHY {4.4-resistance*.020:.3f} V, "
          f"OVLO {min(trips):.3f}–{max(trips):.3f} V, "
          f"release {min(releases):.3f}–{max(releases):.3f} V")


def check_recovery(directory):
    # The PMIC recommended minimum VBUS is 4 V. Cold start uses its VBUS
    # path and voltage strap, and firmware enables trickle after boot.
    for usb in (4.4, 5.0):
        case = Case(f"recovery_{usb}", cell=2.75, usb=True, vbus=usb,
                    charge=.046, precharge=True, expected="trickle")
        _, result = run(case, directory)
        assert not violations(case, result), result
        print(f"Recovery fixture at {usb:.1f} V: {-result['iq']*1000:.3f} mA into closed PCM")


if __name__ == "__main__":
    check_usb()
    with TemporaryDirectory() as directory:
        check_recovery(Path(directory))
