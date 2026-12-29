// film_spin.mjs (12-14): one forced round filmed at the screencast's full rate, for side-by-side reel motion.
//   BB_BASE=http://127.0.0.1:<port> node film_spin.mjs <out> <WxH> --book=<id> [--secs=3.2] [--q=extra&query] [--turbo]
// Frames: <out>/f_<ms>.jpg (ms from the key press); <out>/index.json.
const BT = '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools';
const { open, sleep } = await import(BT + '/cdp_lib.mjs');
import { writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
const args = process.argv.slice(2);
const out = args[0]; const size = args[1];
const flags = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => { const i = a.indexOf('='); return i < 0 ? [a.slice(2), true] : [a.slice(2, i), a.slice(i + 1)]; }));
const SECS = Number(flags.secs || 3.2);
mkdirSync(out, { recursive: true });
const [VW, VH] = size.split('x').map(Number);
const p = await open({ size, params: 'currency=USD&lang=en' + (flags.q ? '&' + flags.q : ''), out, debug: false });
await p.waitFor('!!document.querySelector("canvas")', 240);
await sleep(Number(flags.settle || 12000));
for (let i = 0; i < 3; i++) { await p.click(VW / 2, VH / 2); await sleep(1500); }
await sleep(3000);
let t0 = 0, on = false; const idx = [];
p.on('Page.screencastFrame', (pr, sid) => {
	p.send('Page.screencastFrameAck', { sessionId: pr.sessionId }, sid).catch(() => {});
	if (!on) return; const ms = Date.now() - t0; if (ms > SECS * 1000) return;
	writeFileSync(path.join(out, `f_${String(ms).padStart(5, '0')}.jpg`), Buffer.from(pr.data, 'base64')); idx.push(ms);
});
await p.send('Page.startScreencast', { format: 'jpeg', quality: 80, maxWidth: VW, maxHeight: VH, everyNthFrame: 1 }, p.sessionId);
for (let r = 0; r < Number(flags.warm || 1); r++) { await p.evaluate(`window.__stub.force(${flags.book}); true`); await p.space(); await sleep(4500); }
await p.evaluate(`window.__stub.force(${flags.book}); true`);
await sleep(600);
t0 = Date.now(); on = true; await p.space();
await sleep(SECS * 1000 + 300); on = false;
await p.send('Page.stopScreencast', {}, p.sessionId).catch(() => {});
writeFileSync(path.join(out, 'index.json'), JSON.stringify(idx));
console.log('frames', idx.length, 'problems', JSON.stringify([...new Set(p.problems)].slice(0, 6)));
p.cleanup(); process.exit(0);
