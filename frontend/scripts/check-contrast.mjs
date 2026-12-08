// Checks every pair of frontend/contrast-pairs.json against the generated tokens.
// Throws when one pair is below its minimum, so the build fails.
import { readFileSync } from "node:fs";
import { formatHex, parse, wcagContrast } from "culori";
import { BUILD_DIR } from "./tokens.mjs";

function color(tokens, path) {
  const value = tokens[`color-${path.replaceAll(".", "-")}`];
  if (!value) throw new Error(`Token inconnu dans contrast-pairs.json : ${path}`);
  return parse(value);
}

// A translucent color is seen on top of what is behind it: composite it first.
function composite(top, below) {
  const a = top.alpha ?? 1;
  const mix = channel => top[channel] * a + below[channel] * (1 - a);
  return { mode: "rgb", r: mix("r"), g: mix("g"), b: mix("b") };
}

export function checkContrast() {
  const tokens = JSON.parse(readFileSync(`${BUILD_DIR}tokens.json`, "utf8"));
  const { pairs } = JSON.parse(readFileSync("frontend/contrast-pairs.json", "utf8"));
  const failures = [];
  for (const pair of pairs) {
    const over = pair.over ? color(tokens, pair.over) : null;
    const bg = over ? composite(color(tokens, pair.bg), over) : color(tokens, pair.bg);
    const fg = composite(color(tokens, pair.fg), bg);
    const ratio = wcagContrast(fg, bg);
    if (ratio < pair.min) {
      failures.push(`${pair.fg} (${formatHex(fg)}) sur ${pair.bg} (${formatHex(bg)}) : ${ratio.toFixed(2)} < ${pair.min}`);
    }
  }
  if (failures.length) {
    throw new Error(`Contraste insuffisant :\n  ${failures.join("\n  ")}`);
  }
  console.log(`Contrastes vérifiés : ${pairs.length} paires conformes.`);
}
