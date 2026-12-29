// Reel FX v1 port (2026-12-21): record what one spin looks like, frame by frame, and when each reel lands.
//
// Headless Chrome + the playtest shell's fake RGS (the browser pane does not repaint reliably, memory
// hidden-pane-throttles). For every spin it keeps the screencast frames from the key press to 2.6 s after,
// named by their offset in ms, and the moment each reel stops leaving 'spinning' (the __HM_REELS__ probe,
// ?hmdebug=1).
//
// Usage:
//   BB_BASE=http://localhost:4198 node spin_capture.mjs <out dir> <label> [normal|turbo] [spins] [extra query]
//   e.g. extra query "spinlight=warm" or "forceBook=11" (BASE scatter3 -> a teased reel)
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { open, sleep } from '../review_1127/tools/cdp_lib.mjs';
import { boot } from '../review_1127/tools/boot.mjs';

const [out, label, mode = 'normal', spinsArg = '2', extra = ''] = process.argv.slice(2);
const SPINS = Number(spinsArg);
const CAP = Number(process.env.CAP_MS || 2600);
const size = process.env.SIZE || '1280x800';
const dir = path.join(out, label);
mkdirSync(dir, { recursive: true });

const p = await open({ size, out: dir, params: `currency=USD&lang=en&${extra}` });
const result = { label, mode, size, extra, spins: [] };
try {
	await boot(p);
	if (mode === 'turbo') await p.evaluate('window.__HM_TURBO__ && window.__HM_TURBO__(true)');
	if (process.env.GUARD) await p.inject(new URL('./edge_guard.js', import.meta.url).pathname);
	await sleep(800);
	// per-frame sampler: when each reel leaves 'spinning', relative to the press (set by the press below)
	await p.evaluate(`(() => {
		window.__FX__ = { press: 0, stops: [], first: -1, prev: null };
		const tick = () => {
			const f = window.__FX__;
			const reels = window.__HM_REELS__ ? window.__HM_REELS__() : [];
			const spinning = reels.map((r) => r.motion === 'spinning');
			const now = performance.now();
			if (f.press && f.prev) {
				if (f.first < 0 && spinning.some(Boolean)) f.first = Math.round(now - f.press);
				reels.forEach((r, i) => { if (f.prev[i] && !spinning[i] && f.stops[i] === undefined) f.stops[i] = Math.round(now - f.press); });
			}
			f.prev = spinning;
			f.types = reels.map((r) => r.spinType);
			requestAnimationFrame(tick);
		};
		requestAnimationFrame(tick);
		return true;
	})()`);
	for (let s = 0; s < SPINS; s++) {
		await p.waitFor(`(() => { const r = window.__HM_REELS__(); return r.every((x) => x.motion === 'stopped'); })()`, 120, 250);
		await sleep(1500);
		const frames = [];
		const off = p.on('Page.screencastFrame', (prm, sid) => {
			frames.push({ data: prm.data, t: prm.metadata.timestamp * 1000 });
			p.send('Page.screencastFrameAck', { sessionId: prm.sessionId }, sid).catch(() => {});
		});
		await p.send('Page.startScreencast', { format: 'jpeg', quality: 70, maxWidth: 960, everyNthFrame: 1 }, p.sessionId);
		await sleep(300);
		await p.evaluate('window.__FX__.press = 0; window.__FX__.stops = []; window.__FX__.first = -1; true');
		const pressWall = Date.now();
		// PRESS_XY=x,y presses the spin button with the mouse instead of the space bar (checks the button's own press)
		const xy = process.env.PRESS_XY ? process.env.PRESS_XY.split(',').map(Number) : null;
		if (xy) {
			await p.mouse('mouseMoved', xy[0], xy[1], { button: 'none' });
			await p.mouse('mousePressed', xy[0], xy[1]);
		} else await p.keyEv('keyDown');
		await p.evaluate('window.__FX__.press = performance.now(); true');
		await sleep(xy ? 140 : 50);
		if (xy) await p.mouse('mouseReleased', xy[0], xy[1]);
		else await p.keyEv('keyUp');
		await sleep(CAP);
		await p.send('Page.stopScreencast', {}, p.sessionId);
		off();
		const fx = await p.evaluate('JSON.stringify({ stops: window.__FX__.stops, first: window.__FX__.first, types: window.__FX__.types, game: window.__HM_GAME__() })').then(JSON.parse);
		const sdir = path.join(dir, `spin${s}`);
		mkdirSync(sdir, { recursive: true });
		const kept = [];
		for (const f of frames) {
			const ms = Math.round(f.t - pressWall);
			if (ms < -200 || ms > CAP) continue;
			const name = `f${String(ms + 1000).padStart(5, '0')}.jpg`; // +1000 so negative offsets sort
			writeFileSync(path.join(sdir, name), Buffer.from(f.data, 'base64'));
			kept.push(ms);
		}
		result.spins.push({ ...fx, frames: kept.length, frameMs: kept });
		console.log(`${label} spin${s} ${mode}: first move ${fx.first} ms, stops ${fx.stops.join(', ')} ms, types ${fx.types?.join(',')}, frames ${kept.length}`);
	}
	if (process.env.GUARD) {
		const edge = JSON.parse(await p.evaluate('JSON.stringify({ ...window.__EDGE__, lastCells: undefined })'));
		result.edge = edge;
		const land = JSON.parse(await p.evaluate('JSON.stringify(window.__HM_LAND__ || null)'));
		if (land) console.log(`landing squash: ${land.fresh} landings started, ${land.continued} remounts carried on (each was a restart before 12-21)`);
		console.log(`land acts: ${edge.switches} masked->top layer switches (frame before>after ${JSON.stringify(edge.switchPairs)}), ${edge.restarts.length} restarted` + (edge.restarts.length ? ' ' + JSON.stringify(edge.restarts.slice(0, 6)) : ''));
		console.log(`edge guard: ${edge.bouncingFrames} bouncing frames, symbols checked ${edge.onBouncing}, max ${Math.round(edge.maxOver)} px, rows on top ${JSON.stringify(edge.rowsSeen)}, ${edge.hits.length} past the edge`);
	}
	if (p.problems.length) console.log('problems:', p.problems.slice(0, 8).join('\n'));
	result.problems = p.problems;
} finally {
	writeFileSync(path.join(dir, 'result.json'), JSON.stringify(result, null, 1));
	p.cleanup();
}
process.exit(0);
