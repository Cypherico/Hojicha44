#!/usr/bin/env python3
"""Hojicha44 versioned release builder — roadmap Phase 7/12 evidence gate.

Exports Gerbers/drill/pos/bom per half with explicit layers (default export
dumps 21 junk layers), copies the gitignored ERC/DRC reports into the
versioned tree, and writes MANIFEST.txt (spec version, git commit, tool
versions, router rev, sha256 per file, gate status).

  python3 hardware/pcb/make_release.py            # writes hardware/pcb/releases/vX.Y.Z/
  python3 hardware/pcb/make_release.py --check    # verify only, no kicad-cli runs

Outputs stay tracked under hardware/pcb/releases/ (NOT gitignored — only
layout/generated/, *-erc.rpt, *-drc.rpt, pcb/kicad/export/, out/ are).
out/release/ remains scratch.
"""
import argparse
import csv
import json
import hashlib
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "pcb", "generators"))
import frame
SPEC = os.path.join(REPO, "spec", "electronics.yaml")
PCB_DIR = os.path.join(REPO, "pcb", "kicad")
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts"
BOM_FIELDS = "Reference,Value,Footprint,MPN,Datasheet,QUANTITY"
SMT_DIODE_MPN = "1N4148W-7-F"
SMT_DIODE_DATASHEET = "https://www.diodes.com/datasheet/download/1N4148W.pdf"

KICAD_CLI = (
    shutil.which("kicad-cli")
    or "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
)


def spec_version():
    s = open(SPEC).read()
    m = re.search(r"^version:\s*(\d+\.\d+\.\d+)", s, re.M)
    assert m, "spec missing version MAJOR.MINOR.PATCH"
    return m.group(1)


def board_commit():
    """Return the commit that identifies the current board inputs."""
    root = os.path.dirname(REPO)
    paths = (
        "pcb/kicad", "pcb/generators", "pcb/stock", "spec/electronics.yaml",
        "layout/generated/v2/points/points.yaml",
        "layout/generated/v2/outlines/board.dxf",
    )
    excluded = ("pcb/generators/audit_silk.py", "pcb/generators/check_board.py",
                "pcb/generators/check_netlist.py")

    def history(prefix):
        return subprocess.check_output(
            ["git", "log", "-2", "--format=%H", "--",
             *(prefix + path for path in paths),
             *(":(exclude)" + prefix + path for path in excluded)],
            cwd=root, text=True,
        ).splitlines()

    commits = history("hardware/")
    if not commits:
        return next(iter(history("")), "unknown")

    def fingerprint(commit):
        tree = subprocess.check_output(
            ["git", "ls-tree", "-r", commit, "--", *("hardware/" + path for path in paths)],
            cwd=root,
        )
        excluded_paths = {("hardware/" + path).encode() for path in excluded}
        inputs = b"".join(line for line in tree.splitlines(keepends=True)
                          if line.rstrip(b"\n").split(b"\t", 1)[1] not in excluded_paths)
        return hashlib.sha256(inputs).hexdigest()

    # The move and the editorial spec cleanup preserved the fabrication
    # inputs. Keep the v0.5.4 stamp only for those exact trees, in sequence.
    migration = "38c95941db9c7a845aca10a7af64ec0bccb36429d705ed43fabc2a1ea7e81590"
    documentation = "cb1b2d0eacd5992f9e3ce8518be213d493a0b2a8f025a9ab8aa1a6e9b9793a43"
    snapshots = [migration] if len(commits) == 1 else [documentation, migration]
    if all(fingerprint(commit) == expected for commit, expected in zip(commits, snapshots)):
        return "3f83c4c98c2580dde804fd0a837b95bbc5afdbcd"
    return commits[0]


def git_info():
    def run(*a):
        r = subprocess.run(a, capture_output=True, text=True, cwd=REPO)
        return r.stdout.strip() if r.returncode == 0 else "unknown"
    return run("git", "rev-parse", "HEAD"), run("git", "describe", "--tags", "--always", "--dirty")


def tool_versions():
    r = subprocess.run([KICAD_CLI, "version"], capture_output=True, text=True)
    cli = (r.stdout + r.stderr).strip().splitlines()
    cli = cli[0] if cli else "unknown"
    sys.path.insert(0, os.path.join(REPO, "pcb", "generators"))
    import gen_route
    return cli, f"r{gen_route.ROUTER_VERSION}"


def choc_drill_findings(half, drill):
    from check_board import dxf_polylines, frame_residuals, parse_drill

    hits = parse_drill(drill)
    plate = os.path.join(REPO, "plate", f"Hojicha44-{half}-plate.dxf")
    findings, _, _ = frame_residuals(hits.get(3.45, []),
                                     hits.get(3.05, []), dxf_polylines(plate))
    return findings


def smt_placements_match(half, rows):
    return (
        {r.get("Ref") for r in rows} == {f"D_{half[0]}{i:02d}" for i in range(21)}
        and len(rows) == 21
        and all(r.get("Package") == "D_SOD-123" and r.get("Side") == "bottom" for r in rows)
    )


def encoder_for_release():
    version = tuple(map(int, spec_version().split(".")))
    if version >= (0, 6, 4):
        return "elma"
    if version == (0, 6, 3):
        return "alps"
    return None


def component_drill_findings(half, drills, *, encoder=None):
    """Check plated component holes and routing slots in the fabrication files."""
    from check_board import case_ports, committed_pads

    x, y = case_ports()[half]["trrs"]
    facing = 1 if half == "Left" else -1
    slots, encoder_lugs, encoder_pins, pegs, bad = [], [], [], [], []
    encoder_drill = 1.00 if encoder == "elma" else 1.05
    lug_drill = 1.60 if encoder == "elma" else 1.55
    for drill in drills:
        diameter = plating = None
        tools = {}
        expected = (drill.endswith("-PTH.drl") if len(drills) == 2 else None)
        with open(drill) as file:
            for line in map(str.strip, file):
                if "AperFunction,NonPlated" in line:
                    plating = False
                elif "AperFunction,Plated" in line:
                    plating = True
                if match := re.fullmatch(r"(T\d+)C([\d.]+)", line):
                    if expected is not None and plating != expected:
                        bad.append(f"{os.path.basename(drill)}: wrong plating for {match[1]}")
                    tools[match[1]] = float(match[2]), plating
                elif line in tools:
                    diameter, plating = tools[line]
                elif diameter in (0.90, lug_drill) and plating and "G85" in line:
                    coords = re.findall(r"X([-\d.]+)Y([-\d.]+)", line)
                    if len(coords) == 2:
                        targets = slots if diameter == 0.90 else encoder_lugs
                        targets.append(tuple(tuple(map(float, xy)) for xy in coords))
                elif diameter == encoder_drill and plating:
                    if match := re.fullmatch(r"X([-\d.]+)Y([-\d.]+)", line):
                        encoder_pins.append(tuple(map(float, match.groups())))
                elif diameter == 1.20 and plating is False:
                    if match := re.fullmatch(r"X([-\d.]+)Y([-\d.]+)", line):
                        pegs.append(tuple(map(float, match.groups())))

    for setback in (3.6, 10.6):
        point = (x - facing * setback, y)
        if not any(math.dist(point, p) <= 0.01 for p in pegs):
            bad.append(f"PJ-320A 1.20 NPTH peg missing at {point}")
    for setback, side in ((5.2, -1), (8.2, -1), (12.2, -1), (13.2, 1)):
        point = (x - facing * setback, y + facing * side * 2.4)
        if not any(
            abs(a[1] - b[1]) <= 0.01 and abs(math.dist(a, b) - 0.90) <= 0.01
            and math.dist(point, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) <= 0.01
            for a, b in slots
        ):
            bad.append(f"PJ-320A 0.90 × 1.80 plated axial slot missing at {point}")
    board = os.path.join(PCB_DIR, f"Hojicha44-{half}.kicad_pcb")
    controller = [p for p in committed_pads(board) if p[0] == f"U_{half[0]}1"]
    if len(controller) != 24:
        bad.append(f"expected 24 controller pads, found {len(controller)}")
    for _, pin, x, y, *_ in controller:
        # KiCad's Excellon exporter reverses the board file's Y coordinate.
        if not any(abs(a[0] - b[0]) <= 0.01 and abs(math.dist(a, b) - 0.40) <= 0.01
                   and math.dist((x, -y), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) <= 0.01
                   for a, b in slots):
            bad.append(f"controller pin {pin}: 0.90 × 1.30 plated slot missing")
    if encoder:
        from gen_pcb import load_points

        anchor = "encoder" if half == "Left" else "mirror_encoder"
        ex, ey, _ = load_points()[anchor]
        if encoder == "elma":
            lug_offsets = ((-5.35, 0), (5.35, 0))
            span, fixed_axis = 1.00, 0
            pin_offsets = [(x, -6.85) for x in (-5.08, -2.54, 0, 2.54, 5.08)]
        else:
            lug_offsets = ((0, -5.475), (0, 5.475))
            span, fixed_axis = 1.10, 1
            pin_offsets = ((-7.5, -2.5), (-7.5, 0), (-7.5, 2.5), (7, -2.5), (7, 2.5))
        for dx, dy in lug_offsets:
            point = (ex + dx, ey + dy)
            if not any(abs(a[fixed_axis] - b[fixed_axis]) <= 0.01
                       and abs(math.dist(a, b) - span) <= 0.01
                       and math.dist(point, ((a[0] + b[0]) / 2,
                                             (a[1] + b[1]) / 2)) <= 0.01
                       for a, b in encoder_lugs):
                bad.append(f"encoder {lug_drill:.2f} × {lug_drill + span:.2f} plated slot missing at {point}")
        for dx, dy in pin_offsets:
            if not any(math.dist((ex + dx, ey + dy), point) <= 0.01
                       for point in encoder_pins):
                bad.append(f"encoder Ø{encoder_drill:.2f} plated drill missing at {(ex + dx, ey + dy)}")
    return bad


def normalize_job(path, version):
    """Publish the release revision and remove KiCad's placeholder values."""
    with open(path) as f:
        job = json.load(f)
    specs = job["GeneralSpecs"]
    specs["ProjectId"]["Revision"] = version
    specs["Finish"] = "ENIG"
    for rule in job.get("DesignRules", []):
        for key in ("PadToPad", "PadToTrack"):
            if rule.get(key) == 0:
                del rule[key]
    for layer in job.get("MaterialStackup", []):
        if layer.get("Type") == "SolderMask":
            layer.pop("Color", None)  # Enter the selected color on the fab quote.
    with open(path, "w") as f:
        json.dump(job, f, indent=2)
        f.write("\n")


def write_csv(path, rows):
    with open(path, "w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def diode_stencil(half):
    return f"Hojicha44-{half}-diodes-only-B_Paste.gbr"


def paste_flashes(path, side="Bot"):
    """Read the simple positive, component-attributed KiCad paste plot."""
    flashes = {}
    ref = aperture = None
    definitions = {}
    with open(path) as stream:
        lines = [line.strip() for line in stream]
    for required in (f"%TF.FileFunction,Paste,{side}*%", "%FSLAX46Y46*%", "%MOMM*%", "%LPD*%"):
        if required not in lines:
            raise ValueError(f"{path}: unexpected stencil coordinate system or layer")
    macros = dict(re.findall(r"%AM([^*]+)\*([^%]+)%", "\n".join(lines)))
    for line in lines:
        if match := re.fullmatch(r"%ADD(\d+)([^*,]+)([^*]*)\*%", line):
            number, shape, parameters = match.groups()
            body = tuple(entry for entry in macros.get(shape, "").splitlines()
                         if entry and not entry.startswith("0 "))
            if number in definitions:
                raise ValueError(f"{path}: repeated paste aperture definition")
            definitions[number] = shape, parameters, body
        elif match := re.fullmatch(r"D(\d+)\*", line):
            aperture = definitions.get(match[1])
        elif match := re.fullmatch(r"%TO.C,([^*]+)\*%", line):
            ref = match[1]
        elif line == "%TD*%":
            ref = None
        elif match := re.fullmatch(r"X(-?\d+)Y(-?\d+)D03\*", line):
            if ref is None or aperture is None:
                raise ValueError(f"{path}: unidentified paste aperture")
            x, y = map(int, match.groups())
            flashes.setdefault(ref, []).append((x, y, aperture))
        elif line == "%LPC*%" or re.search(r"D0[13]\*$|^G3[67]\*", line):
            raise ValueError(f"{path}: unsupported paste operation {line}")
    return flashes


def top_smt_refs(half):
    from battery_circuit import PARTS

    side = half[0]
    return {part.reference.format(side) for part in PARTS}


def assembly_package(half, outdir, pcb, placements):
    from audit_silk import split_top
    from pathlib import Path

    refs = {row["Ref"] for row in placements}
    directory = Path(outdir)
    with open(directory / "bom.csv", newline="") as stream:
        bom = list(csv.DictReader(stream))
    machine = [{**row, "MPN": SMT_DIODE_MPN, "Datasheet": SMT_DIODE_DATASHEET}
               for row in bom if row["Reference"] in refs]
    machine_by_ref = {row["Reference"]: row for row in machine}
    write_csv(directory / "bom-smt.csv", machine)
    purchasing = []
    for row in bom:
        ref = row["Reference"]
        if re.fullmatch(r"SW_[LR]\d{2}", ref):
            purchasing.append({**row, "Value": "Choc v1 hotswap socket",
                               "MPN": "CPG135001S30", "Assembly": "Hand"})
            purchasing.append({**row, "Value": "Choc v1 plug-in switch",
                               "Assembly": "Plug-in"})
        elif ref in refs:
            purchasing.append({**machine_by_ref[ref], "Assembly": "SMT"})
        else:
            purchasing.append({**row, "Assembly":
                               "Optional debug" if ref == f"J_{half[0]}1" else "Hand"})
    write_csv(directory / "bom-purchasing.csv", purchasing)
    write_csv(directory / "bom-manual.csv", [r for r in purchasing if r["Assembly"] != "SMT"])
    if tuple(map(int, spec_version().split("."))) >= (0, 6, 5):
        full_refs = refs | top_smt_refs(half)
        with open(directory / "pos.csv", newline="") as stream:
            write_csv(directory / "pos-electronics.csv",
                      [r for r in csv.DictReader(stream) if r["Ref"] in full_refs])
        write_csv(directory / "bom-electronics.csv",
                  [{**r, "Assembly": "SMT"} for r in purchasing if r["Reference"] in full_refs])
        write_csv(directory / "bom-electronics-manual.csv",
                  [r for r in purchasing if r["Reference"] not in full_refs])


    # Plot a separate stencil from a disposable board containing the same
    # coordinate frame and diode footprints. The production board is untouched.
    board = Path(pcb)
    items = split_top(board.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / board.name
        requested = ["(" + "kicad_pcb"]
        for key, block in items:
            if key in {"version", "generator", "generator_version", "general", "paper",
                       "layers", "setup", "net", "title_block"}:
                requested.append(block)
            if key == "footprint" and re.search(r'\(property "Reference" "([^"]+)"', block)[1] in refs:
                requested.append(block)
        scratch.write_text("\n".join(requested) + "\n)\n")
        output = Path(tmp) / "plot"
        output.mkdir()
        subprocess.run([KICAD_CLI, "pcb", "export", "gerbers", "-l", "B.Paste",
                        "-o", str(output) + "/", str(scratch)],
                       check=True, capture_output=True)
        shutil.copyfile(next(output.glob("*.gbp")), directory / diode_stencil(half))


def assembly_findings(half, directory, placements, pcb_path):
    from check_board import board_instances, committed_pads, pos_findings
    from pathlib import Path

    directory = Path(directory)
    try:
        def csv_rows(name):
            with open(directory / name, newline="") as stream:
                return list(csv.DictReader(stream))

        refs = {row["Ref"] for row in placements}
        all_placements = csv_rows("pos.csv")
        if placements != [row for row in all_placements if row["Ref"] in refs]:
            return ["SMT placement is not the exact documented subset of pos.csv"]
        full_board = Path(pcb_path).read_text()
        if findings := pos_findings(all_placements, board_instances(frame.to_design(full_board))):
            return findings
        bom = csv_rows("bom-smt.csv")
        if (len(bom) != 21 or {r["Reference"] for r in bom} != refs
                or any(r["MPN"] != SMT_DIODE_MPN or r["QUANTITY"] != "1" for r in bom)):
            return ["diode-only BOM disagrees with SMT placements or diode MPN"]
        purchasing = csv_rows("bom-purchasing.csv")
        manual = csv_rows("bom-manual.csv")
        if manual != [r for r in purchasing if r["Assembly"] != "SMT"]:
            return ["manual list disagrees with purchasing BOM"]
        sockets = {r["Reference"] for r in manual if r["MPN"] == "CPG135001S30"}
        if sockets != {f"SW_{half[0]}{i:02d}" for i in range(21)}:
            return ["incorrect hand-assembled socket reference set"]
        flashes = paste_flashes(directory / diode_stencil(half))
        raw = paste_flashes(directory / f"Hojicha44-{half}-B_Paste.gbp")
        if set(flashes) != refs or any(len(v) != 2 or sorted(v) != sorted(raw.get(ref, ()))
                                      for ref, v in flashes.items()):
            return ["diode stencil does not contain exactly the released diode pad flashes"]
        if tuple(map(int, spec_version().split("."))) >= (0, 6, 5):
            top = top_smt_refs(half)
            full_refs = refs | top
            full_pos = csv_rows("pos-electronics.csv")
            if (full_pos != [r for r in all_placements if r["Ref"] in full_refs]
                    or {r["Ref"] for r in full_pos if r["Side"] == "top"} != top):
                return ["full electronics placements disagree with board or side"]
            full_bom = csv_rows("bom-electronics.csv")
            if (full_bom != [{**r, "Assembly": "SMT"} for r in purchasing
                             if r["Reference"] in full_refs]
                    or {r["Reference"] for r in full_bom} != full_refs
                    or any(not r["MPN"] for r in full_bom)):
                return ["full electronics BOM disagrees with placement"]
            if csv_rows("bom-electronics-manual.csv") != [
                    r for r in purchasing if r["Reference"] not in full_refs]:
                return ["full electronics manual list disagrees with BOM"]
            top_paste = paste_flashes(directory / f"Hojicha44-{half}-F_Paste.gtp", "Top")
            if set(top_paste) != top:
                return ["top stencil does not contain exactly the full electronics set"]
            top_centers = {ref: [] for ref in top}
            for ref, pad, x, y, *_ in committed_pads(pcb_path):
                if ref in top and pad:
                    top_centers[ref].append((round(x * 1e6), round(-y * 1e6)))
            for ref, centers in top_centers.items():
                stamps = top_paste[ref]
                if len(centers) != len(stamps) or any(
                        min(math.dist(center, stamp[:2]) for stamp in stamps) > 50
                        for center in centers):
                    return [f"top stencil flash does not register with {ref} pads"]
        expected = {}
        for ref, pad, x, y, *rest in committed_pads(pcb_path):
            if ref in refs and pad in {"1", "2"}:
                expected.setdefault(ref, []).append((round(x * 1e6), round(-y * 1e6)))
        if any(len(expected.get(ref, ())) != 2 or
               any(min(math.dist(center, actual[:2]) for actual in flashes[ref]) > 50
                   for center in expected[ref]) for ref in refs):
            return ["diode stencil flash does not register with the PCB pad"]
    except (OSError, KeyError, ValueError) as error:
        return [f"assembly package: {error}"]
    return []


def export_half(half, outdir):
    pcb = os.path.join(PCB_DIR, f"Hojicha44-{half}.kicad_pcb")
    sch = os.path.join(PCB_DIR, f"Hojicha44-{half}.kicad_sch")
    os.makedirs(outdir, exist_ok=True)
    subprocess.run(
        [KICAD_CLI, "pcb", "export", "gerbers", "-l", LAYERS,
         "-o", outdir, pcb], check=True, capture_output=True)
    subprocess.run(
        [KICAD_CLI, "pcb", "export", "drill", "--excellon-separate-th", "-o", outdir, pcb],
        check=True, capture_output=True)
    normalize_job(os.path.join(outdir, f"Hojicha44-{half}-job.gbrjob"), spec_version())
    subprocess.run(
        [KICAD_CLI, "pcb", "export", "pos", "--format", "csv",
         "--units", "mm", "-o", os.path.join(outdir, "pos.csv"), pcb],
        check=True, capture_output=True)
    subprocess.run(
        [KICAD_CLI, "sch", "export", "bom", "--fields", BOM_FIELDS,
         "-o", os.path.join(outdir, "bom.csv"), sch],
        check=True, capture_output=True)
    # pos-smt.csv: SMD-fab subset (SOD-123 diodes only; everything else hand
    # assembly per spec/bom.md). Derived from pos.csv so both stay in sync.
    with open(os.path.join(outdir, "pos.csv"), newline="") as f:
        rows = list(csv.DictReader(f))
    smt = [r for r in rows if r.get("Package", "") == "D_SOD-123"]
    if not smt_placements_match(half, smt):
        sys.exit(f"release cut refused: {half} must have 21 bottom-side SMT diodes")
    with open(os.path.join(outdir, "pos-smt.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(smt)
    if tuple(map(int, spec_version().split("."))) >= (0, 6, 2):
        assembly_package(half, outdir, pcb, smt)
    from check_board import release_drills

    drills = release_drills(outdir, half)
    findings = choc_drill_findings(half, drills[-1]) + component_drill_findings(
        half, drills, encoder=encoder_for_release())
    if findings:
        sys.exit(f"release cut refused: {half} component drill geometry: "
                 + "; ".join(findings[:3]))
    # ERC/DRC reports are produced FRESH here, on the exact board and
    # schematic that are exported below (audit round 2026-10-21: the cut
    # used to COPY the generator's committed reports, so a hand-edited
    # board shipped with fresh gerbers beside a STALE clean report —
    # the cut's own comment demanded "a failing or stale report must
    # not ride beside fresh gerbers" but only the FAILING case was
    # detected). kicad-cli is already required for the gerber export.
    # DRC uses the same design-frame copy and exact footprint exception
    # set as gen_pcb. The exported drill check above verifies that the
    # manufactured Choc pattern has the correct handedness.
    drc_stem = os.path.join(PCB_DIR, f".release-{half}-drc-design")
    drc_src = drc_stem + ".kicad_pcb"
    copied = [drc_src]
    try:
        with open(drc_src, "w") as f:
            f.write(frame.read_design(
                os.path.join(PCB_DIR, f"Hojicha44-{half}.kicad_pcb")))
        # matching project/custom-rule copies: otherwise KiCad falls back
        # to default edge clearance and false-flags the router's edge tracks
        for ext in (".kicad_pro", ".kicad_dru"):
            s = os.path.join(PCB_DIR, f"Hojicha44-{half}{ext}")
            if os.path.exists(s):
                shutil.copyfile(s, drc_stem + ext)
                copied.append(drc_stem + ext)
        for ext, args, src in (
                ("-drc.rpt",
                 ["pcb", "drc", "--severity-all", "--format", "report"],
                 drc_src),
                ("-erc.rpt",
                 ["sch", "erc", "--severity-all", "--format", "report"],
                 os.path.join(PCB_DIR, f"Hojicha44-{half}.kicad_sch"))):
            out = os.path.join(outdir, f"Hojicha44-{half}{ext}")
            r = subprocess.run([KICAD_CLI] + args + ["-o", out, src],
                               capture_output=True, text=True)
            if r.returncode != 0:
                sys.exit(f"release cut refused: {half} {ext} run failed "
                         f"(exit {r.returncode}):\n"
                         + (r.stdout + r.stderr)[-400:])
            if not os.path.exists(out) or os.path.getsize(out) == 0:
                sys.exit(f"release cut refused: {half} {ext} is empty — a "
                         f"missing report must never read as clean")
    finally:
        for p in copied:
            if os.path.exists(p):
                os.unlink(p)
    # gate on the reports we just produced (same bytes the fab sees)
    sys.path.insert(0, os.path.join(REPO, "pcb", "generators"))
    import gen_pcb as _gp
    import gen_schematic as _gs
    drc_rc = _gp.check_drc_report(
        os.path.join(outdir, f"Hojicha44-{half}-drc.rpt"), half[0],
        native_choc=True, native_jst=True)
    erc_rc = _gs.check_erc_report(
        os.path.join(outdir, f"Hojicha44-{half}-erc.rpt"), half[0])
    if drc_rc or erc_rc:
        sys.exit(f"release cut refused: {half} report gate failed "
                 f"(drc rc={drc_rc}, erc rc={erc_rc})")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha12(path):
    """Legacy v0.3.1 manifest prefix; new manifests use full sha256."""
    return sha256(path)[:12]


def manifest_lines(reldir):
    man = os.path.join(reldir, "MANIFEST.txt")
    if not os.path.exists(man):
        return []
    return open(man).read().splitlines()


def manifest_value(lines, key):
    """Value of 'key: value' manifest header line, or None."""
    for l in lines:
        if l.startswith(f"{key}: "):
            return l.split(f"{key}: ", 1)[1].strip()
    return None


def verify_release(reldir, with_manifest=True):
    """with_manifest=True (--check/CI): hashes + commit currency + scope.
    with_manifest=False (mid-build): structure only, manifest not written yet."""
    bad = []
    lines = manifest_lines(reldir)
    if with_manifest and not lines:
        return ["MANIFEST.txt missing or empty"]
    if with_manifest:
        if manifest_value(lines, "spec version") != spec_version():
            bad.append("manifest version differs from electronics specification")
        tops = sorted(os.listdir(reldir))
        if tops != ["Left", "MANIFEST.txt", "Right"]:
            bad.append(f"unexpected release top-level: {tops} (clean-cut only)")
    # every listed file must still hash to its manifest digest (the manifest
    # is the tamper evidence; eb6678f was caught shipping stale gerbers
    # beside a re-pointed manifest exactly because nothing re-verified).
    # v0.4.0+ writes full sha256; accept 12-hex v0.3.1 manifests for history.
    for half in ("Left", "Right"):
        d = os.path.join(reldir, half)
        if not os.path.isdir(d):
            bad.append(f"{half}/ missing")
            continue
        files = sorted(os.listdir(d))
        gerbers = [f for f in files if f.endswith(
            (".gbl", ".gbs", ".gbp", ".gbo", ".gm1", ".gtl",
             ".gts", ".gtp", ".gto", ".g1", ".g2"))]
        for want in ("pos.csv", "pos-smt.csv", "bom.csv",
                     f"Hojicha44-{half}-erc.rpt", f"Hojicha44-{half}-drc.rpt"):
            p = os.path.join(d, want)
            if not os.path.exists(p) or os.path.getsize(p) == 0:
                bad.append(f"{half}/{want} missing or empty")
        if len(gerbers) != 11:
            bad.append(f"{half}: want 11 gerbers, got {len(gerbers)}")
        if not any(f.endswith(".gbrjob") for f in files):
            bad.append(f"{half}: job file missing")
        smt_path = os.path.join(d, "pos-smt.csv")
        if os.path.isfile(smt_path):
            with open(smt_path, newline="") as f:
                smt = list(csv.DictReader(f))
            if not smt_placements_match(half, smt):
                bad.append(f"{half}: pos-smt.csv must list all 21 bottom-side diodes")
            if tuple(map(int, spec_version().split("."))) >= (0, 6, 2):
                pcb = os.path.join(PCB_DIR, f"Hojicha44-{half}.kicad_pcb")
                bad.extend(f"{half}: {finding}" for finding in assembly_findings(half, d, smt, pcb))
        from check_board import release_drills

        try:
            drills = release_drills(d, half)
        except ValueError as err:
            bad.append(str(err))
        else:
            if len(drills) != 2:
                bad.append(f"{half}: current release requires separate PTH and NPTH drill files")
            if with_manifest:
                findings = choc_drill_findings(half, drills[-1]) + component_drill_findings(
                    half, drills, encoder=encoder_for_release())
                if findings:
                    bad.append(f"{half}: {len(findings)} component drill findings "
                               f"(first: {findings[0]})")
        for f in files:
            p = os.path.join(d, f)
            if os.path.getsize(p) == 0:
                bad.append(f"{half}/{f} empty")
        if with_manifest:
            listed = {}
            started = False
            for l in lines:
                if l.startswith(f"[{half}]"):
                    started = True
                    continue
                if started and l.startswith("["):
                    break
                if started:
                    m = re.match(
                        r"^  ([0-9a-f]{12}|[0-9a-f]{64})  (\S+)$", l)
                    if not m:
                        bad.append(f"{half}: unparseable manifest line {l!r}")
                        continue
                    listed[m.group(2)] = m.group(1)
            if len(listed) != len(files):
                bad.append(f"{half}: manifest lists {len(listed)} files, "
                           f"dir has {len(files)}")
            for f, want_hash in listed.items():
                if not os.path.exists(os.path.join(d, f)):
                    bad.append(f"{half}/{f} in manifest but missing on disk")
                    continue
                p = os.path.join(d, f)
                got_hash = (sha256(p) if len(want_hash) == 64
                            else sha12(p))
                if got_hash != want_hash:
                    bad.append(f"{half}/{f} hash {got_hash} != manifest "
                               f"{want_hash} (stale content or edited artifact)")
            for f in files:
                if f not in listed:
                    bad.append(f"{half}/{f} on disk but not in manifest")
    # the manifest must claim the CURRENT board-affecting commit, else the
    # gerbers were exported from older boards
    if with_manifest:
        head = board_commit()
        cmt = manifest_value(lines, "git commit")
        local_digest = manifest_value(lines, "working design sha256")
        if local_digest is None and cmt != head:
            bad.append(f"manifest commit {cmt} != board-affecting HEAD {head} "
                       f"(- boards changed since the cut; re-run make_release)")
        # and it must certify the board BYTES it was cut from, so a local
        # edit cannot ride under an unchanged commit stamp.
        bh = manifest_value(lines, "board sha256") or ""
        m = re.match(
            r"Left ([0-9a-f]{12}|[0-9a-f]{64})  "
            r"Right ([0-9a-f]{12}|[0-9a-f]{64})$", bh)
        if not m:
            bad.append("manifest board sha256 line missing/unparseable")
        else:
            for half, want in (("Left", m.group(1)), ("Right", m.group(2))):
                p = os.path.join(PCB_DIR, f"Hojicha44-{half}.kicad_pcb")
                got = sha256(p) if len(want) == 64 else sha12(p)
                if got != want:
                    bad.append(
                        f"{half} board hash {got} != manifest {want} "
                        f"(board changed since the cut)")
        if local_digest is not None and local_digest != working_design_digest():
            bad.append("local working design changed since fabrication export")
        if local_digest is not None and manifest_value(lines, "fabrication status") != (
                "local engineering candidate, fabrication blocked"):
            bad.append("local candidate must retain its fabrication hold in the manifest")
    return bad


def working_design_digest():
    """Hash the worktree inputs, including project-specific footprint files."""
    from pathlib import Path

    root = Path(REPO)
    paths = [root / name for name in (
        "spec/electronics.yaml", "layout/generated/v2/points/points.yaml",
        "layout/generated/v2/outlines/board.dxf", "pcb/make_release.py",
    )]
    for directory, extensions in (
        ("pcb/kicad", {".kicad_pcb", ".kicad_sch", ".kicad_pro", ".kicad_dru",
                       ".kicad_mod", ".kicad_sym"}),
        ("pcb/generators", {".py"}),
        ("pcb/stock", {".kicad_mod"}),
    ):
        paths.extend(p for p in (root / directory).rglob("*")
                     if p.suffix in extensions and not p.name.startswith("."))
    paths.extend(root / "pcb/kicad" / name
                 for name in ("hand-copper.txt", "fp-lib-table", "sym-lib-table"))
    manifest = "".join(f"{sha256(p)}  {p.relative_to(root).as_posix()}\n"
                       for p in sorted(paths))
    return hashlib.sha256(manifest.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--working-tree", action="store_true",
                      help="cut a blocked local candidate with a working-design digest")
    parser.add_argument("--directory", help="path for the local candidate or check")
    args = parser.parse_args()
    if args.directory and not (args.working_tree or args.check):
        parser.error("--directory requires --working-tree or --check")
    ver = spec_version()
    reldir = os.path.abspath(args.directory or os.path.join(REPO, "pcb", "releases", f"v{ver}"))
    bhead = board_commit()
    if args.check:
        bad = verify_release(reldir)
        print(f"release {reldir}: "
              f"{'CLEAN' if not bad else 'FAIL'} (boards @{bhead[:12]})")
        for b in bad:
            print(f"  !! {b}")
        sys.exit(1 if bad else 0)
    if (args.working_tree and os.path.exists(reldir)
            and not manifest_value(manifest_lines(reldir), "working design sha256")):
        sys.exit("Working-tree export requires an empty destination or an existing local candidate")
    # refuse a dirty tree: the manifest certifies committed sources only.
    # Untracked junk cannot be referenced by any generator input, so it
    # only warrants a note; a modified tracked file would silently ship.
    st = subprocess.run(["git", "status", "--porcelain"], capture_output=True,
                        text=True, cwd=REPO).stdout.splitlines()
    mod = [l for l in st if not l.startswith("??")]
    if mod and not args.working_tree:
        sys.exit("release cut refused: committed tree is dirty "
                 "(commit first — the manifest certifies committed "
                 "sources):\n" + "\n".join(mod[:12]))
    if st:
        print(f"  note: {len(st)} untracked file(s) present (not certified)")
    tree_stamp = "local working tree" if args.working_tree else git_info()[1]
    design_digest = working_design_digest() if args.working_tree else None
    parent = os.path.dirname(reldir)
    os.makedirs(parent, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cut-", dir=parent) as temp:
        staged = os.path.join(temp, "staged")
        cli, router = cut_release(staged, ver, bhead, tree_stamp, design_digest=design_digest)
        backup = os.path.join(temp, "previous")
        if os.path.exists(reldir):
            os.rename(reldir, backup)
        try:
            os.rename(staged, reldir)
        except BaseException:
            if os.path.exists(backup):
                os.rename(backup, reldir)
            raise
    print(f"release v{ver}: {reldir}")
    print(f"  spec {ver} boards @{bhead[:12]} router {router} cli {cli[:24]}")
    print("  CLEAN: 11 gerbers + job + split drills + pos + pos-smt + bom + erc + drc per half")


def cut_release(reldir, ver, bhead, tree_stamp, *, design_digest=None):
    cli, router = tool_versions()
    for half in ("Left", "Right"):
        export_half(half, os.path.join(reldir, half))
    bad = verify_release(reldir, with_manifest=False)
    if bad:  # surface BEFORE hashing so a broken cut never self-certifies
        print(f"release v{ver}: export FAILED:")
        for b in bad:
            print(f"  !! {b}")
        sys.exit(1)
    board_hash = {
        half: sha256(os.path.join(PCB_DIR, f"Hojicha44-{half}.kicad_pcb"))
        for half in ("Left", "Right")}
    from gen_pcb import w1_want
    waiver_counts = ", ".join(
        f"{half} {len(w1_want(half[0], native_choc=True, native_jst=True))}"
        for half in ("Left", "Right"))
    lines = [
        "Hojicha44 release manifest",
        f"spec version: {ver}",
        # commit the boards were exported from (NOT repo HEAD — case, docs
        # and firmware commits must not flag the release stale)
        f"git commit: {bhead}",
        f"git tag: {tree_stamp}",
        f"router: gen_route.py {router}",
        f"kicad-cli: {cli}",
        # the board bytes this release certifies (audit round 2026-10-21:
        # the manifest named a COMMIT but not the board's hash, so a
        # hand-edited board could ride along under a clean commit stamp)
        f"board sha256: Left {board_hash['Left']}  Right {board_hash['Right']}",
        "ERC: 0 errors + 4 documented spare warnings/half (check_erc_report gate)",
        f"DRC: 0 non-waived (exact W1 set asserted: {waiver_counts}); "
        "unconnected NOT waived; PTH/NPTH-in-courtyard = error",
        "reports: ERC on the exported schematic; DRC on the design-frame "
        "reflection of the exported y-negated board (same physical "
        "geometry, same project rules) at cut time",
        "",
    ]
    if design_digest is not None:
        if design_digest != working_design_digest():
            raise ValueError("working design changed during fabrication export")
        lines[1:1] = ["fabrication status: local engineering candidate, fabrication blocked",
                      f"working design sha256: {design_digest}"]
    for half in ("Left", "Right"):
        d = os.path.join(reldir, half)
        files = sorted(os.listdir(d))
        lines.append(f"[{half}] {len(files)} files")
        for f in files:
            lines.append(f"  {sha256(os.path.join(d, f))}  {f}")
    open(os.path.join(reldir, "MANIFEST.txt"), "w").write("\n".join(lines) + "\n")
    return cli, router


if __name__ == "__main__":
    main()
