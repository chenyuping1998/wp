// film_round.mjs (12-14): a whole round at the screencast's rate, for the spin crouch in every situation.
//   BB_BASE=http://127.0.0.1:<port> node film_round.mjs <out> <WxH> [--book=<id>] [--stop] [--hold=<s>] [--secs=<max s>] [--nth=2]
//   --book  force that book for the filmed press (else a random one)
//   --stop  press space again 350 ms after the play call (slam stop)
//   --hold  hold space N s (continuous turbo spins on random books) instead of one press
//   ends 3 s after end-round (or --secs); a centre click after 5 s with no new RGS call (intro / outro cards)
// Frames: <out>/f_<ms>.jpg (ms from the press); <out>/index.json; <out>/calls.json (RGS calls with ms).
const BT = '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools';
const { open, sleep } = await import(BT + '/cdp_lib.mjs');
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
const args = process.argv.slice(2);
const out = args[0]; const size = args[1];
const flags = Object.fromEntries(args.filter((a) => a.startsWith('--')).map((a) => { const i = a.indexOf('='); return i < 0 ? [a.slice(2), true] : [a.slice(2, i), a.slice(i + 1)]; }));
const MAX = Number(flags.secs || 120) * 1000;
mkdirSync(out, { recursive: true });
const [VW, VH] = size.split('x').map(Number);
const p = await open({ size, params: 'currency=USD&lang=en', out, preload: readFileSync(BT + '/preload.js', 'utf8'), debug: false });
await p.waitFor('!!document.querySelector("canvas")', 240);
await sleep(14000);
for (let i = 0; i < 3; i++) { await p.click(VW / 2, VH / 2); await sleep(1500); }
await sleep(4000);
const calls = () => p.evaluate('JSON.stringify(window.__qaCalls || [])').then(JSON.parse);
let t0 = 0, on = false; const idx = [];
p.on('Page.screencastFrame', (pr, sid) => {
	p.send('Page.screencastFrameAck', { sessionId: pr.sessionId }, sid).catch(() => {});
	if (!on) return; const ms = Date.now() - t0;
	writeFileSync(path.join(out, `f_${String(ms).padStart(6, '0')}.jpg`), Buffer.from(pr.data, 'base64')); idx.push(ms);
});
await p.send('Page.startScreencast', { format: 'jpeg', quality: 70, maxWidth: VW, maxHeight: VH, everyNthFrame: Number(flags.nth || 1) }, p.sessionId);
const before = (await calls()).length;
if (flags.book) await p.evaluate(`window.__stub.force(${flags.book}); true`);
await sleep(500);
t0 = Date.now(); on = true;
const log = [];
if (flags.hold) {
	await p.keyEv('keyDown');
	while (Date.now() - t0 < Number(flags.hold) * 1000) await sleep(100);
	await p.keyEv('keyUp'); await sleep(6000);
} else {
	await p.space();
	let last = before, lastT = Date.now(), stopped = false, endT = 0;
	while (Date.now() - t0 < MAX) {
		const c = await calls();
		if (c.length !== last) { last = c.length; lastT = Date.now(); }
		const mine = c.slice(before);
		if (flags.stop && !stopped && mine.some((x) => x.path === '/wallet/play')) { await sleep(350); await p.space(); stopped = true; log.push({ stop: Date.now() - t0 }); }
		if (!endT && mine.some((x) => x.path === '/wallet/end-round')) endT = Date.now();
		if (endT && Date.now() - endT > 3000) break;
		if (!endT && Date.now() - lastT > 5000) { await p.click(VW / 2, VH / 2); lastT = Date.now(); log.push({ click: Date.now() - t0 }); }
		await sleep(100);
	}
}
on = false;
await p.send('Page.stopScreencast', {}, p.sessionId).catch(() => {});
const all = (await calls()).slice(before);
writeFileSync(path.join(out, 'index.json'), JSON.stringify(idx));
writeFileSync(path.join(out, 'calls.json'), JSON.stringify({ calls: all, log }));
console.log('frames', idx.length, 'secs', ((idx.at(-1) || 0) / 1000).toFixed(1), 'plays', all.filter((x) => x.path === '/wallet/play').length,
	'problems', JSON.stringify([...new Set(p.problems.map((s) => s.slice(0, 60)))].slice(0, 6)));
p.cleanup(); process.exit(0);
