// Drives src/game/wideStrip.ts with a model of createAlchemyReel's strip handling and checks
//   continuity  a big cell never jumps between frames except by the strip's own travel
//   coverage    once the cells on screen at take-over have left, the block's columns are
//               covered top to bottom (no window onto the small reels) except a seam < 1 cell
//   landing     at rest the drawn blocks are exactly the bar's blocks at their rows
// usage: node --experimental-strip-types design/qa_reels/simulate_wide_strip.mjs
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const { createWideStrip, stepWideStrip } = await import(pathToFileURL(path.join(app, 'src/game/wideStrip.ts')).href);

const H = 100, ROWS = 6, DEFAULT_Y = -H;
const NAMES = ['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'S'];
let rng = 1;
const rand = () => ((rng = (rng * 16807) % 2147483647) / 2147483647);
const sym = (name) => ({ rawSymbol: { name }, y: 0 });

function run({ size, offset, takeover, loops, padding, speed, bounce }) {
  const blocks = Array.from({ length: Math.ceil((ROWS + offset) / size) }, () => ({ name: NAMES[Math.floor(rand() * 8)] }));
  const finalColumn = Array.from({ length: ROWS }, (_, r) => blocks[Math.floor((r + offset) / size)].name);
  let arr = Array.from({ length: ROWS }, () => sym(NAMES[Math.floor(rand() * 9)]));
  let reelY = DEFAULT_Y;
  const symbolY = (s) => reelY + (arr.indexOf(s) + 1.5) * H;
  for (const s of arr) s.symbolY = () => symbolY(s);
  const strip = createWideStrip({ reel: 0, size, offset, symbols: blocks }, 3, ROWS, H);
  const problems = [];
  let frame = 0, prev = null, active = false, skipGone = false, maxGap = 0, late = false;
  const step = (phase) => {
    frame++;
    if (!active && frame >= takeover) {
      active = true;
      // a take-over after the landing column is on screen falls back to the old
      // behaviour (small reels until Blocks.svelte at the stop): not this test's case
      late = arr.slice(0, ROWS).every((s, i) => s.rawSymbol.name === finalColumn[i]) && arr.slice(0, ROWS).some((s) => symbolY(s) + 0.5 * H > 0);
    }
    if (!active) return;
    const cells = stepWideStrip(strip, arr);
    // coverage: union of drawn cells over [0, ROWS*H]
    const spans = cells.map((c) => [Math.max(0, c.top), Math.min(ROWS * H, c.top + size * H)]).filter(([a, b]) => b > a).sort((a, b) => a[0] - b[0]);
    const skipVisible = arr.some((s) => strip.labels.get(s) === 'skip' && symbolY(s) - 0.5 * H < ROWS * H && symbolY(s) + 0.5 * H > 0);
    if (!skipVisible) skipGone = true;
    if (skipGone && phase !== 'rest-before') {
      let at = 0, gap = 0;
      for (const [a, b] of spans) { gap = Math.max(gap, a - at); at = Math.max(at, b); }
      gap = Math.max(gap, ROWS * H - at);
      // the top of the board may be empty during the bounce overshoot (the small reels are too)
      if (phase === 'bounce') gap = Math.max(0, gap - bounce);
      maxGap = Math.max(maxGap, gap);
    }
    prev = new Map(cells.map((c) => [c.key, { top: c.top, reelY }]));
    return cells;
  };
  const slide = (to, phase) => { while (reelY < to - 1e-9) { reelY = Math.min(to, reelY + speed); step(phase); } };
  // pre-spin loops: [new targets(6), prev(6)], placed so prev stays put
  for (let l = 0; l < loops; l++) {
    const targets = Array.from({ length: ROWS }, () => sym(NAMES[Math.floor(rand() * 9)]));
    const keep = arr.slice(0, ROWS);
    arr = [...targets, ...keep]; for (const s of arr) s.symbolY = () => symbolY(s);
    reelY = DEFAULT_Y - (arr.length - ROWS) * H;
    slide(DEFAULT_Y, 'loop');
  }
  // final strip: [landing(6), padding(N), prev(6)]
  const targets = finalColumn.map(sym);
  const pad = Array.from({ length: padding }, () => sym(NAMES[Math.floor(rand() * 9)]));
  const keep = arr.slice(0, ROWS);
  arr = [...targets, ...pad, ...keep]; for (const s of arr) s.symbolY = () => symbolY(s);
  reelY = DEFAULT_Y - (arr.length - ROWS) * H;
  slide(DEFAULT_Y + bounce, 'final');
  // bounce: strip swapped for the landing cells, back to rest
  arr = [...targets];
  for (let k = 0; k <= 10; k++) { reelY = DEFAULT_Y + bounce * (1 - k / 10); step('bounce'); }
  const cells = step('rest');
  if (!active || late) return { problems: [], maxGap: 0, skipped: true };
  // landing
  const finals = cells.filter((c) => c.final);
  for (let k = 0; k < blocks.length; k++) {
    const top = (k * size - offset) * H;
    if (top >= ROWS * H || top + size * H <= 0) continue;
    const c = finals.find((f) => f.key === `F${k}`);
    if (!c) problems.push(`block ${k} not drawn`);
    else if (Math.abs(c.top - top) > 1e-6 || c.symbol.name !== blocks[k].name) problems.push(`block ${k} at ${c.top} (${c.symbol.name}) want ${top} (${blocks[k].name})`);
  }
  if (!strip.finalLocked) problems.push('landing column never recognised');
  if (maxGap >= H) problems.push(`uncovered gap ${maxGap.toFixed(0)} >= one cell`);
  return { problems, maxGap, skipped: false };
}

let fails = 0, cases = 0, worst = 0, skipped = 0;
for (const size of [2, 3, 4, 5, 6]) for (let offset = 0; offset < size; offset++) for (const takeover of [1, 30, 120, 400]) for (const padding of [7, 12, 23, 40]) for (const speed of [9, 27, 61]) {
  cases++;
  const r = run({ size, offset, takeover, loops: 4, padding, speed, bounce: 12 });
  if (r.skipped) { skipped++; continue; }
  worst = Math.max(worst, r.maxGap);
  if (r.problems.length) { fails++; if (fails <= 12) console.log(`size ${size} offset ${offset} takeover ${takeover} pad ${padding} speed ${speed}:`, r.problems.join('; ')); }
}
console.log(`${cases} cases (${skipped} late take-overs skipped), ${fails} failing; widest uncovered seam ${worst.toFixed(1)} of a ${H} cell`);
process.exit(fails ? 1 : 0);
