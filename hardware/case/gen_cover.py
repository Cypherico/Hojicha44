#!/usr/bin/env python3
"""Hojicha44 thin top cover — v4.0 (CadQuery, parametric).

The user review called the v3.5 rim ring "extraordinarily thick" and
asked for a top case that follows the components: a flat top plate on
the lip that

  * opens the key field using straight-sided column cutouts for the
    matrix and rotated cutouts for the thumb keys,
  * covers the MCU/encoder wiring strip between the key field and the
    inner skin, with openings for the nice!nano, EC11 and slide actuator,
  * roofs over the battery header and TRRS housing and leaves the USB-C
    and TRRS plug passages open,
  * keeps the 8 recessed magnet pockets (Ø4x1.0 in a 1.2 pocket, 1.3
    floor) whose faces still meet the tub's at the lip plane.

The plate stays at the Choc v1 clip band (1.00..2.20) — moving it up
would lose the clip engagement (spec/case.md) — so the thinness comes
from the lip/cover above it: the keycaps now stand ~2.4mm proud of the
top face instead of sitting flush with a 3.0mm ring.

  case/.venv/bin/python case/gen_cover.py            # both halves
  case/.venv/bin/python case/gen_cover.py Left       # one half

Outputs (gitignored scratch): $CASE_OUT (default case/out)
  Hojicha44-{half}-cover.step/.stl
"""
import argparse
import json
import math
import os
import sys

import cadquery as cq

import params
import gen_case as G

REPO = G.REPO
OUT_DIR = G.OUT_DIR   # CASE_OUT override shared with gen_case.py


def rrect(w, h, r, cx, cy, ang, z0, z1):
    """Rounded-rectangle prism (r clamped to the shorter side)."""
    r = min(r, w / 2 - 0.05, h / 2 - 0.05)
    wp = cq.Workplane("XY").rect(w, h).extrude(z1 - z0)
    if r > 0.2:
        wp = wp.edges("|Z").fillet(r)
    return (wp.rotate((0, 0, 0), (0, 0, 1), ang)
            .translate((cx, cy, z0)).val())


def drop_scrap(solid):
    """Keep the largest solid, drop tiny enclosed scraps.

    The union of 21 staggered cap cutters (and the neighbouring windows)
    can enclose small material regions between footprints. Those
    regions are separate solids after the cut; if exported they would be
    loose pieces in the print. Dropping them makes them VOID — the key
    field becomes one clean opening. Real severances (a port slot
    cutting the plate in two) are caught by the volume limits in
    check_cover, so this can never silently remove a structural piece.
    """
    parts = sorted(solid.Solids(), key=lambda s: s.Volume(), reverse=True)
    if len(parts) <= 1:
        return solid, []
    scrap = parts[1:]
    return parts[0], [(round(s.Volume(), 1),
                       tuple(round(v, 1) for v in s.BoundingBox().center))
                      for s in scrap]


def win2(tag, win):
    """Mirror a Left-frame window rect (x0,y0,x1,y1) onto Right."""
    if tag == "Left":
        return win
    ax = 2.0 * params.MIRROR_AX
    return (ax - win[2], win[1], ax - win[0], win[3])


def key_side(tag, win):
    """The window edge facing the key field (Left keys are at lower x,
    Right keys at higher x), +0.4mm into the cover web."""
    return (win[0] - 0.4) if tag == "Left" else (win[2] + 0.4)


def key_openings(holes, cap_height):
    """Merge overlapping keys in each straight column before rounding corners."""
    columns = {}
    for x, y, angle in holes:
        if abs(angle) > 1e-6:
            yield x, y, angle, cap_height
        else:
            columns.setdefault(x, []).append(y)
    for x, ys in columns.items():
        ys.sort()
        start = previous = ys[0]
        for y in ys[1:]:
            if y - previous > cap_height:
                yield x, (start + previous) / 2, 0, previous - start + cap_height
                start = y
            previous = y
        yield x, (start + previous) / 2, 0, previous - start + cap_height


def thumb_apron(tag, top):
    """Single sloped wrist-side surface along the staggered thumb row."""
    lip = [(-30, -80), (33, -58), (49, -26), (62, -24), (81, -26),
           (104, -33), (123, -43), (160, -49)]
    axis = 2 * params.MIRROR_AX
    if tag == "Right":
        lip = [(axis - x, y) for x, y in lip]
    wires = []
    for z, run in ((params.THUMB_APRON_Z, params.THUMB_APRON_RUN),
                   (top, 0.0), (top + 1.0, 0.0)):
        profile = [(x, y - run) for x, y in lip]
        profile += [(lip[-1][0], -100), (lip[0][0], -100)]
        wires.append(G.wire_of(profile).translate((0, 0, z)))
    return cq.Solid.makeLoft(wires, ruled=True)


def port_rim_relief(port, sections):
    """Loft the bevel above a port while leaving its lower gauge intact."""
    ox, oy = port["o"]
    ux, uy = port["u"]
    angle = math.degrees(math.atan2(uy, ux))
    end = port["out"] + 1.0
    wires = []
    for z, start, half_width, corner in sections:
        center = (start + end) / 2
        prism = rrect(end - start, half_width * 2, corner,
                      ox + ux * center, oy + uy * center, angle, z - 0.1, z)
        wires.append(max(prism.Faces(), key=lambda face: face.Center().z).outerWire())
    return cq.Solid.makeLoft(wires, ruled=True)


def build_cover(tag, integrated=False):
    P = params
    dxf = os.path.join(G.PLATE_DIR, f"Hojicha44-{tag}-plate.dxf")
    lands = json.load(open(os.path.join(
        G.PLATE_DIR, f"Hojicha44-{tag}-lands.json")))
    outline = G.read_outline(dxf)          # plate outline (tabs included)
    rim = G.read_case_rim(tag)
    cav_poly = G.offset_pts(outline, P.RIM_CLEAR)
    rim_ring = G.resample_ring(rim, P.SKIN_STEP)
    rnorm = G.outward_field(rim_ring)
    # outer face = the SAME dilated-rim ring as the tub (flush seam,
    # aligned magnet stations)
    skin = G.resample_ring(G.offset_pts(rim, P.CASE_OUTSET), P.SKIN_STEP)
    ports = G.compute_ports(tag, rim_ring, rnorm, skin, P)
    sksegs = list(zip(skin, skin[1:] + skin[:1]))
    pocket_rects = G.pocket_layout(lands["tabs"], sksegs, P)
    stations, bands, webs = G.magnet_stations(P, tag, skin, cav_poly,
                                              pocket_rects, ports)
    pad_centers = [(o[0] + u[0] * 2.0, o[1] + u[1] * 2.0)
                   for t in lands["tabs"]
                   for (o, u, v) in [G.tab_frame(t)]]
    holes = G.read_cutouts(dxf)            # 21 switch centres + angles

    z0, z1 = P.TOP_LIP_Z, P.TOP_LIP_Z + P.COVER_T
    solid = G.prism(skin, z0, z1)

    # ---- key field ----------------------------------------------------
    kw = P.CAP_FOOT_W + 2 * P.CAP_CLEAR
    kh = P.CAP_FOOT_H + 2 * P.CAP_CLEAR
    cutter = None
    for cx, cy, ang, height in key_openings(holes, kh):
        s = rrect(kw, height, P.CAP_ROUND, cx, cy, ang, z0 - 1.0, z1 + 1.0)
        cutter = s if cutter is None else cutter.fuse(s)
    # ---- component windows and blind underside pockets -----------------
    for bounds, radius in ((P.MCU_WIN, 0.75), (P.ENC_WIN, 2.0),
                           (P.PWRSW_ACTUATOR_WIN, 0.65)):
        x0, y0, x1, y1 = win2(tag, bounds)
        s = rrect(x1 - x0, y1 - y0, radius, (x0 + x1) / 2, (y0 + y1) / 2,
                  0.0, z0 - 1.0, z1 + 1.0)
        cutter = cutter.fuse(s)
    solid = solid.cut(cutter)
    switch_pocket = P.PWRSW_WIN
    if integrated:
        # Preserve the exterior actuator opening and blind pocket roof.
        x0, y0, x1, y1 = switch_pocket
        switch_pocket = (x0, y0 - 0.40, x1, y1 + 0.40)
    for bounds, ceiling in ((P.JST_WIN, P.JST_POCKET_CEILING),
                            (P.TRRS_BODY_WIN, P.TRRS_POCKET_CEILING),
                            (switch_pocket, P.PWRSW_POCKET_CEILING)):
        x0, y0, x1, y1 = win2(tag, bounds)
        pocket = rrect(x1 - x0, y1 - y0, 0.35, (x0 + x1) / 2, (y0 + y1) / 2,
                       0.0, z0 - 1.0, ceiling)
        solid = solid.cut(pocket)

    from OCP.gp import gp_Dir, gp_Pnt

    # ---- USB: the SAME frame/width/fillets as the tub bore, full depth
    pr = ports["usb"]
    ox, oy = pr["o"]
    ux, uy = pr["u"]
    travel = P.SLOT_IN + 1.0 + pr["out"] + 1.0
    base = (ox - ux * (P.SLOT_IN + 1.0), oy - uy * (P.SLOT_IN + 1.0))
    solid = solid.cut(G.fillet_slot(base, pr["v"], pr["u"], pr["w"],
                                    pr["z0"], z1 + 0.5, pr["r"], travel))
    usb_half = pr["w"] / 2
    solid = solid.cut(port_rim_relief(pr, (
        (z1 - 0.70, 0.0, usb_half, 0.45),
        (z1, 0.0, usb_half + 0.65, 1.1),
        (z1 + 1.0, 0.0, usb_half + 0.65, 1.1),
    )))
    # Follow the circular boot from the jack face outwards. The rounded
    # profile leaves more cover over the sides of the bay.
    pr = ports["trrs"]
    relief_radius = P.TRRS_BOOT_D / 2 + P.POWER_Z_TRAVEL + P.TRRS_COVER_CLEARANCE
    passage = cq.Solid.makeCylinder(relief_radius, pr["out"] + 1.0,
                                   (*pr["o"], P.TRRS_JACK_AXIS_Z), (*pr["u"], 0.0))
    solid = solid.cut(passage)
    relief_base = z1 - 0.80
    relief_half = math.sqrt(relief_radius**2 - (relief_base - P.TRRS_JACK_AXIS_Z)**2)
    solid = solid.cut(port_rim_relief(pr, (
        (relief_base, 0.18, relief_half, 0.55),
        (z1, -0.42, relief_half + 0.12, 1.30),
        (z1 + 1.0, -0.42, relief_half + 0.12, 1.30),
    )))
    # ---- magnets: cut UP from the underside (faces flush at z0) --------
    for (cx, cy) in stations:
        solid = solid.cut(cq.Solid.makeCylinder(
            P.MAG_DIA / 2, P.COVER_MAG_DEPTH,
            gp_Pnt(cx, cy, z0), gp_Dir(0, 0, 1)))

    # ---- edge embellishment (no-indent design): a 0.4mm chamfer on the
    # outer-rim top edges only — the kernel rejects chamfering ALL top
    # edges (window/slot tangencies); the rim loop alone builds fine.
    skin_pts = skin
    near = []
    for e in solid.Edges():
        c = e.Center()
        if abs(c.z - z1) > 0.05:
            continue
        d = 1e9
        for a, b in zip(skin_pts, skin_pts[1:] + skin_pts[:1]):
            d = min(d, G.segd((c.x, c.y), a, b))
        if d < 0.8:
            near.append(e)
    if near:
        solid = (cq.Workplane("XY").newObject([solid])
                 .newObject(near).chamfer(0.4).val())
    solid = solid.cut(thumb_apron(tag, z1))

    solid, scrap = drop_scrap(solid)

    return solid, {"skin": skin, "cav_poly": cav_poly,
                   "mag_stations": stations, "mag_bands": bands,
                   "mag_webs": webs,
                   "pad_centers": pad_centers, "ports": ports,
                   "holes": holes, "scrap": scrap}


def check_cover(tag, solid, info):
    P = params
    bad = []
    bb = solid.BoundingBox()
    z0, z1 = P.TOP_LIP_Z, P.TOP_LIP_Z + P.COVER_T
    if abs(bb.zmin - z0) > 0.05:
        bad.append(f"zmin {bb.zmin:.2f} != lip {z0}")
    if abs(bb.zmax - z1) > 0.05:
        bad.append(f"zmax {bb.zmax:.2f} != lip+COVER_T {z1}")
    if not solid.isValid():
        bad.append("kernel reports invalid solid")
    nsolids = len(solid.Solids())
    if nsolids != 1:
        bad.append(f"{nsolids} disjoint solids (an opening split the plate)")
    scrap = info.get("scrap", [])
    scrap_vol = sum(v for v, _ in scrap)
    if scrap:
        biggest = max(v for v, _ in scrap)
        if biggest > 60.0 or scrap_vol > 400.0:
            bad.append(f"dropped {len(scrap)} pieces/{scrap_vol:.0f} mm3 — "
                       f"that is a severed plate, not enclosed scraps "
                       f"(biggest {biggest:.0f} mm3)")

    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.gp import gp_Pnt
    from OCP.TopAbs import TopAbs_IN

    def solid_at(x, y, z):
        clf = BRepClass3d_SolidClassifier(solid.wrapped, gp_Pnt(x, y, z),
                                          1e-6)
        return clf.State() == TopAbs_IN

    def expect(name, x, y, z, want):
        if solid_at(x, y, z) != want:
            bad.append(f"{name} at ({G.r2(x)},{G.r2(y)},{G.r2(z)}) "
                       f"{'solid' if want else 'void'} expected")

    mid = z0 + P.COVER_T / 2.0

    # 1. key field: every switch centre must be open through the plate
    for (cx, cy, _ang) in info["holes"]:
        expect("key field open", cx, cy, mid, False)
    # 2. outer band: solid over the tab pads (press gate) and at skin
    #    samples clear of every port rect
    for (px, py) in info["pad_centers"]:
        expect("cover presses tab pad", px, py, z0 + 0.2, True)
        # second probe stays under any key-field ledge (the ledge only
        # trims the top KEY_LEDGE_D over a border; the press face and
        # >=1.0mm of material over the pad must remain)
        expect("cover presses tab pad", px, py, z0 + 1.0, True)
    skin, cav = info["skin"], info["cav_poly"]
    snorm = G.outward_field(skin)
    hits = 0
    for si in range(0, len(skin), max(1, len(skin) // 24)):
        sp = skin[si]
        if min(G.rect_d(sp, info["ports"][n]["rect"])
               for n in ("usb", "trrs", "pwrsw")) < 1.8:
            continue
        px = sp[0] - snorm[si][0] * 0.6
        py = sp[1] - snorm[si][1] * 0.6
        expect("outer band solid", px, py, mid, True)
        hits += 1
    if hits < 12:
        bad.append(f"outer band probes only {hits}")

    # 3. component windows are open, and the strip around them is solid
    for base, nm in ((P.MCU_WIN, "mcu"), (P.ENC_WIN, "enc"),
                     (P.PWRSW_ACTUATOR_WIN, "power actuator")):
        x0, y0, x1, y1 = win2(tag, base)
        expect(f"{nm} window open", (x0 + x1) / 2, (y0 + y1) / 2, mid,
               False)
    pox, poy = P.PWRSW_CENTER[tag]
    expect("north rim above power switch solid", pox, 63.0, mid, True)
    # The nominal switch body is 10 × 2.5 mm on the PCB, centered 7 mm
    # inboard of the port anchor. Probe the body and its corners.
    for dx in (-5.0, 0.0, 5.0):
        for dy in (-1.25, 0.0, 1.25):
            expect("pwrsw body clearance", pox + dx, poy + dy, 5.50, False)
    expect("pwrsw body roof", pox - 3.4, poy, z1 - 0.35, True)
    ux = P.PORTS[tag]["usb"][0]
    pocket_x0, _, pocket_x1, _ = win2(tag, P.PWRSW_WIN)
    pocket_edge = pocket_x1 if tag == "Left" else pocket_x0
    channel_edge = ux + math.copysign(P.USB_MOUTH_W / 2, pox - ux)
    web_mid = (pocket_edge + channel_edge) / 2
    if abs(channel_edge - pocket_edge) < 1.0:
        bad.append("power switch wall beside USB-C is under 1.0 mm")
    for dy in (-1.35, 0.0, 1.35):
        for web_z in (z0 + 0.2, 5.50):
            expect("web separating the switch from USB-C", web_mid, poy + dy, web_z, True)
    for base, ceiling, name in ((P.JST_WIN, P.JST_POCKET_CEILING, "battery header"),
                                (P.TRRS_BODY_WIN, P.TRRS_POCKET_CEILING, "audio jack")):
        x0, y0, x1, y1 = win2(tag, base)
        px, py = (x0 + x1) / 2, (y0 + y1) / 2
        expect(f"{name} pocket", px, py, ceiling - 0.15, False)
        expect(f"{name} roof", px, py, z1 - 0.35, True)
    # cover material between the component windows and the key field
    # (probe just outside each window edge; void here means an opening
    # merged the window into the key field — the plate must keep the
    # component strip the user asked for)
    mw = win2(tag, P.MCU_WIN)
    ew = win2(tag, P.ENC_WIN)
    expect("mcu/key-field web solid", key_side(tag, mw),
           (mw[1] + mw[3]) / 2, mid, True)
    expect("enc/key-field web solid", key_side(tag, ew),
           (ew[1] + ew[3]) / 2, mid, True)

    # 4. port passages: void through the band, air beyond, and the TRRS
    #    notch is open at the top (the straight-plug fix)
    for name in ("usb", "trrs"):
        pr = info["ports"][name]
        o, u = pr["o"], pr["u"]
        dt = P.CASE_OUTSET / 2.0
        zbs = (z0 + 0.4, z1 - 0.4) if name == "usb" else \
            (z0 + 0.3, z0 + 1.0)
        for zb in zbs:
            expect(f"{name} passage void", o[0] + u[0] * dt,
                   o[1] + u[1] * dt, zb, False)
        expect(f"{name} air beyond", o[0] + u[0] * (pr["out"] + 3.0),
               o[1] + u[1] * (pr["out"] + 3.0), mid, False)
    # 5. magnets: real recesses that mirror the tub's stations
    stn = info["mag_stations"]
    if len(stn) < P.MAG_MIN_STATIONS:
        bad.append(f"cover magnet stations {len(stn)} < "
                   f"{P.MAG_MIN_STATIONS}")
    for (cx, cy) in stn:
        expect("cover magnet pocket void", cx, cy, z0 + 0.5, False)
        expect("cover magnet pocket floor", cx, cy,
               z0 + P.COVER_MAG_DEPTH + 0.4, True)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            expect("cover magnet pocket web",
                   cx + dx * (P.MAG_DIA / 2 + 0.3),
                   cy + dy * (P.MAG_DIA / 2 + 0.3), z0 + 0.5, True)

    # 6. antenna: the MCU window must keep the cover >=3mm away — probe
    #    the centre and a 2mm cross (the old ring-distance gates are
    #    meaningless on a covering plate, the 3mm rule is the contract)
    ant = P.ANTENNA_L if tag == "Left" else P.ANTENNA_R
    for (dx, dy) in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2)):
        expect("no cover within 2mm of antenna",
               ant[0] + dx, ant[1] + dy, mid, False)

    vol = solid.Volume()
    bstat = (f", magnet band min {min(info['mag_bands']):.2f}, "
             f"web min {min(info['mag_webs']):.2f}") if stn else ""
    sc = (f", dropped {len(scrap)} enclosed scraps "
          f"({scrap_vol:.0f} mm3)" if scrap else "")
    print(f"  {tag} cover: volume {vol / 1000:.1f} cm3, "
          f"bbox z [{bb.zmin:.1f}, {bb.zmax:.1f}], "
          f"key holes {len(info['holes'])} (one opening), "
          f"stations {len(stn)}{sc}{bstat}")
    if not (6000 <= vol <= 28000):
        bad.append(f"cover volume {vol / 1000:.1f} cm3 outside "
                   f"[6, 28] tripwire (thin top plate, key field open)")
    return bad


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("halves", nargs="*", metavar="HALF")
    parser.add_argument("--integrated", action="store_true",
                        help="Allow the wider integrated DPDT body in the blind pocket")
    args = parser.parse_args()
    if set(args.halves) - {"Left", "Right"}:
        parser.error("half must be Left or Right")
    rc = 0
    for tag in args.halves or ("Left", "Right"):
        solid, info = build_cover(tag, integrated=args.integrated)
        bad = check_cover(tag, solid, info)
        if bad:
            print(f"{tag} FAIL:")
            for b in bad:
                print(f"  !! {b}")
            rc = 1
            continue
        step = os.path.join(OUT_DIR, f"Hojicha44-{tag}-cover.step")
        stl = os.path.join(OUT_DIR, f"Hojicha44-{tag}-cover.stl")
        cq.exporters.export(cq.Workplane(obj=solid), step)
        from export_case_stls import export_and_check
        export_and_check(step, stl)
        assert os.path.getsize(step) > 100000, f"{tag}: STEP suspiciously small"
        assert os.path.getsize(stl) > 100000, f"{tag}: STL suspiciously small"
        print(f"{tag}: cover -> {os.path.basename(step)} "
              f"({os.path.getsize(step) // 1024} KB)")
    sys.exit(rc)


if __name__ == "__main__":
    main()
