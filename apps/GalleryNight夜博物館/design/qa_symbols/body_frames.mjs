// Offline frames of the framed symbols' win / idle / land acts, with the body mesh (2026-11-23).
//   node --experimental-strip-types design/qa_symbols/body_frames.mjs <out.json> [phase=win] [ids=h1,h2,...] [times=...]
// Runs the game's own src/game/SymbolGesture.ts and symbolBody.ts, and writes per frame
// the content group's matrix, every part's matrix (pixi pivot/position/rotation/skew/scale)
// and the body's deformed grid; body_sheet.py draws them.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const G = await import(pathToFileURL(path.join(app, 'src/game/SymbolGesture.ts')).href);
const B = await import(pathToFileURL(path.join(app, 'src/game/symbolBody.ts')).href);
const manifest = JSON.parse(fs.readFileSync(path.join(app, 'src/game/artBriefSymbols.json'), 'utf8'));
const bodies = JSON.parse(fs.readFileSync(path.join(app, 'src/game/symbolBodies.json'), 'utf8')).bodies;
const [out, phase = 'win', idsArg, timesArg] = process.argv.slice(2);
const ids = idsArg ? idsArg.split(',') : Object.keys(bodies);
const DEFAULT_TIMES = { win: [0, 100, 200, 330, 450, 560, 660, 780, 970], land: [0, 60, 100, 140, 180, 240], idle: [0, 0.2, 0.35, 0.5, 0.65, 0.8, 1] };
const times = timesArg ? timesArg.split(',').map(Number) : DEFAULT_TIMES[phase];

/** pixi's local matrix: pivot, position, rotation, skew.x, scale */
const mat = (pivot, pos, rot, skewX, sx, sy) => {
  const a = Math.cos(rot) * sx;
  const b = Math.sin(rot) * sx;
  const c = -Math.sin(rot - skewX) * sy;
  const d = Math.cos(rot - skewX) * sy;
  return [a, b, c, d, pos[0] - (pivot[0] * a + pivot[1] * c), pos[1] - (pivot[0] * b + pivot[1] * d)];
};

const frames = [];
for (const id of ids) {
  const rig = manifest.rigs[id];
  const spec = bodies[id];
  const bodyIdx = spec ? rig.parts.findIndex((p) => p.file.endsWith(spec.part)) : -1;
  const grid = B.bodyGrid();
  const rest = grid.positions.slice();
  const weights = spec ? B.bodyWeights(spec, rest) : null;
  for (const t of times) {
    const pose =
      phase === 'idle' ? G.symbolIdleGesture(manifest.theme, id, rig, t)
      : phase === 'land' ? G.symbolLandGesture(manifest.theme, id, rig, t)
      : G.symbolGesture(manifest.theme, id, rig, t);
    const group = mat([256, 480], [256, 480 + pose.group.dy], pose.group.rotation, 0, 1, 1);
    const bent = spec && !B.isRestBody(pose.body);
    const parts = rig.parts.map((p, i) => {
      const m = pose.parts[i];
      const mv = bent && i !== bodyIdx ? B.bodyPointMove(spec, p.pivot[0], p.pivot[1], pose.body, p.motion === 'eyes' ? 1 : 0.2) : { dx: 0, dy: 0, rotation: 0 };
      const o = { file: p.file, alpha: m.alpha, m: mat(p.pivot, [p.pivot[0] + m.dx + mv.dx, p.pivot[1] + m.dy + mv.dy], m.rotation + mv.rotation, m.skew, m.sx, m.sy) };
      if (i === bodyIdx) {
        const pos = new Float32Array(rest.length);
        B.deformBody(spec, weights, rest, pose.body, pos);
        o.mesh = { pos: Array.from(pos, (v) => +v.toFixed(2)), uvs: Array.from(grid.uvs), tris: Array.from(grid.indices) };
      }
      return o;
    });
    frames.push({ id, t, label: `${id} ${phase} ${t}`, plate: rig.plate, frame: rig.frame, polygon: rig.polygon, group, parts, body: pose.body });
  }
}
fs.writeFileSync(out, JSON.stringify({ frames, cols: times.length }));
console.log(out, frames.length, 'frames');
