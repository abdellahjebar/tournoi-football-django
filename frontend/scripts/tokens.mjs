// Turns the DTCG tokens (frontend/tokens/*.json) into Sass variables and a flat JSON file.
// Outputs go to frontend/.build/ (generated, not committed).
import StyleDictionary from "style-dictionary";

export const BUILD_DIR = "frontend/.build/";

export async function buildTokens() {
  const sd = new StyleDictionary({
    source: ["frontend/tokens/*.json"],
    log: { verbosity: "silent", warnings: "disabled" },
    platforms: {
      scss: {
        transformGroup: "css",
        buildPath: BUILD_DIR,
        files: [{ destination: "_tokens.scss", format: "scss/variables", options: { outputReferences: false } }],
      },
      json: {
        transformGroup: "css",
        buildPath: BUILD_DIR,
        files: [{ destination: "tokens.json", format: "json/flat" }],
      },
    },
  });
  await sd.buildAllPlatforms();
  console.log(`Tokens générés : ${BUILD_DIR}_tokens.scss`);
}
