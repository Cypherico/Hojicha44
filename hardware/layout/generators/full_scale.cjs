#!/usr/bin/env node
// A3 landscape ergonomics sheet in the Ergogen design frame.
const fs = require("node:fs");
const yaml = require("js-yaml");
const points = yaml.load(fs.readFileSync(
  "hardware/layout/generated/v2/points/points.yaml", "utf8"
));
const keys = Object.values(points).filter(point => point.meta.tags.includes("key") && !point.meta.name.endsWith("encoder"));
if (keys.length !== 42) throw new Error(`Expected 42 keys, found ${keys.length}`);
const outlines = keys.map(({ x, y, r }) => (
  `<g transform="translate(${x} ${-y}) rotate(${-r})">\n` +
  '  <rect x="-9" y="-9" width="18" height="18" rx="1" fill="white"/>\n' +
  '  <path d="M-2 0H2 M0 -2V2"/>\n</g>'
)).join("\n");
console.log(`<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">
<rect width="420" height="297" fill="white"/>
<text x="25" y="30" font-family="sans-serif" font-size="6">Hojicha44 · 42-key ergonomic fit sheet</text>
<text x="25" y="43" font-family="sans-serif" font-size="4">A3 landscape · actual size (100%) · measure the 100 mm line before using</text>
<g transform="translate(50.25 140)" stroke="black" stroke-width="0.25">
${outlines}
</g>
<path d="M25 235V245 M25 240H125 M125 235V245" fill="none" stroke="black" stroke-width="0.3"/>
<text x="75" y="251" text-anchor="middle" font-family="sans-serif" font-size="4">100 mm</text>
</svg>`);
