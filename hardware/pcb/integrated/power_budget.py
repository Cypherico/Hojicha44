#!/usr/bin/env python3
"""Estimate pack-side use from rail states, efficiency and always-on losses."""
import argparse
import json
import math
from pathlib import Path

from key_input_limits import KEYS, PULL_OHM

SECONDS_PER_DAY = 24 * 3600
HANDS = ("left", "right")


def positive(value, name, *, allow_zero=False):
    if not isinstance(value, (int, float)) or not math.isfinite(value) or (
            value < 0 if allow_zero else value <= 0):
        raise ValueError(f"{name}: expected a {'non-negative' if allow_zero else 'positive'} finite number")
    return value


def fraction(value, name, *, allow_zero=False):
    if positive(value, name, allow_zero=allow_zero) > 1:
        raise ValueError(f"{name}: fraction exceeds one")
    return value


def profile_result(inputs, profile, hand):
    pack = inputs["pack"]
    rail_v = positive(inputs["rail_v"], "regulated rail V")
    pack_v = positive(pack["mean_discharge_v"], "mean pack voltage")
    usable_capacity = positive(pack["nominal_mah"], "nominal pack mAh")
    for factor in ("temperature_capacity_fraction", "end_of_life_capacity_fraction",
                   "usable_discharge_fraction"):
        usable_capacity *= fraction(pack[factor], factor)

    board = inputs["board"]
    pack_always = (positive(pack["pcm_ua"], "PCM current", allow_zero=True)
                   + positive(pack["self_discharge_equivalent_ua"], "self discharge", allow_zero=True))
    guard = positive(board["enabled_guard_ua"], "guard current", allow_zero=True)
    guard += positive(board["pmic_standing_ua"], "PMIC standing current", allow_zero=True)
    guard += positive(board["on_leakage_ua"], "ON leakage", allow_zero=True)
    off = positive(board["physical_off_ua"], "board OFF leakage", allow_zero=True)
    contact_ohms = positive(board["encoder_contact_pull_ohm"], "encoder pull resistance")
    per_contact_ua = rail_v * 1e6 / contact_ohms

    durations = profile["state_hours"]
    if set(durations) - set(inputs["rail_states"]):
        raise ValueError("Unrecognized power state")
    if any(not math.isfinite(hours) or hours < 0 for hours in durations.values()):
        raise ValueError("Invalid state hours")
    if not math.isclose(sum(durations.values()), 24, abs_tol=1e-8):
        raise ValueError("Each profile must allocate 24 hours")
    contacts = fraction(profile["mean_contact_fraction"], "encoder contact duty", allow_zero=True)
    population = positive(board["encoder_contacts"], "encoder contacts")
    held_keys = positive(profile["mean_held_keys"], "mean held keys", allow_zero=True)
    if held_keys > KEYS:
        raise ValueError("Held-key count exceeds one half")
    held_keys_ua = held_keys * (rail_v * 1e6 / min(PULL_OHM))
    wake_count = positive(profile["wake_count"], "wake count", allow_zero=True)
    wake_rail_uc = positive(board["wake_incremental_rail_uc"], "wake charge", allow_zero=True)
    wake_efficiency = fraction(board["wake_efficiency"], "wake efficiency")

    state_current = {}
    daily_mah = pack_always * 24 / 1000
    for name, hours in durations.items():
        if name == "physical_off":
            current_ua = off
        else:
            state = inputs["rail_states"][name]
            efficiency = fraction(state["efficiency"], f"{name} efficiency")
            rail_ua = positive(state[hand], f"{name} {hand} rail current", allow_zero=True)
            if name in ("typing", "connected_idle", "advertising", "split_reconnect"):
                rail_ua += per_contact_ua * population * contacts + held_keys_ua
            current_ua = guard + rail_ua * rail_v / (pack_v * efficiency)
        daily_mah += hours * current_ua / 1000
        state_current[name] = round(current_ua, 3)

    # Rail wake charge in µC -> rail energy in µJ -> pack charge in µC.
    wake_pack_uc = wake_count * wake_rail_uc * rail_v / (pack_v * wake_efficiency)
    daily_mah += wake_pack_uc / 3_600_000
    positive(daily_mah, "daily pack depletion")
    return {
        "usable_capacity_mah": round(usable_capacity, 3),
        "state_board_current_ua": state_current,
        "always_on_pack_penalty_ua": pack_always,
        "daily_use_mah": round(daily_mah, 4),
        "estimated_days": round(usable_capacity / daily_mah, 2),
    }


def calculate(data):
    return {
        "evidence_class": "planning_sensitivity_only",
        "profiles": {
            name: {hand: profile_result(data, profile, hand) for hand in HANDS}
            for name, profile in data["profiles"].items()
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path, nargs="?", default=Path(__file__).with_name("power-budget.json"))
    args = parser.parse_args()
    print(json.dumps(calculate(json.loads(args.scenario.read_text())), indent=2))
