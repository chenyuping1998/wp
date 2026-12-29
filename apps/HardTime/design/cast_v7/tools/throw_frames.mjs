//   BB_BASE=http://localhost:4197 OUT=<dir> node design/cast_v7/tools/throw_frames.mjs <size> <prisoner|digger|bruiser> <book> <x1|turbo> [step ms=60] [frames=20] [slow=12]
// One real base-game win in slow motion (the page's own clock runs `slow` times slower), photographed every `step` game ms from the
// moment the figure starts to throw: is the thing in the hand at the release, does it leave from there, do the cells light as it passes.
import { open, sleep } from '../../qa/review_1127/tools/cdp_lib.mjs';
import { boot } from '../../qa/review_1127/tools/boot.mjs';
const [size, who, book, turbo, step = 60, frames = 20, slow = 12] = process.argv.slice(2);
// he is already picked (the pick screen would stand in the way), so the round is his own mode's: <book> is a book of that mode
const preload = `(() => { try { localStorage.setItem('hardTime.inmate', '${who}'); } catch {} const now = performance.now.bind(performance), set = window.setTimeout.bind(window), raf = window.requestAnimationFrame.bind(window);
  let k = 1, base = 0, real = 0; const t = () => base + (now() - real) / k; performance.now = t; window.__SLOW__ = (n) => { base = t(); real = now(); k = n; };
  window.setTimeout = (f, ms = 0, ...a) => set(f, ms * k, ...a); window.requestAnimationFrame = (f) => raf(() => f(t())); window.__SND__ = [];
  const play = AudioBufferSourceNode.prototype.start; AudioBufferSourceNode.prototype.start = function (...a) { window.__SND__.push([Math.round(t()), +this.playbackRate.value.toFixed(3), +(this.buffer?.duration ?? 0).toFixed(2)]); return play.apply(this, a); }; })()`;
const p = await open({ size, out: process.env.OUT, params: `currency=USD&lang=en&inmate=${who}`, preload });
try {
  await boot(p); await sleep(1500);
  await p.evaluate(`window.__HM_TURBO__(${turbo === 'turbo'}); window.__SND__.length = 0; __stub.force(${book});
    // the clock slows in the very call that starts the throw, so the game's own waits are slowed with it
    window.__T0__ = 0; Object.defineProperty(window, '__HM_THROW__', { configurable: true, get: () => window.__T0__, set: (v) => { window.__SLOW__(${slow}); window.__T0__ = v; } }); (() => { const app = window.__PIXI_APP__, find = (o) => { if (o.label === 'ht-cast-${who}') return o; for (const c of o.children || []) { const r = find(c); if (r) return r; } return null; };
      const v = find(app.stage); window.__CAST__ = v && { x: v.x, y: v.y, s: v.scale.x }; })(); true`);
  await p.space();
  if (!await p.waitFor('window.__T0__ > 0', 200, 25)) throw new Error('no throw');
  const log = [];
  for (let i = 0; i < +frames; i++) {
    await p.waitFor(`performance.now() - window.__T0__ >= ${i * step}`, 4000, 5);
    const a = await p.evaluate('Math.round(performance.now() - window.__T0__)'); await p.css(`${size}_${who}_${turbo}_${String(i).padStart(2, '0')}`); const b = await p.evaluate('Math.round(performance.now() - window.__T0__)'); log.push(`${i}:${a}-${b}`);
  }
  await p.evaluate('window.__SLOW__(1); true'); await sleep(2500);
  console.log(size, who, turbo, 'shots at ms', log.join(' ')); console.log('released at', await p.evaluate('Math.round((window.__HM_RELEASE__ ?? 0) - window.__T0__)'), 'cast', JSON.stringify(await p.evaluate('window.__CAST__')));
  console.log('sounds', JSON.stringify((await p.evaluate('window.__SND__.map(([t, r, d]) => [t - Math.round(window.__T0__), r, d])')))); console.log(p.problems.filter((s) => !s.startsWith('WARN')).slice(0, 6));
} finally { p.cleanup(); }
