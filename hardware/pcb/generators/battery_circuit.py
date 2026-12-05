"""Carrier battery protection, shared by the schematic and PCB generators."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Part:
    reference: str
    symbol: str
    footprint: str
    value: str
    mpn: str
    nets: tuple
    left: tuple
    right: tuple


# Opposed PMOS body diodes share their cathodes (both sources).
# Series NMOS gates require both the raw pack power contact and the independent
# pack-positive contact to be above ground before the PMOS pair turns on.
RESISTOR = "Resistor_SMD:R_0603_1608Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
PARTS = (
    Part("F_{}1", "Fuse", "Fuse:Fuse_1206_3216Metric", "200mA PPTC", "1206L020/30YR",
         ("VBAT_POLARITY", "VBAT_SAFE"), (-3.25, 0), (3.25, 0)),
    Part("Q_{}1", "Q_PMOS_GSD", SOT23, "DMP1045U", "DMP1045U-7",
         ("BAT_GATE", "BAT_SOURCE", "VBAT_IN"), (-4, -10), (4.0, -10)),
    Part("Q_{}2", "Q_PMOS_GSD", SOT23, "DMP1045U", "DMP1045U-7",
         ("BAT_GATE", "BAT_SOURCE", "VBAT_POLARITY"), (-4, -6), (4.0, -6)),
    Part("Q_{}4", "Q_NMOS_GSD", SOT23, "DMN2004K", "DMN2004K-7",
         ("VBAT_IN", "GND", "BAT_ENABLE"), (-2.5, -16), (2.5, -16)),
    Part("R_{}4", "R", RESISTOR, "100k", "RC0603FR-07100KL",
         ("VBAT_IN", "GND"), (-1, -12), (1.0, -13.2)),
    Part("R_{}5", "R", RESISTOR, "100k", "RC0603FR-07100KL",
         ("PACK_ID", "GND"), (2, -12), (-2.0, -12)),
    Part("R_{}6", "R", RESISTOR, "47k", "RC0603FR-0747KL",
         ("BAT_SOURCE", "BAT_GATE"), (0, -6), (0.0, -6)),
    Part("C_{}1", "C", "Capacitor_SMD:C_0603_1608Metric", "1nF", "C1608C0G1H102J080AA",
         ("BAT_SOURCE", "BAT_GATE"), (0, -3.5), (0.0, -3.5)),
    Part("Q_{}3", "Q_NMOS_GSD", SOT23, "DMN2004K", "DMN2004K-7",
         ("PACK_ID", "BAT_ENABLE", "BAT_GATE"), (1.5, -9), (-1.5, -9)),
)

def net_name(net, tag):
    return net if net == "GND" else f"{net}_{tag}"
