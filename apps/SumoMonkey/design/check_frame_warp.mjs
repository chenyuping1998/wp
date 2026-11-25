// Build gate (2026-11-24): the drawn moves' warp table (src/game/sumoFrameWarp.json, design/sumo_frames/warp_table.py)
// must have been built from the atlases this build ships — same drawing order per move — and carry every pair of
// neighbouring drawings both ways, except the swap into the shiko's and the salt's cue drawing (stomp landing, throw:
// a snap on purpose). A stale table would only fall back to hard swaps, but it would do so silently: fail here.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const meta = JSON.parse(readFileSync(new URL('../src/game/sumoFramesMeta.json', import.meta.url)));
const table = JSON.parse(readFileSync(new URL('../src/game/sumoFrameWarp.json', import.meta.url)));
let n = 0;
for (const [key, m] of Object.entries(meta)) {
  const e = table[key];
  assert.ok(e, `${key}: no warp table — run design/sumo_frames/warp_table.py`);
  assert.deepEqual(e.order, m.order, `${key}: warp table built from another drawing order — re-run design/sumo_frames/warp_table.py`);
  const paths = m.segments ? Object.values(m.segments) : [m.order];
  const move = key.split('_')[1];
  const snap = (move === 'shiko' || move === 'salt') && m.cue > 0 ? [m.order[m.cue - 1], m.order[m.cue]] : null;
  for (const p of paths) for (let i = 0; i + 1 < p.length; i++) {
    const [a, b] = [p[i], p[i + 1]];
    if (a === b || (snap && ((a === snap[0] && b === snap[1]) || (a === snap[1] && b === snap[0])))) continue;
    // a pair dropped by warp_table.py's measurement (its warp jumped more than v36's lean) keeps the lean instead
    const dropped = (e.dropped ?? []).some((d) => d === `${a}>${b}` || d === `${b}>${a}`);
    if (dropped) continue;
    for (const k of [`${a}>${b}`, `${b}>${a}`]) { assert.ok(e.pairs[k], `${key}: no warp for ${k}`); n++; }
  }
  const expect = e.grid[0] * e.grid[1] * 2;
  for (const [k, v] of Object.entries(e.pairs)) assert.equal(Buffer.from(v, 'base64').length, expect, `${key} ${k}: wrong mesh size`);
}
console.log(`check_frame_warp: ${n} warps match the atlases`);
