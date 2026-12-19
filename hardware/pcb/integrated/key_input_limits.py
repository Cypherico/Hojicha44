#!/usr/bin/env python3
"""Screen direct Choc inputs at both regulated rail and GPIO pull-up limits."""
from itertools import product
import json

# Nordic GPIO guaranteed thresholds and pull range. The rail range includes
# the PMIC's static tolerance. The board allowances require bench confirmation.
RAIL_V = (2.09, 2.31)
PULL_OHM = (11_000, 16_000)
CLOSED_PATH_OHM = 5
OPEN_LEAKAGE_A = 2e-6
NOISE_RESERVE_V = 0.10
KEYS = 21


def calculate():
    currents, low_margin, high_margin = [], [], []
    for rail, pull in product(RAIL_V, PULL_OHM):
        open_voltage = rail - pull * OPEN_LEAKAGE_A
        closed_voltage = rail * CLOSED_PATH_OHM / (pull + CLOSED_PATH_OHM)
        # Treat leakage into the closed input as a separate worst-case offset.
        closed_voltage += OPEN_LEAKAGE_A * CLOSED_PATH_OHM
        currents.append(rail / (pull + CLOSED_PATH_OHM))
        low_margin.append(.30 * rail - closed_voltage)
        high_margin.append(open_voltage - .70 * rail)
    low, high = min(low_margin), min(high_margin)
    if min(low, high) < NOISE_RESERVE_V or min(RAIL_V) < 2 or min(currents) < 10e-6:
        raise ValueError("Direct key input fails contact excitation or logic reserve")
    return {
        "rail_V": RAIL_V, "pull_ohm": PULL_OHM,
        "closed_path_allowance_ohm": CLOSED_PATH_OHM,
        "open_leakage_allowance_uA": OPEN_LEAKAGE_A * 1e6,
        "noise_reserve_V": NOISE_RESERVE_V,
        "low_margin_V": round(low, 6), "high_margin_V": round(high, 6),
        "low_budget_after_noise_V": round(low - NOISE_RESERVE_V, 6),
        "high_budget_after_noise_V": round(high - NOISE_RESERVE_V, 6),
        "held_key_uA": [round(min(currents) * 1e6, 3), round(max(currents) * 1e6, 3)],
        "all_keys_held_upper_mA": round(KEYS * max(RAIL_V) / min(PULL_OHM) * 1e3, 3),
    }


if __name__ == "__main__":
    print(json.dumps(calculate(), indent=2))
