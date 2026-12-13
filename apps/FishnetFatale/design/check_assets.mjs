// Every asset path in src/game/assets.ts must exist in the build output.
// A missing one 404s at load time and — because the preloader waits on the
// whole batch — can leave the game stuck on the loading screen.
// Usage: node design/check_assets.mjs
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const appRoot = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  "..",
);
// the bet bar's kit table (src/game/barKit.ts, spread into assets.ts) carries its own file paths (12-13, from Hypno)
const source = ["src/game/assets.ts", "src/game/barKit.ts"]
  .map((file) => fs.readFileSync(path.join(appRoot, file), "utf8"))
  .join("\n");

let missing = 0;
let checked = 0;

// new URL('../../assets/…', import.meta.url) is resolved at RUNTIME against the
// served bundle URL (_app/immutable/…), so it lands on /assets/… — i.e. static/.
// It is not a build-time import, which is exactly why a typo here fails as a
// silent 404 instead of breaking the build.
for (const m of source.matchAll(
  /new URL\(\s*['"`]([^'"`]+)['"`]\s*,\s*import\.meta\.url/g,
)) {
  checked++;
  const rel = m[1].replace(/^(?:\.\.\/)+/, "");
  if (fs.existsSync(path.join(appRoot, "static", rel))) continue;
  console.log(`  !! missing: ${m[1]}  →  static/${rel}`);
  missing++;
}

for (const m of source.matchAll(/src:\s*['"`](\/[^'"`\s]+)['"`]/g)) {
  checked++;
  if (fs.existsSync(path.join(appRoot, "static", m[1].replace(/^\//, ""))))
    continue;
  console.log(`  !! missing (static): ${m[1]}`);
  missing++;
}

// Delivered cues are requested through Web Audio and the generated manifest.
const manifestSource = fs.readFileSync(
  path.join(appRoot, "src/game/audioManifest.ts"),
  "utf8",
);
const audioMap = manifestSource.match(/=\s*(\{[\s\S]*?\})\s*as const;/);
if (!audioMap) {
  console.log("  !! could not parse DRAGON_AUDIO in audioManifest.ts");
  missing++;
} else {
  const deliveredFiles = [
    ...audioMap[1].matchAll(
      /["']?([a-z0-9_]+)["']?\s*:\s*["']([^"']+\.(?:wav|ogg|mp3|m4a))["']/g,
    ),
  ].map((m) => m[2]);
  for (const file of deliveredFiles) {
    checked++;
    if (fs.existsSync(path.join(appRoot, "static/assets/audio/dragon", file)))
      continue;
    console.log(
      `  !! missing (audio): ${file}  →  static/assets/audio/dragon/${file}`,
    );
    missing++;
  }
}

// ── the fonts, which are declared in app.html and nowhere else ─────────────
//
// Same failure shape as the sound files above: a @font-face whose src 404s does
// not throw, it silently falls back — and the fallback is a system sans, which
// is something certification flags.
const appHtml = fs.readFileSync(path.join(appRoot, "src/app.html"), "utf8");
for (const m of appHtml.matchAll(
  /%sveltekit\.assets%\/([^'"\s)]+\.(?:ttf|otf|woff2?))/g,
)) {
  checked++;
  if (fs.existsSync(path.join(appRoot, "static", m[1]))) continue;
  console.log(`  !! missing (font): ${m[1]}  →  static/${m[1]}`);
  missing++;
}

console.log(
  missing === 0
    ? `OK: all ${checked} asset paths resolve`
    : `${missing} of ${checked} asset path(s) missing`,
);
process.exit(missing === 0 ? 0 : 1);
