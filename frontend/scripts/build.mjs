// Builds the interface assets into static/dist/:
//   1. tokens: DTCG JSON -> Sass variables      3. icons: Lucide SVG sprite
//   2. contrast check (fails the build)         4. CSS (Sass + Bootstrap), Bootstrap JS, htmx and the app's JS
// Usage: npm run build   |   npm run watch (rebuilds on every token or SCSS change)
import { copyFileSync, mkdirSync, watch, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import * as sass from "sass";
import { checkContrast } from "./check-contrast.mjs";
import { buildIcons } from "./icons.mjs";
import { BUILD_DIR, buildTokens } from "./tokens.mjs";

const watching = process.argv.includes("--watch");
const outputs = {
  css: "static/dist/css/app.css",
  js: "static/dist/js/bootstrap.bundle.min.js",
  appJs: "static/dist/js",
};
// The app's own scripts, copied as they are (small, readable, no bundler needed).
const appScripts = ["frontend/js/header.js", "frontend/js/toaster.js", "frontend/js/htmx-app.js", "frontend/js/select-menu.js", "frontend/js/confirm-dialog.js"];

function compileCss() {
  const result = sass.compile("frontend/scss/main.scss", {
    loadPaths: ["node_modules", BUILD_DIR],
    style: watching ? "expanded" : "compressed",
    // Bootstrap 5.3 relies on Sass features that Dart Sass now flags as deprecated.
    // They are silenced here; the upgrade path is Bootstrap 6, not patching its sources.
    quietDeps: true,
    silenceDeprecations: ["import", "global-builtin", "color-functions", "if-function"],
  });
  mkdirSync(dirname(outputs.css), { recursive: true });
  writeFileSync(outputs.css, result.css);
  console.log(`CSS compilé : ${outputs.css}`);
}

function copyJs() {
  mkdirSync(dirname(outputs.js), { recursive: true });
  copyFileSync("node_modules/bootstrap/dist/js/bootstrap.bundle.min.js", outputs.js);
  // The bundle references its source map; collectstatic's manifest storage fails without it.
  copyFileSync("node_modules/bootstrap/dist/js/bootstrap.bundle.min.js.map", `${outputs.js}.map`);
  // htmx (ADR 0006), served from static/dist like Bootstrap: no CDN.
  copyFileSync("node_modules/htmx.org/dist/htmx.min.js", `${outputs.appJs}/htmx.min.js`);
  console.log(`JS copié : ${outputs.js}, ${outputs.appJs}/htmx.min.js`);
}

function copyAppJs() {
  for (const script of appScripts) {
    copyFileSync(script, `${outputs.appJs}/${script.split("/").pop()}`);
  }
  console.log(`JS de l'application copié : ${appScripts.join(", ")}`);
}

async function build() {
  await buildTokens();
  checkContrast();
  buildIcons();
  compileCss();
  copyAppJs();
}

try {
  copyJs();
  await build();
} catch (error) {
  console.error(error.message);
  if (!watching) process.exit(1);
}

if (watching) {
  console.log("Surveillance de frontend/ ...");
  watch("frontend", { recursive: true }, async (_event, file) => {
    if (!file || file.includes(".build")) return;
    try {
      await build();
    } catch (error) {
      console.error(error.message);
    }
  });
}
