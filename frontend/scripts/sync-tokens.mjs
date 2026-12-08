// Copies the color tokens from the design-tokens package into frontend/scss/tokens/.
// Usage: npm run tokens:sync   (TOKENS_DIR defaults to ../design-tokens)
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

const tokensDir = resolve(process.env.TOKENS_DIR ?? "../design-tokens");
const source = resolve(tokensDir, "build/scss/_colors.scss");
const target = resolve("frontend/scss/tokens/_colors.scss");

const header = [
  "// FICHIER GÉNÉRÉ : ne pas modifier à la main.",
  "// Source : paquet design-tokens (build/scss/_colors.scss).",
  "// Mise à jour : npm run tokens:sync",
].join("\n");

const body = readFileSync(source, "utf8").replace(/^\/\/.*\n/, "");
writeFileSync(target, `${header}\n${body}`);
console.log(`Tokens copiés : ${source} -> ${target}`);
