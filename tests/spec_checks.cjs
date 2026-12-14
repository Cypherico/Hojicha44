/* Hojicha44 static repo checks — no KiCad needed (runs in CI).
 * Covers the doc/gate regressions that previously shipped silently:
 *  - spec/electronics.yaml parses + erc stanza states the exact gate
 *  - gen_schematic.py NEED has no duplicate (lib, symbol) entries
 *  - gen_pcb.py W1 gate asserts the exact release mismatch set, verified
 *    against the TRACKED release DRC copies (hardware/pcb/releases/vX.Y.Z/)
 *  - release MANIFEST exists for the spec version and lists both halves
 *  - ZMK structure: transform map RC count == keymap bindings per layer,
 *    exactly 4 layers (the gen gate), every binding's POSITION against
 *    the row-major interleaved legend signature (the left-then-right
 *    ordering bug can
 *    never silently ship wrong characters), col-offset coverage, BLE-only
 *    (no wired-split node, no SPLIT_WIRED), diode-direction set
 *    (the 6-column-transform-for-12-columns bug can never recur silently)
 */
const { execFileSync } = require("child_process");
const fs = require("fs");
const path = require("path");
const yaml = require("js-yaml");

const REPO = path.dirname(path.dirname(path.resolve(__filename)));
let failures = 0;
const ok = (name) => console.log(`ok: ${name}`);
const fail = (name, detail) => {
  failures += 1;
  console.log(`FAIL: ${name}${detail ? ` — ${detail}` : ""}`);
};

// 1. spec parses + erc gate text
try {
  const spec = yaml.load(
    fs.readFileSync(path.join(REPO, "hardware", "spec", "electronics.yaml"), "utf8")
  );
  const erc = String((spec.schematic || {}).erc || "");
  if (!/0 errors/.test(erc) || !/RST/.test(erc) || !/D10/.test(erc)) {
    fail("spec-erc", "erc stanza must state 0 errors + spare list");
  } else {
    ok("spec-erc");
  }
  const ver = String(spec.version || "");
  if (!/^\d+\.\d+\.\d+$/.test(ver)) {
    fail("spec-version", `want MAJOR.MINOR.PATCH, got ${ver}`);
  } else {
    ok(`spec-version (${ver})`);
    const reldir = path.join(REPO, "hardware", "pcb", "releases", `v${ver}`);
    if (!fs.existsSync(path.join(reldir, "MANIFEST.txt"))) {
      fail("release-manifest", `missing ${reldir}/MANIFEST.txt`);
    } else {
      const man = fs.readFileSync(path.join(reldir, "MANIFEST.txt"), "utf8");
      if (!/\[Left\]/.test(man) || !/\[Right\]/.test(man)) {
        fail("release-manifest", "must list [Left] and [Right]");
      } else {
        ok("release-manifest");
      }
    }
  }
} catch (e) {
  fail("spec-parse", e.message);
}

// 3. NEED has no duplicate (lib, symbol) entries
{
  const src = fs.readFileSync(
    path.join(REPO, "hardware", "pcb", "generators", "gen_schematic.py"),
    "utf8"
  );
  // Only scan the NEED block (first occurrence region) to avoid false hits.
  const needBlock = src.slice(src.indexOf("NEED = ["), src.indexOf("LIB_IDS"));
  const needPairs = [...needBlock.matchAll(/"([^"]+\.kicad_sym)",\s*"([^"]+)"/g)].map(
    (m) => `${m[1]}:${m[2]}`
  );
  const dupes = needPairs.filter((p, i) => needPairs.indexOf(p) !== i);
  if (dupes.length) {
    fail("need-dedupe", `duplicates: ${[...new Set(dupes)].join(", ")}`);
  } else {
    ok(`need-dedupe (${needPairs.length} entries)`);
  }
}

// 4. W1 exact-set gate, run against tracked release DRC copies (no KiCad).
try {
  const py = `
import sys
sys.path.insert(0, ${JSON.stringify(
    path.join(REPO, "hardware", "pcb", "generators")
  )})
import gen_pcb, os, re
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
reldir = ${JSON.stringify(
    path.join(
      REPO,
      "hardware",
      "pcb",
      "releases",
      `v${yaml.load(
        fs.readFileSync(path.join(REPO, "hardware", "spec", "electronics.yaml"), "utf8")
      ).version}`
    )
  )}
rc = 0
manifest = open(os.path.join(reldir, "MANIFEST.txt")).read()
router = re.search(r"^router: gen_route[.]py r([0-9]+)$", manifest, re.M)
native_choc = router is not None and int(router[1]) >= 14
native_jst = router is not None and int(router[1]) >= 15
for tag, half in (("L", "Left"), ("R", "Right")):
    p = os.path.join(reldir, half, f"Hojicha44-{half}-drc.rpt")
    assert os.path.exists(p), f"missing {p}"
    rc |= gen_pcb.check_drc_report(p, tag, native_choc=native_choc, native_jst=native_jst)
# negative control: an extra mismatch must fail
s = open(os.path.join(reldir, "Left", "Hojicha44-Left-drc.rpt")).read()
s += "[lib_footprint_mismatch]: Footprint 'D_SOD-123' does not match copy in library 'Diode_SMD'\\n    Local override; warning\\n    @(0, 0): Footprint D_L99\\n"
with TemporaryDirectory() as temp:
    report = Path(temp) / "extra-footprint-drc.rpt"
    report.write_text(s)
    diagnostic = StringIO()
    with redirect_stdout(diagnostic):
        neg = gen_pcb.check_drc_report(report, "L", native_choc=native_choc, native_jst=native_jst)
    assert neg == 1 and "W1 extra ('D_SOD-123', 'D_L99')" in diagnostic.getvalue(), diagnostic.getvalue()
print("w1-gate: exact release exception set checked, extra mismatch rejected")
sys.exit(rc)
`;
  execFileSync("python3", ["-c", py], { stdio: "inherit", cwd: REPO });
  ok("w1-gate");
} catch (e) {
  fail("w1-gate", "see python output above");
}

// 5. ZMK structure: map RC count, span + offset coverage, BLE-only
//    transport, diode-direction set — no toolchain needed.  The KEYMAP
//    CONTENT is validated by firmware/config/gen_keymap.py's own gate (regenerate
//    + compare + structural checks): the keymap files are GENERATED from
//    hardware/spec/layout.yaml, and one source of the rules beats a JS copy that
//    drifted into a 3-layer/PLACEHOLDER world (M3.3 rework).
try {
  const d = (p) => fs.readFileSync(path.join(REPO, p), "utf8");
  const strip = (s) => s
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .split("\n")
    .filter((l) => !l.trim().startsWith("#") && !l.trim().startsWith("//"))
    .join("\n");
  const dtsi = strip(d("firmware/boards/shields/hojicha44/hojicha44.dtsi"));
  const transform = /default_transform:\s*transform\s*\{([^}]+)\}/.exec(dtsi)[1];
  const cols = parseInt(/columns\s*=\s*<(\d+)>/.exec(transform)[1], 10);
  const rows = parseInt(/rows\s*=\s*<(\d+)>/.exec(transform)[1], 10);
  const map = /map\s*=\s*<([\s\S]*?)>/.exec(transform)[1];
  const coordinate = /RC\((\d+),\s*(\d+)\)/g;
  if (map.replace(coordinate, "").trim() !== "")
    throw new Error("Unexpected token in matrix transform map");
  const rcs = [...map.matchAll(coordinate)].map((m) => [+m[1], +m[2]]);
  if (new Set(rcs.map(([r, c]) => `${r},${c}`)).size !== rcs.length)
    throw new Error("Duplicate coordinate in matrix transform map");
  const have = (r, c) => rcs.some(([a, b]) => a === r && b === c);
  // all 4 variants + the active one must match hardware/spec/layout.yaml; a
  // legend edit without regenerating (or vice versa) fails here.
  execFileSync("python3", [path.join(REPO, "firmware/config/gen_keymap.py"), "--check"],
    { stdio: "inherit", cwd: REPO });
  const problems = [];
  for (const [r, c] of rcs) {
    if (r >= rows || c >= cols) {
      problems.push(`RC(${r},${c}) outside ${rows}x${cols} span`);
      break;
    }
  }
  const rovl = strip(d("firmware/boards/shields/hojicha44/hojicha44_right.overlay"));
  const off = /col-offset\s*=\s*<(\d+)>/.exec(rovl);
  if (!off) {
    problems.push("right overlay missing col-offset");
  } else {
    // right half populates the left's shape mirrored: full rows 0-2 plus
    // the 4 populated thumbs (r3c0-3); RC(3,10..11) intentionally omitted
    for (let r = 0; r < 3; r++) {
      for (let c = 0; c < 6; c++) {
        if (!have(r, c + +off[1])) problems.push(`RC(${r},${c + +off[1]}) missing from map`);
      }
    }
    for (let c = 0; c < 4; c++) {
      if (!have(3, c + +off[1])) problems.push(`RC(3,${c + +off[1]}) missing from map`);
    }
  }
  for (const f of ["firmware/boards/shields/hojicha44/hojicha44_left.overlay",
    "firmware/boards/shields/hojicha44/hojicha44_right.overlay",
    "firmware/boards/shields/hojicha44/hojicha44.dtsi"]) {
    if (/wired-split|wired_split/.test(strip(d(f)))) problems.push(`${f} still enables wired split`);
  }
  if (!/&uart0\s*\{\s*status\s*=\s*"disabled";\s*\}/.test(dtsi) ||
      /&uart0\b/.test(rovl) ||
      /&uart0\b/.test(strip(d("firmware/boards/shields/hojicha44/hojicha44_left.overlay")))) {
    problems.push("UART must be disabled for both halves by the common overlay");
  }
  const conf = strip(d("firmware/config/hojicha44.conf"));
  if (/SPLIT_WIRED/.test(conf)) problems.push("conf still sets SPLIT_WIRED");
  if (!/CONFIG_ZMK_BLE=y/.test(conf)) problems.push("conf missing BLE");
  // the VALUE matters, not just the presence: a flipped diode-direction
  // reads the matrix backwards while every presence check still passes
  // (3-review audit 2026-10-21)
  if (!/diode-direction\s*=\s*"col2row"/.test(dtsi))
    problems.push('dtsi diode-direction is not "col2row" (the matrix is ' +
      'read backwards if flipped)');
  // Elma E33 gives 64 physical deltas and 32 detents per turn. ZMK v0.3
  // uses an integer-degree trigger threshold. Assert that two physical
  // edges add up to exactly one threshold with no fractional remainder.
  const steps = /steps\s*=\s*<(\d+)>/.exec(dtsi);
  const trig = /triggers-per-rotation\s*=\s*<(\d+)>/.exec(dtsi);
  const degreesPerEdge = steps ? 360 / +steps[1] : NaN;
  const degreesPerTrigger = trig ? 360 / +trig[1] : NaN;
  if (!Number.isInteger(degreesPerEdge) || !Number.isInteger(degreesPerTrigger)
      || degreesPerEdge * 2 !== degreesPerTrigger) {
    problems.push("dtsi: encoder scale must emit one event per two physical deltas");
  }
  if (problems.length) fail("zmk-structure", problems.slice(0, 4).join("; "));
  else ok(`zmk-structure (${rcs.length} positions, keymap gate CLEAN, ` +
    `BLE-only, col2row)`);
} catch (e) {
  fail("zmk-structure", e.message);
}

// N. case<->plate stack ties (M7 review: these constants live in two
// generators and could drift apart silently)
{
  const rd = (f, re) => {
    const m = fs.readFileSync(path.join(REPO, f), "utf8").match(re);
    if (!m) throw new Error(`${f}: /${re.source}/ not found`);
    return parseFloat(m[1]);
  };
  try {
    const problems = [];
    const gap = rd("hardware/plate/gen_plate.py", /^GAP = ([\d.]+)/m);
    const pt = rd("hardware/plate/gen_plate.py", /^PLATE_THICK = ([\d.]+)/m);
    const under = rd("hardware/case/params.py", /^PLATE_UNDER = ([\d.]+)/m);
    const lip = rd("hardware/case/params.py", /^TOP_LIP_Z = ([\d.]+)/m);
    const ct = rd("hardware/case/params.py", /^COVER_T = ([\d.]+)/m);
    const cmd = rd("hardware/case/params.py", /^COVER_MAG_DEPTH = ([\d.]+)/m);
    const topFoam = rd("hardware/case/params.py", /^TOP_FOAM_T = ([\d.]+)/m);
    const topPreload = rd("hardware/case/params.py", /^TOP_PRELOAD = ([\d.]+)/m);
    // PETG strength floor (strength round 2026-10-24): the thinnest
    // structural features must be printable and safe in plain PETG at
    // 100% infill, not only in MJF PA12 (spec/case.md strength section).
    const floorT = rd("hardware/case/params.py", /^FLOOR_T\s*=\s*([\d.]+)/m);
    if (parseFloat(floorT) < 1.5)
      problems.push(`FLOOR_T ${floorT} < 1.5 (PETG floor-slab floor)`);
    // Post-audit round: more cross-generator ties that could drift.
    const tabwP = rd("hardware/plate/gen_plate.py", /^TAB_W = ([\d.]+)/m);
    const tabwC = rd("hardware/case/params.py", /^TAB_W = ([\d.]+)/m);
    const tablP = rd("hardware/plate/gen_plate.py", /^TAB_L = ([\d.]+)/m);
    const tablC = rd("hardware/case/params.py", /^TAB_L = ([\d.]+)/m);
    const antP = rd("hardware/pcb/generators/gen_pcb.py", /^ANT_R_MM = ([\d.]+)/m);
    const antC = rd("hardware/case/params.py", /^ANT_R_MM = ([\d.]+)/m);
    const mag = rd("hardware/case/params.py", /^MAG_DIA = ([\d.]+)/m);
    const band = rd("hardware/case/params.py", /^MAG_STATION_BAND = ([\d.]+)/m);
    if (tabwP !== tabwC)
      problems.push(`TAB_W ${tabwP} (plate) != ${tabwC} (case params)`);
    if (tablP !== tablC)
      problems.push(`TAB_L ${tablP} (plate) != ${tablC} (case params)`);
    if (Math.abs(antP - antC) > 1e-9)
      problems.push(`ANT_R_MM ${antP} (gen_pcb) != ${antC} (case params)`);
    // ABSOLUTE web floor (the reviewer floor). The derived value shrinks
    // with the band it polices, so it cannot catch a thinner pocket —
    // the floor is pinned here (3-review audit 2026-10-21).
    if ((band - mag) / 2 < 1.6)
      problems.push(`magnet web (band ${band} - dia ${mag})/2 = ` +
        `${((band - mag) / 2).toFixed(2)} < 1.60 (absolute reviewer floor)`);
    if (Math.abs(gap - under) > 1e-9)
      problems.push(`GAP ${gap} != PLATE_UNDER ${under}`);
    // Thin-top round: the lip follows the 1.5mm TOP foam at TOP_PRELOAD
    // (33%, inside the spec's <=50% ceiling), not a hand-set gap. The
    // literal in params.py is the rounded build value, so allow +-0.01.
    if (Math.abs(lip - (under + pt + topFoam * (1 - topPreload))) > 0.01)
      problems.push(`TOP_LIP_Z ${lip} != PLATE_UNDER+PLATE_THICK+` +
        `TOP_FOAM_T*(1-TOP_PRELOAD) ` +
        `(${(under + pt + topFoam * (1 - topPreload)).toFixed(3)})`);
    if (ct - cmd < 1.2)
      problems.push(`cover pocket floor ${ct - cmd} < 1.2 (M4 fix)`);
    if (problems.length) fail("stack-ties", problems.join("; "));
    else ok(`stack-ties (GAP=${gap}, plate ${pt}, lip ${lip}, ` +
      `cover floor ${(ct - cmd).toFixed(1)})`);
  } catch (e) {
    fail("stack-ties", e.message);
  }
}

// 6. Print-order manifest inventory and hashes for tracked fabrication files.
try {
  const crypto = require("crypto");
  const { version } = yaml.load(fs.readFileSync(path.join(REPO, "hardware/spec/electronics.yaml"), "utf8"));
  const mpath = `hardware/case/print/v${version}/MANIFEST.txt`;
  const txt = fs.readFileSync(path.join(REPO, mpath), "utf8");
  const entries = new Map();
  const problems = [];
  const expected = new Set(["Left", "Right"].flatMap((half) => [
    `hardware/plate/Hojicha44-${half}-plate.dxf`,
    `hardware/plate/Hojicha44-${half}-plate.svg`,
    `hardware/plate/Hojicha44-${half}-lands.json`,
    ...["tub", "cover"].flatMap((part) => ["step", "stl"].map(
      (format) => `hardware/case/out/Hojicha44-${half}-${part}.${format}`)),
  ]));
  for (const format of ["step", "stl"])
    expected.add(`hardware/case/print/v${version}/Hojicha44-E33-knob.${format}`);
  for (const line of txt.split("\n")) {
    if (!line.trim() || line.startsWith("#")) continue;
    const m = /^([0-9a-f]{64})\s+(\S+)$/.exec(line);
    if (!m || !expected.has(m[2])) {
      problems.push(`invalid print manifest entry: ${line}`);
      continue;
    }
    if (entries.has(m[2])) problems.push(`duplicate entry for ${m[2]}`);
    entries.set(m[2], m[1]);
  }
  const sha = (f) =>
    crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex");
  let verifiedPlate = 0, verifiedCase = 0;
  for (const f of expected) {
    const h = entries.get(f);
    if (!h) {
      problems.push(`${f} missing from manifest`);
      continue;
    }
    const p = path.join(REPO, f);
    if (!fs.existsSync(p)) {
      problems.push(`${f} listed in manifest but missing`);
      continue;
    }
    if (sha(p) !== h) problems.push(`${f} drifted from ${mpath}`);
    else if (f.startsWith("hardware/case/out/")) verifiedCase += 1;
    else verifiedPlate += 1;
  }
  if (problems.length)
    fail("print-manifest", problems.slice(0, 4).join("; "));
  else ok(`print-manifest (${verifiedPlate} tracked plate files + ` +
    `${verifiedCase} tracked case files verified against the order record)`);
} catch (e) {
  fail("print-manifest", e.message);
}

// 7. title-block revision tracks the spec version (audit-3 A-01): the
//    generators derive REV from the full electronics version, so a board/sch
//    whose (rev …) lags the spec is exactly the drift A-01 caught — the
//    gate pins the title blocks to the spec on every CI run.
try {
  const ver =
    /^version: ([\d.]+)/m.exec(
      fs.readFileSync(path.join(REPO, "hardware/spec/electronics.yaml"), "utf8"))[1];
  const want = ver;
  const probs = [];
  for (const f of ["hardware/pcb/kicad/Hojicha44-Left.kicad_pcb",
                   "hardware/pcb/kicad/Hojicha44-Right.kicad_pcb",
                   "hardware/pcb/kicad/Hojicha44-Left.kicad_sch",
                   "hardware/pcb/kicad/Hojicha44-Right.kicad_sch"]) {
    const txt = fs.readFileSync(path.join(REPO, f), "utf8");
    const m = /\(rev "([^"]*)"\)/.exec(txt);
    if (!m) probs.push(`${f}: no (rev …) in title block`);
    else if (m[1] !== want) probs.push(`${f}: rev ${m[1]} != spec ${want}`);
  }
  if (probs.length) fail("rev-track", probs.join("; "));
  else ok(`rev-track (board/sch title blocks = spec ${want})`);
} catch (e) {
  fail("rev-track", e.message);
}

console.log(failures ? `\n${failures} check(s) FAILED` : "\nall static checks pass");
process.exit(failures ? 1 : 0);
