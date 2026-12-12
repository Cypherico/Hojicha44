#!/usr/bin/env python3
"""Generate and verify the held Hojicha44 Raytac/nPM1304 schematics."""
import argparse
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
import csv

import gen_schematic as legacy
from gen_npm1304_reverse_protection import COMPARATOR, CMP_LIB, comparator_symbol

PCB = Path(__file__).resolve().parents[1]
OUTPUT = PCB / "schematics" / "npm1304-integrated"
PROTECT = PCB / "circuits/npm1304/npm1304-reverse-protection.kicad_sch"
CHIP_LIB = "HojichaIntegrated"
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
RN0402 = "Resistor_SMD:R_Array_Convex_2x0402"
SH = "Connector_JST:JST_SH_"
USB = "USB_C_Receptacle_USB2.0_16P"
RAYTAC = "MDBT50Q-1MV2"
SWD = "Conn_ARM_SWD_TagConnect_TC2030"
PMIC = "nPM1304-QEAA"
ESD = "TPD4E05U06"
PWR_SW = "CL-SB-22B-02T"

RAY_PINS = (
    "GND GND P1.10 P1.11 P1.12 P1.13 P1.14 P1.15 P0.03 P0.29 P0.02 P0.31 P0.28 P0.30 "
    "GND P0.27 XL1 XL2 P0.26 P0.04 P0.05 P0.06 P0.07 P0.08 P1.08 P1.09 P0.11 VDD P0.12 "
    "VDDH DCCH VBUS GND D- D+ P0.14 P0.13 P0.16 P0.15 P0.18 P0.17 P0.19 P0.21 P0.20 "
    "P0.23 P0.22 P1.00 P0.24 P0.25 P1.02 SWDIO NFC1 SWDCLK NFC2 GND "
    "P1.04 P1.06 P1.07 P1.05 P1.03 P1.01"
).split()
GPIO = {
    "ROW0":"P0.22", "ROW1":"P0.24", "ROW2":"P1.00", "ROW3":"P0.11",
    "COL0":"P1.04", "COL1":"P1.06", "COL2":"P0.17", "COL3":"P0.20",
    "COL4":"P1.11", "COL5":"P1.13",
    "ENC_A":"P1.15", "ENC_B":"P0.02", "ENC_SW":"P0.13",
    "DEBUG_TX":"P0.06", "DEBUG_RX":"P0.08", "SCL":"P0.19", "SDA":"P0.16",
    "PMIC_IRQ":"P0.21", "RESET_N":"P0.18",
}
PMIC_PINS = (
    "VOUT1 PVSS1 SW1 PVDD SW2 PVSS2 GPIO0 GPIO1 GPIO2 GPIO3 GPIO4 VDDIO SDA SCL SHPHLD "
    "VSET2 VSET1 NTC VBAT VSYS VBUS VBUSOUT CC1 CC2 LED0 LED1 LED2 LSIN1 LSOUT1 LSIN2 LSOUT2 "
    "VOUT2 AVSS"
).split()
PMIC_NETS = (
    "VDD_2V2 PGND1 BUCK_SW VSYS - GND - PMIC_IRQ - - - VDD_2V2 SDA SCL SHPHLD "
    "GND VSET1 NTC VBAT VSYS USB_VBUS PMIC_VBUSOUT CC1 CC2 - - - GND GND GND GND VSYS GND"
).split()

STOCK = {
    "R":"Device", "R_Pack02":"Device", "C":"Device", "L":"Device",
    "Crystal":"Device", "Thermistor_NTC":"Device",
    "NetTie_2":"Device", "SW_Push":"Switch", "1N4001":"Diode", "D_Schottky":"Device",
    "Q_PMOS_GSD":"Transistor_FET", "Q_NMOS_GSD":"Transistor_FET",
    "RotaryEncoder_Switch":"Device", "PWR_FLAG":"power", "AudioJack4":"Connector_Audio",
    "Conn_01x02_Socket":"Connector", "Conn_01x05_Socket":"Connector",
    USB:"Connector", SWD:"Connector", RAYTAC:"RF_Module",
}


def numbered(names):
    return dict(zip(map(str, range(1, len(names) + 1)), names))


class Design(legacy.Sch):
    def __init__(self, title):
        super().__init__(title)
        self.expected = {}
        self.custom = {}
        self.angles = {}

    def load(self, name, block, lib):
        lib_id = f"{lib}:{name}"
        legacy.LIB_IDS[name] = lib_id
        self.lib[name] = block.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
        self.offs[name] = legacy.pin_offsets(block)
        self.pins[name] = list(self.offs[name])
        self.angles[name] = {num: int(angle) for angle, num in re.findall(
            r'\(pin\s+\S+\s+line\s+\(at\s+[-\d.]+\s+[-\d.]+\s+(\d+)\)'
            r'.*?\(number\s+"([^"]+)"', block, re.S)}

    def stock(self, name):
        if name not in self.lib:
            library = STOCK[name]
            block = legacy.get_symbol(f"{library}.kicad_sym", name)
            if name == "PWR_FLAG":
                block = legacy.graft_unit1(block, name, 1)
            self.load(name, block, library)

    def box(self, name, names, power_inputs=(), outputs=()):
        """Build a numbered symbol from the manufacturer's pin table."""
        half = (len(names) + 1) // 2
        width = 15.24
        height = 2.54 * (half - 1)
        pins = []
        for idx, label in enumerate(names):
            left = idx < half
            x, angle = (-width, 0) if left else (width, 180)
            y = -2.54 * (idx if left else idx - half)
            kind = "power_in" if label in power_inputs else "power_out" if label in outputs else "passive"
            if label == "-":
                label, kind = "NC", "no_connect"
            pins.append(f'(pin {kind} line (at {x} {y} {angle}) (length 2.54)'
                        f' (name "{label}" (effects (font (size 1 1))))'
                        f' (number "{idx + 1}" (effects (font (size 1 1)))))')
        block = f'''(symbol "{name}"
          (property "Reference" "U" (at 0 0 0) (effects (font (size 1.27 1.27))))
          (property "Value" "{name}" (at 0 0 0) (effects (font (size 1.27 1.27))))
          (symbol "{name}_0_1" (rectangle (start -12.7 2.54) (end 12.7 {-height - 2.54})
            (stroke (width 0.254) (type default)) (fill (type background))))
          (symbol "{name}_1_1" {" ".join(pins)}))'''
        self.custom[name] = block
        self.load(name, block, CHIP_LIB)

    def part(self, ref, sym, value, fp, nets, x, y, mpn=None):
        if sym not in self.lib:
            self.stock(sym)
        pins = self.pins[sym]
        nets = nets if isinstance(nets, dict) else numbered(nets)
        assert set(pins) == set(nets), (ref, pins, nets)
        self.place(sym, ref, value, fp, x, y, props_at=y - 11.43, mpn=mpn or value)
        placed_tips = {}
        for pin, net in nets.items():
            px, py = self.tip(sym, x, y, pin)
            self.expected[ref, pin] = None if net in (None, "-") else net
            if (px, py) in placed_tips:
                assert placed_tips[px, py] == net, (ref, pin, net)
                continue
            placed_tips[px, py] = net
            if not net or net == "-":
                self.no_connect(px, py)
                self.expected[ref, pin] = None
                continue
            dx, dy = {0: (-19.05, 0), 180: (7.62, 0),
                      90: (0, 5.08), 270: (0, -5.08)}[self.angles[sym][pin]]
            if sym == RAYTAC and pin in ("28", "30", "32"):
                dy = {"28": -7.62, "30": -12.7, "32": -17.78}[pin]
            if sym == "R_Pack02" and pin in ("2", "3"):
                dy *= 2
            self.wire(px, py, px + dx, py + dy)
            self.label(net, px + dx, py + dy)
            self.expected[ref, pin] = net

    def resistor(self, ref, val, a, b, x, y, code=None):
        self.part(ref, "R", val, R0603, (a,b), x,y, f"RC0603FR-07{code or val.upper()}L")

    def capacitor(self, ref, val, a, b, x, y, mpn, fp=C0603):
        self.part(ref, "C", val, fp, (a,b), x,y, mpn)


def exported(path, scratch):
    xml = scratch / (path.stem + ".xml")
    subprocess.run([legacy.KICAD_CLI, "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", str(xml), str(path)], check=True, capture_output=True, text=True)
    root = ET.parse(xml)
    pins = {(n.get("ref"), n.get("pin")): net.get("name").lstrip("/")
            for net in root.findall("./nets/net") if not net.get("name").startswith("unconnected-")
            for n in net}
    return root, pins


def protector(s, root, pins):
    # Import the actual standalone schematic's component values and pin nets.
    # J1/J2/R1 are the harness. J3/J4 and flags are interface fixtures.
    s.load(COMPARATOR, comparator_symbol(), CMP_LIB)
    positions = [
        ("Q1", 63.5, 218.44), ("Q3", 127, 218.44), ("Q2", 190.5, 218.44),
        ("U1", 81.28, 256.54), ("Q4", 172.72, 254),
        ("D1", 236.22, 254), ("D2", 288.29, 254),
    ]
    positions += [(f"R{i}", 30.48 + 43.18 * (i - 2), 302.26) for i in range(2, 13)]
    positions += [(f"C{i}", 30.48 + 50.8 * (i - 1), 345.44) for i in range(1, 4)]
    components = {part.get("ref"): part for part in root.findall("./components/comp")}
    selected = set(components) - {"J1", "J2", "J3", "J4", "R1"}
    assert selected == {ref for ref, _, _ in positions}, selected
    for ref, x, y in positions:
        comp = components[ref]
        name = comp.find("libsource").get("part")
        nets = {pin: net for (part, pin), net in pins.items() if part == ref}
        mpn = comp.findtext("fields/field[@name='MPN']")
        s.part(ref, name, comp.findtext("value"), comp.findtext("footprint", ""), nets, x, y, mpn)


def matrix(s):
    s.stock("SW_Push")
    s.stock("D_Schottky")
    for col in range(6):
        x = 309.88 + 48.26 * col
        for row in range(4 if col < 3 else 3):
            y = 69.85 + 25.4 * row + 3.81 * (col % 2)
            index = row * 6 + col + 1
            switch, diode = f"SW{index}", f"D{index+100}"
            column, row_net = f"COL{col}", f"ROW{row}"
            diode_x = x + 17.78
            s.place("SW_Push", switch, f"K{index:02d}", "Hojicha44:SW_Hotswap_Kailh_Choc_V1_1.00u",
                    x, y, props_at=y - 5.08, mpn="Kailh PG1350")
            s.place("D_Schottky", diode, "BAS70H,115", "Diode_SMD:D_SOD-123F",
                    diode_x, y, rot=180, props_at=y - 5.08, mpn="BAS70H,115")
            start_x, _ = s.tip("SW_Push", x, y, "1")
            switch_out, _ = s.tip("SW_Push", x, y, "2")
            anode = diode_x - s.offs["D_Schottky"]["2"][0]
            cathode = diode_x - s.offs["D_Schottky"]["1"][0]
            s.wire(start_x - 10.16, y, start_x, y)
            s.label(column, start_x - 10.16, y)
            s.wire(switch_out, y, anode, y)
            s.label(f"K{index}_A", switch_out, y + 5.08)
            s.wire(switch_out, y, switch_out, y + 5.08)
            s.wire(cathode, y, cathode + 6.35, y)
            s.label(row_net, cathode + 6.35, y)
            s.expected[switch, "1"] = column
            s.expected[switch, "2"] = s.expected[diode, "2"] = f"K{index}_A"
            s.expected[diode, "1"] = row_net


def build(side, root, pins):
    s = Design(f"Hojicha44-{side}-Integrated")
    s.text(f"HOJICHA44  {side.upper()}   |   INTEGRATED POWER AND CONTROLLER", 17.78, 17.78, 3)
    s.text("Engineering schematic   |   fabrication and live battery hold", 17.78, 25.4, 1.7)
    s.text("RAYTAC CONTROLLER AND USB DEVICE", 17.78, 41.91, 2)
    s.stock(RAYTAC)
    ray_nets = {p: next((net for net, signal in GPIO.items() if signal == name), None)
                for p, name in numbered(RAY_PINS).items()}
    domains = {"GND":"GND","VDD":"VDD_2V2","VDDH":"VDD_2V2","VBUS":"USB_PHY_VBUS",
               "D-":"NRF_DM","D+":"NRF_DP","XL1":"XL1","XL2":"XL2","SWDIO":"SWDIO","SWDCLK":"SWDCLK"}
    ray_nets.update({p: domains[name] for p,name in numbered(RAY_PINS).items() if name in domains})
    s.part("U101", RAYTAC, RAYTAC, "RF_Module:Raytac_MDBT50Q",
           ray_nets, 100.33, 116.84)
    s.stock(USB)
    usb_assignment = {"A1":"GND","A4":"USB_VBUS","A5":"CC1","B5":"CC2",
                      "A6":"USB_DP","B6":"USB_DP","A7":"USB_DM","B7":"USB_DM",
                      "SH":"GND","A8":None,"B8":None,"A9":"USB_VBUS","B4":"USB_VBUS","B9":"USB_VBUS","A12":"GND","B1":"GND","B12":"GND"}
    s.part("J101", USB, "USB4805-03-A", "HojichaIntegrated:USB4805-03-A",
           usb_assignment, 190.5, 68.58)
    s.box(ESD, "D1+ D1- GND D2+ D2- - - GND - -".split())
    s.part("U103", ESD, "TPD4E05U06DQAR", "Package_SON:USON-10_2.5x1.0mm_P0.5mm",
           ("USB_DP","USB_DM","GND","CC1","CC2",None,None,"GND",None,None), 269.24, 60.96)
    s.resistor("R101","27R","USB_DP","NRF_DP",200.66,118.11,"27R")
    s.resistor("R102","27R","USB_DM","NRF_DM",251.46,111.76,"27R")
    s.part("D123","1N4001","PESD6V3S1UL","Diode_SMD:D_SOD-882",("USB_VBUS","GND"),248.92,147.32)
    s.part("Y101","Crystal","32.768 kHz, 7 pF","Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
           ("XL1","XL2"),58.42,171.45,"FC-135 32.7680KA-AG0")
    s.capacitor("C101","10p","XL1","GND",121.92,171.45,"GRM1555C1H100JA01D",C0402)
    s.capacitor("C102","10p","XL2","GND",147.32,167.64,"GRM1555C1H100JA01D",C0402)
    s.capacitor("C103","10u","VDD_2V2","GND",190.5,167.64,"GRM188R61C106MA73D")

    s.text("USB PHY POWER AND OVERVOLTAGE LOCKOUT", 616.0, 41.91, 2)
    s.box("TPS259631", ("GND","DVDT","EN","IN","OUT","FLT","ILM","OVLO","EP"),
          ("GND","IN"), ("OUT",))
    s.part("U104","TPS259631","TPS259631DDAR","Package_SO:TI_SO-PowerPAD-8_ThermalVias",
           ("GND","USB_SLEW","USB_UV","USB_VBUS","USB_PHY_VBUS",None,
            "USB_ILM","USB_OV","GND"), 674.37,60.96)
    for ref, value, high, low, x, y, mpn in (
        ("R108","28.7k","USB_VBUS","USB_UV",627.38,111.76,"RT0603BRD0728K7L"),
        ("R109","6.04k","USB_UV","USB_OV",670.56,111.76,"RT0603BRD076K04L"),
        ("R110","9.31k","USB_OV","GND",713.74,111.76,"RT0603BRD079K31L"),
        ("R111","7.87k","USB_ILM","GND",756.92,111.76,"RC0603FR-077K87L"),
        ("R112","100k","USB_PHY_VBUS","GND",627.38,152.4,"RC0603FR-07100KL"),
    ):
        s.part(ref,"R",value,R0603,(high,low),x,y,mpn)
    s.capacitor("C111","3.3n","USB_SLEW","GND",670.56,152.4,"GRM188R71H332KA01D")
    s.capacitor("C112","2.2u","USB_PHY_VBUS","GND",713.74,152.4,"GRM188R71A225KE15D")
    s.capacitor("C113","100n","USB_VBUS","GND",756.92,152.4,"GRM188R71E104KA01D")

    s.text("KEY MATRIX   |   4 ROWS, 6 COLUMNS, 21 SWITCHES, COL2ROW", 294.64, 41.91, 2)
    matrix(s)
    s.text("BATTERY INPUT AND VERIFIED REVERSE PROTECTION", 17.78, 191.77, 2)
    protector(s, root, pins)
    s.part("J102","Conn_01x05_Socket","Protected pack harness",
           SH+"BM05B-SRSS-TB_1x05-1MP_P1.00mm_Vertical",
           ("PACK","NTC","PILOT_HARNESS","GND","GND"), 259.08, 215.9,"BM05B-SRSS-TB")
    # Pin 1/5 are power, 2/4 are the isolated sensor, 3 is the pilot.
    # Position 1 connects the pilot (1–2). Position 2 clamps GATE to
    # COMMON (5–6), switching off Q2/Q3 without breaking the current path.
    s.box(PWR_SW, ("ON_A","COM_A","OFF_A","ON_B","COM_B","OFF_B"))
    s.part("SW101",PWR_SW,PWR_SW,"HojichaIntegrated:CL-SB-22B-02T",
           ("PILOT_HARNESS","PILOT",None,None,"GATE","COMMON"), 351.79, 215.9)
    s.text("OFF opens pilot and clamps the Q2/Q3 gates to their sources.", 284.48, 232.41, 1.5)
    s.text("USB can still power the board. Pack is isolated electronically.", 284.48, 237.49, 1.5)

    s.text("nPM1304   |   ACTIVE BUCK 1, 2.2 V", 426.72, 191.77, 2)
    s.box(PMIC,PMIC_PINS,
          ("PVDD","PVSS1","PVSS2","VDDIO","VBAT","VBUS","AVSS","LSIN1","LSIN2"),
          ("VSYS","VBUSOUT","SW1","SW2","VOUT1"))
    s.part("U102",PMIC,"nPM1304-QEAA-R","Package_DFN_QFN:VQFN-32-1EP_5x5mm_P0.5mm_EP3.5x3.5mm",
           PMIC_NETS, 486.41,215.9)
    s.part("L101","L","2.2u","HojichaIntegrated:CIGT201610EH2R2MNE",("BUCK_SW","VDD_2V2"),
           556.26,215.9,"CIGT201610EH2R2MNE")
    s.part("NT101","NetTie_2","Net tie","NetTie:NetTie-2_SMD_Pad0.5mm",
           ("PGND1","GND"),556.26,246.38)
    for i, (val,a,b,mpn) in enumerate((
        ("1u","USB_VBUS","GND","GRM188R71E105KA12D"),
        ("1u","PMIC_VBUSOUT","GND","GRM188R71C105KA12D"),
        ("2.2u","VBAT","GND","GRM188R71A225KE15D"),
        ("10u","VSYS","GND","GRM188R61C106MA73D"),
        ("10u","VSYS","PGND1","GRM188R61C106MA73D"),
        ("10u","VDD_2V2","PGND1","GRM188R61C106MA73D"),
        ("100n","VDD_2V2","GND","GRM188R71C104KA01D"),
    )):
        s.capacitor(f"C{i+104}",val,a,b, 434.34+38.1*(i%4), 292.1+43.18*(i//4),mpn)
    s.resistor("R103","100k","VSET1","GND",556.26,335.28,"100K")
    s.part("RN104","R_Pack02","2 x 4.7k",RN0402,
           ("SDA","SCL","VDD_2V2","VDD_2V2"), 251.46,345.44,"EXB-24V472JX")

    s.text("ENCODER, PROGRAMMING AND SERVICE", 17.78, 378.46, 2)
    s.part("ENC101","RotaryEncoder_Switch","E33-VT6C2-M45T","Hojicha44:RotaryEncoder_Elma_E33-VT6C2-M45T",
           {"A":"ENC_A","B":"ENC_B","C":"GND","S1":"ENC_SW","S2":"GND"}, 46.99, 402.59)
    s.part("RN107","R_Pack02","2 x 68k",RN0402,
           ("ENC_A","ENC_B","VDD_2V2","VDD_2V2"), 416.56,402.59,"EXB-24V683JX")
    s.part("J103",SWD,"TC2030-IDC-NL","Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical",
           ("VDD_2V2","SWDIO","RESET_N","SWDCLK","GND",None), 129.54, 402.59)
    s.part("J104","AudioJack4","PJ-320A debug only","Hojicha44:TRRS-PJ-320A",
           {"T":"DEBUG_TX" if side=="Left" else "DEBUG_RX",
            "R1":"DEBUG_RX" if side=="Left" else "DEBUG_TX", "R2":None,"S":"GND"},
           210.82,402.59)
    s.part("SW102","SW_Push","MCU reset","Button_Switch_SMD:SW_SPST_TL3342",("RESET_N","GND"),
           299.72,402.59,"TL3342F160QG")
    s.part("SW103","SW_Push","PMIC wake","Button_Switch_SMD:SW_SPST_TL3342",("SHPHLD","GND"),
           369.57,402.59,"TL3342F160QG")
    for i, net in enumerate(("GND","PGND1","SUPPLY","VBAT","USB_VBUS")):
        s.part(f"#FLG{101+i}","PWR_FLAG","PWR_FLAG","",(net,), 38.1+i*73.66,444.5)
    return s


def harness():
    s = Design("Hojicha44-LP272247-Pack-Harness")
    s.text("LP272247 FACTORY TWO-WIRE PACK   |   FIVE-POSITION ADAPTER", 25.4,25.4, 3)
    s.part("J201","Conn_01x02_Socket","LP272247 mating header",
           "Connector_JST:JST_ACH_BM02B-ACHSS-GAN-ETF_1x02-1MP_P1.20mm_Vertical",("PACK_POS","PACK_NEG"),
           60.96,68.58,"BM02B-ACHSS-GAN-ETF")
    s.resistor("R1","100k","PACK_NEG","PILOT",124.46,68.58,"100K")
    s.part("TH201","Thermistor_NTC","10k 3380K insulated pouch sensor",
           "HojichaIntegrated:ThermistorWire_2",("TEMP_A","TEMP_B"),185.42,68.58,"NXRT15XH103FA1B030")
    s.part("J202","Conn_01x05_Socket","Mate to carrier J102",
           "HojichaIntegrated:BatteryHarnessWire_5",("PACK_POS","TEMP_A","PILOT","TEMP_B","PACK_NEG"),269.24,68.58,"SHR-05V-S-B")
    s.text("R1 is at the pack end after PCM. Verify J201 polarity on the ordered pack.",25.4,102.87,1.6)
    s.text("Insulate both sensor leads and bond the sensor to the pouch. TEMP_B is independent of PACK_NEG in this adapter.",25.4,110.49,1.6)
    return s


def write(s, out):
    out.mkdir(parents=True,exist_ok=True)
    path = out / (s.project + ".kicad_sch")
    rendered = (legacy.render(s).replace('(paper "A2")', '(paper "A1")')
                .replace('(rev "0.0")', '(rev "Integration 1")'))
    # A verification run must keep the identities used by the linked PCBs.
    uuid = re.compile(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b")
    if not path.exists() or uuid.sub('', path.read_text()) != uuid.sub('', rendered):
        path.write_text(rendered)
    project = path.with_suffix(".kicad_pro")
    if not project.exists():
        project.write_text("{}\n")
    return path


def verify(s,path,scratch):
    netlist, actual = exported(path,scratch)
    expected = {pin: net for pin,net in s.expected.items()
                if net is not None and not pin[0].startswith("#")}
    noted = {pin: net for pin, net in actual.items() if not pin[0].startswith("#")}
    if expected != noted:
        diff = {p: (expected.get(p), noted.get(p)) for p in expected.keys()|noted.keys()
                if expected.get(p) != noted.get(p)}
        raise ValueError(f"{path.name}: netlist mismatch: {diff}")
    raytac = netlist.find(f"./libparts/libpart[@part='{RAYTAC}']/pins")
    if raytac is not None:
        aliases = {"P0.00": "XL1", "P0.01": "XL2", "P0.09": "NFC1", "P0.10": "NFC2"}
        stock_pins = {pin.get("num"): aliases.get(pin.get("name"), pin.get("name"))
                      for pin in raytac}
        if stock_pins != numbered(RAY_PINS):
            raise ValueError(f"{path.name}: Raytac symbol differs from the module pin table")
    report = scratch / (path.stem+".erc.rpt")
    result = subprocess.run([legacy.KICAD_CLI,"sch","erc","--exit-code-violations","-o",str(report),str(path)],
                            capture_output=True,text=True)
    if result.returncode:
        raise RuntimeError(report.read_text() if report.exists() else result.stderr)
    with path.with_suffix(".bom.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("Reference", "Value", "MPN", "Footprint"))
        for part in netlist.findall("./components/comp"):
            writer.writerow((part.get("ref"), part.findtext("value"),
                             part.findtext("fields/field[@name='MPN']", ""),
                             part.findtext("footprint", "")))
    print(f"{path.stem}: {len(expected)} connected pins, {len(set(expected.values()))} nets, zero ERC violations")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args=parser.parse_args()
    out=OUTPUT
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="hojicha-integrated-") as tmp:
        scratch=Path(tmp)
        root,pins=exported(PROTECT,scratch)
        designs=[build(side,root,pins) for side in ("Left","Right")] + [harness()]
        paths=[write(s,out) for s in designs]
        symbols=designs[0].custom.values()
        (out/"HojichaIntegrated.kicad_sym").write_text(
            '(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n'
            +'\n'.join(symbols)+'\n)\n')
        shutil.copyfile(PROTECT.with_suffix(".kicad_sym"),out/"BatteryProtection.kicad_sym")
        (out/"sym-lib-table").write_text(
            '(sym_lib_table (version 7)\n'
            +f' (lib (name "{CHIP_LIB}") (type "KiCad") (uri "${{KIPRJMOD}}/HojichaIntegrated.kicad_sym") (options "") (descr ""))\n'
            +f' (lib (name "{CMP_LIB}") (type "KiCad") (uri "${{KIPRJMOD}}/BatteryProtection.kicad_sym") (options "") (descr ""))\n)\n')
        (out/"fp-lib-table").write_text(
            '(fp_lib_table (version 7) (lib (name "Hojicha44") (type "KiCad")'
            ' (uri "${KIPRJMOD}/../../kicad/Hojicha44.pretty") (options "") (descr ""))'
            ' (lib (name "HojichaIntegrated") (type "KiCad")'
            ' (uri "${KIPRJMOD}/HojichaIntegrated.pretty") (options "") (descr "")))\n')
        if args.verify:
            for s,path in zip(designs,paths):
                verify(s,path,scratch)


if __name__=="__main__":
    main()
