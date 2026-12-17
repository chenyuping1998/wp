// Samples src/game/SymbolGesture.ts for every rig (win: 0..970ms, idle: u 0..1)
// and writes poses.json to the OS temp folder (previews are not kept in the
// project, wp/AGENTS.md); render_gestures.py turns it into contact sheets. Usage: node --experimental-strip-types design/qa_symbols/sample_gestures.mjs [appDir]
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
import os from 'node:os';
const app = path.resolve(process.argv[2] ?? path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..'));
const { symbolGesture, symbolIdleGesture, symbolLandGesture } = await import(pathToFileURL(path.join(app, 'src/game/SymbolGesture.ts')).href);
const manifest = JSON.parse(fs.readFileSync(path.join(app, 'src/game/artBriefSymbols.json'), 'utf8'));
const N = 13;
const out = { theme: manifest.theme, rigs: {} };
for (const [id, rig] of Object.entries(manifest.rigs)) {
  const win = [], idle = [], land = [];
  for (let i = 0; i < N; i++) {
    win.push(symbolGesture(manifest.theme, id, rig, (970 * i) / (N - 1)));
    idle.push(symbolIdleGesture(manifest.theme, id, rig, i / (N - 1)));
    land.push(symbolLandGesture(manifest.theme, id, rig, (240 * i) / (N - 1)));
  }
  out.rigs[id] = { rig, win, idle, land };
}
const outDir = path.join(os.tmpdir(), 'symbol_qa', manifest.theme);
fs.mkdirSync(outDir, { recursive: true });
const dst = path.join(outDir, 'poses.json');
fs.writeFileSync(dst, JSON.stringify(out));
// ends must be exactly the rest pose (the stack swaps with the flat sprite there)
let bad = 0;
for (const [id, r] of Object.entries(out.rigs)) for (const seq of [r.win, r.idle, r.land]) for (const pose of [seq[0], seq[N - 1]]) {
  const g = pose.group; if (Math.abs(g.rotation) > 1e-9 || Math.abs(g.dy) > 1e-9) { bad++; console.log('group not at rest', id); }
  pose.parts.forEach((m, i) => { const eyes = r.rig.parts[i].motion === 'eyes';
    if (Math.abs(m.rotation) + Math.abs(m.skew) + Math.abs(m.dx) + Math.abs(m.dy) + Math.abs(m.sx - 1) + Math.abs(m.sy - 1) > 1e-9 || Math.abs(m.alpha - (eyes ? 0 : 1)) > 1e-9) { bad++; console.log('part not at rest', id, i); } });
}
console.log(out.theme, Object.keys(out.rigs).length, 'rigs sampled;', bad, 'rest-pose problems');
process.exit(bad ? 1 : 0);
