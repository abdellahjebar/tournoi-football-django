// Compiles the theme to static/dist/css/app.css and copies the Bootstrap JavaScript bundle.
// Usage: npm run build   |   npm run watch (recompiles on every SCSS change)
import { copyFileSync, mkdirSync, watch, writeFileSync } from "node:fs";
import { dirname } from "node:path";
import * as sass from "sass";

const watching = process.argv.includes("--watch");
const entry = "frontend/scss/main.scss";
const outputs = {
  css: "static/dist/css/app.css",
  js: "static/dist/js/bootstrap.bundle.min.js",
};

function compileCss() {
  const result = sass.compile(entry, {
    loadPaths: ["node_modules"],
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
  console.log(`JS copié : ${outputs.js}`);
}

copyJs();
compileCss();

if (watching) {
  console.log("Surveillance de frontend/scss ...");
  watch("frontend/scss", { recursive: true }, () => {
    try {
      compileCss();
    } catch (error) {
      console.error(error.message);
    }
  });
}
