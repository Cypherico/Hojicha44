"""Component and pin authority for the integrated Hojicha44 carriers."""
from dataclasses import dataclass

REVISION = "0.7.6"


@dataclass(frozen=True)
class Part:
    ref: str
    mpn: str
    footprint: str
    pins: dict
    offset: tuple
    angle: int = 0
    names: dict | None = None


R = "Resistor_SMD:R_0603_1608Metric"
C = "Capacitor_SMD:C_0603_1608Metric"
TP = "TestPoint:TestPoint_Pad_D1.0mm"
# Raytac MDBT50Q module-frame copper exclusions, applied on all four layers.
RADIO_EXCLUSIONS = ((-2.3, -3.95, -0.7, -2.75), (-6.2, -7.80, 6.2, -4.0))
# Raytac MDBT50Q-1MV2 rev L, pin assignment pp. 14–17.
# Low-frequency inputs preserve the radio limits and the legacy logical 4x6 layout.
DIRECT_PINS = (
    (56, 1, 4), (57, 1, 6), (58, 1, 7), (59, 1, 5), (60, 1, 3), (61, 1, 1),
    (43, 0, 21), (44, 0, 20), (45, 0, 23), (46, 0, 22), (47, 1, 0), (48, 0, 24),
    (36, 0, 14), (37, 0, 13), (38, 0, 16), (39, 0, 15), (41, 0, 17), (42, 0, 19),
    (24, 0, 8), (25, 1, 8), (27, 0, 11),
)
GPIO = {f"DIRECT{i:02d}": pin for i, pin in enumerate(DIRECT_PINS)}
GPIO.update({"ENC_A": (8, 1, 15), "ENC_B": (11, 0, 2), "ENC_SW": (54, 0, 10),
             "SDA": (16, 0, 27), "SCL": (19, 0, 26)})



def pins(*nets):
    return dict(enumerate(nets, 1))


PMIC_PINS = (
    "VOUT1 PVSS1 SW1 PVDD SW2 PVSS2 GPIO0 GPIO1 GPIO2 GPIO3 GPIO4 VDDIO "
    "SDA SCL SHPHLD VSET2 VSET1 NTC VBAT VSYS VBUS VBUSOUT CC1 CC2 LED0 "
    "LED1 LED2 LSIN1 LSOUT1 LSIN2 LSOUT2 VOUT2 AVSS"
).split()

GUARD_DIVIDER_OHM = (715_000, 64_900, 100_000)
GUARD_BYPASS_NF = 10
GUARD_SNUBBER_NF = 10
GUARD_DAMPING_OHM = 1.5

# Offsets in native KiCad coordinates from the former MCU anchor. A
# negative Y offset places a part farther north. Both ports face north.
PARTS = (
    Part("U1", "MDBT50Q-1MV2", "RF_Module:Raytac_MDBT50Q",
         {**{p: n for n, (p, _, _) in GPIO.items()}, 1: "GND", 2: "GND", 15: "GND",
          28: "VDD", 30: "VDD", 32: "VBUS_SENSE", 33: "GND", 34: "USB_DM",
          35: "USB_DP", 40: "RESET", 51: "SWDIO", 53: "SWDCLK", 55: "GND"},
         (0, 5), 180),
    Part("U2", "nPM1304-QEAA-R", "Package_DFN_QFN:VQFN-32-1EP_5x5mm_P0.5mm_EP3.5x3.5mm",
         pins("VDD", "GND", "BUCK_SW", "VSYS", None, "GND", None, None, None,
              None, None, "VDD", "SDA", "SCL", "SHPHLD", "GND", "VSET1", "NTC",
              "VBAT", "VSYS", "VBUS", "VBUS_SENSE", "CC1", "CC2", None,
              None, None, "GND", None, "GND", None, None, "GND"),
         (10, -11.5), names=pins(*PMIC_PINS)),
    Part("U3", "LTC4365ITS8#TRMPBF", "Package_TO_SOT_SMD:TSOT-23-8",
         pins("BAT_ON", "UV", "OV", "GND", "GUARD_EN", None, "VBAT", "GATE"),
         (10, 9.5), names=pins("VIN", "UV", "OV", "GND", "SHDN", "FAULT", "VOUT", "GATE")),
    Part("U4", "USBLC6-2P6", "Package_TO_SOT_SMD:SOT-666",
         pins("USB_DP", "GND", "USB_DM", "USB_DM", "VBUS", "USB_DP"), (-1, -4.75)),
    Part("J1", "USB4105-GF-A", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
         {"A1": "GND", "A4": "VBUS", "A5": "CC1", "A6": "USB_DP", "A7": "USB_DM",
          "A8": None, "A9": "VBUS", "A12": "GND", "B1": "GND", "B4": "VBUS",
          "B5": "CC2", "B6": "USB_DP", "B7": "USB_DM", "B8": None, "B9": "VBUS",
          "B12": "GND", "SH": "GND"}, (0, -11.0), 180),
    Part("J2", "SM04B-SRSS-TB(LF)(SN)", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
         {**pins("PACK_POS", "GND", "NTC", "GND"), "MP": None}, (10, 25.0)),
    Part("Q1", "DMN2056U-7", "Package_TO_SOT_SMD:SOT-23", pins("GATE", "SOURCES", "BAT_ON"), (10.0, 15.0)),
    Part("Q2", "DMN2056U-7", "Package_TO_SOT_SMD:SOT-23", pins("GATE", "SOURCES", "GUARDED"), (10, 19), 180),
    Part("F1", "0466.200NRHF", "Fuse:Fuse_1206_3216Metric", pins("PACK_POS", "FUSE_OUT"), (10, 4.8)),
    Part("DS1", "PMEG2010ER,115", "Diode_SMD:Nexperia_CFP3_SOD-123W", pins("GUARDED", "GND"), (10, 1.5), 90),
    Part("L1", "DFE201612E-2R2M=P2", "Inductor_SMD:L_Murata_DFE201610P", pins("BUCK_SW", "VDD"), (6.5, -6.5)),
    # The BAT clamp is a transient aid; its forward drop must be verified
    # at the actual pulse current. The fuse handles sustained faults.
    Part("R1", "RN73H1JTTD7153B25", R, pins("BAT_ON", "UV"), (6, 9)),
    Part("R2", "RN73H1JTTD6492B25", R, pins("UV", "OV"), (6, 10.7)),
    Part("R3", "RN73H1JTTD1003B25", R, pins("OV", "GND"), (6, 12.4)),
    Part("R4", "RC0603FR-07100KL", R, pins("BAT_ON", "GUARD_EN"), (10, 12.4)),
    # Allow for the regulator's -5% corner and ripple above both the
    # radio's 1.7 V minimum and the Kailh socket's 2.0 V minimum.
    Part("R5", "RC0603FR-07100KL", R, pins("VSET1", "GND"), (9.6, -7)),
    Part("R6", "RC0603FR-074K7L", R, pins("SDA", "VDD"), (6.6, -2.2)),
    Part("R7", "RC0603FR-074K7L", R, pins("SCL", "VDD"), (6.6, -0.4)),
    Part("R8", "RC0603FR-0768KL", R, pins("VDD", "ENC_A"), (-9, 16)),
    Part("R9", "RC0603FR-0768KL", R, pins("VDD", "ENC_B"), (-9, 18)),
    Part("R10", "RC0603FR-0768KL", R, pins("VDD", "ENC_SW"), (-9, 20)),
    # Isolate the charger and the guard's VOUT sense from a short negative
    # pulse at the FET drain. C2 adds hold-up during guard turn-off.
    Part("R11", "CRCW20103R30FKEFHP", "Resistor_SMD:R_2010_5025Metric", pins("GUARDED", "VBAT"), (10.0, 22.0)),
    # Dampen the conducting reversal ahead of the disconnect and the guard.
    Part("R12", "CRCW20101R50FKEFHP", "Integrated:R_2010_5025Metric_Back",
         pins("FUSE_OUT", "PACK_FUSED"), (0, 0)),
    Part("C1", "GRM188R61E105KA12D", C, pins("VBUS", "GND"), (9.5, -5.0)),
    Part("C2", "GRM188C81C475KE11D", "Integrated:C_0603_1608Metric_Back",
         pins("VBAT", "GND"), (11, -16)),
    Part("C3", "GRM188R61C106MA73D", C, pins("VSYS", "GND"), (13.7, -13.5), 90),
    Part("C4", "GRM188R61C106MA73D", C, pins("VSYS", "GND"), (13.7, -11.5)),
    Part("C5", "GRM188R61C106MA73D", C, pins("VDD", "GND"), (6.5, -9.0)),
    Part("C6", "GRM188R61A105KA61D", C, pins("VBUS_SENSE", "GND"), (13.7, -9.6)),
    Part("C7", "GRM188R71C104KA01D", C, pins("VDD", "GND"), (-7.2, -4)),
    Part("C8", "GRM188R61A225KE34D", C, pins("VDD", "GND"), (-7.2, -6)),
    Part("C10", "GRM188R71C104KA01D", C, pins("VDD", "GND"), (-9, -5.25)),
    # Local VDDIO bypass. Its underside routes are in generate.py.
    Part("C12", "GRM188R71C104KA01D", "Integrated:C_0603_1608Metric_Back",
         pins("VDD", "GND"), (0, 0)),
    # Provide a local displacement-current path across Q2 at turn-off.
    Part("C13", "GRM1885C1H103JA01J", "Integrated:C_0603_1608Metric_Back",
         pins("GUARDED", "SOURCES"), (0, 0)),
    # Clamp lead inductance at guard turn-off in either polarity.
    Part("DS2", "PESD5V0S1BA,115", "Diode_SMD:D_SOD-323", pins("BAT_ON", "GND"), (13, 15), 90),
    # Local charge storage slows BAT_ON ringing before the TVS conducts.
    Part("C11", "GRM1885C1H103JA01J", C, pins("BAT_ON", "GND"), (13, 15.5), 270),
    Part("DS3", "TPD2E2U06DCKR", "Package_TO_SOT_SMD:SOT-323_SC-70",
         pins("CC1", "CC2", "GND"), (5.7, -6.0)),
    Part("TP1", "SWDIO", TP, pins("SWDIO"), (-7.4, 7.5)),
    Part("TP2", "SWDCLK", TP, pins("SWDCLK"), (-7.4, 9.5)),
    Part("TP3", "GND", TP, pins("GND"), (-7.4, 11.5)),
    Part("TP4", "VDD", TP, pins("VDD"), (-7.4, 5.5)),
    Part("TP5", "RESET", TP, pins("RESET"), (-7.4, 3.5)),
    Part("TP6", "VBAT", TP, pins("VBAT"), (10, -1.2)),
    Part("TP7", "SHPHLD", TP, pins("SHPHLD"), (10, 0.4)),
    Part("TP8", "VSYS", TP, pins("VSYS"), (10, -17.5)),
)
