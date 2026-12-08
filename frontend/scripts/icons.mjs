// Bundles the Lucide icons listed in frontend/icons.json into one SVG sprite.
// Templates use it through templates/components/icon.html.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";

const OUTPUT = "static/dist/icons.svg";
const ROOT_ATTRIBUTES = ["viewBox", "fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin"];

function symbol(name) {
  const svg = readFileSync(`node_modules/lucide-static/icons/${name}.svg`, "utf8");
  const [, attributes, body] = svg.match(/<svg([^>]*)>([\s\S]*?)<\/svg>/);
  const kept = ROOT_ATTRIBUTES.map(key => attributes.match(new RegExp(`\\s${key}="[^"]*"`))?.[0] ?? "").join("");
  return `<symbol id="i-${name}"${kept}>${body.replace(/\s*\n\s*/g, "")}</symbol>`;
}

export function buildIcons() {
  const names = JSON.parse(readFileSync("frontend/icons.json", "utf8")).icons;
  const sprite = [
    "<!-- Lucide icons (lucide-static), ISC License, Copyright (c) Lucide Icons and Contributors -->",
    '<svg xmlns="http://www.w3.org/2000/svg">',
    ...names.map(symbol),
    "</svg>",
  ].join("\n");
  mkdirSync(dirname(OUTPUT), { recursive: true });
  writeFileSync(OUTPUT, `${sprite}\n`);
  console.log(`Icônes : ${names.length} dans ${OUTPUT}`);
}
