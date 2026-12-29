// Reel FX v1 port (2026-12-21): buy LOCKDOWN with turbo on and measure every free spin's reel stops, so the
// free-game turbo profile (landing overshoot only, the feature's own one-reel-at-a-time cadence) is checked in
// the real game. Bonus-buy steps copied from ../review_1127/tools/paid-buy.mjs.
//
//   BB_BASE=http://localhost:4198 node fg_turbo.mjs <out dir> [normal|turbo]
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { open, sleep } from '../review_1127/tools/cdp_lib.mjs';
import { boot, scene } from '../review_1127/tools/boot.mjs';

const [out, mode = 'turbo'] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const p = await open({ size: '1280x800', out, params: 'currency=USD&lang=en' });
let t0 = 0;
let lastShot = 0;
p.on('Page.screencastFrame', (r, sid) => {
	p.send('Page.screencastFrameAck', { sessionId: r.sessionId }, sid).catch(() => {});
	if (t0 && Date.now() - lastShot > 45) {
		lastShot = Date.now();
		writeFileSync(path.join(out, `f_${String(Date.now() - t0).padStart(6, '0')}.jpg`), Buffer.from(r.data, 'base64'));
	}
});
try {
	await boot(p);
	if (mode === 'turbo') await p.evaluate('window.__HM_TURBO__ && window.__HM_TURBO__(true)');
	await sleep(600);
	await p.evaluate(`(() => {
		window.__STOPS__ = []; let prev = null, t = 0;
		const tick = () => {
			const reels = window.__HM_REELS__ ? window.__HM_REELS__() : [];
			const now = performance.now();
			const spinning = reels.map((r) => r.motion === 'spinning');
			if (prev) {
				if (spinning.some(Boolean) && !prev.some(Boolean)) {
					t = now;
					const g = window.__HM_GAME__();
					window.__STOPS__.push({ game: g.gameType, turbo: g.isTurbo, types: reels.map((r) => r.spinType), at: [] });
				}
				const row = window.__STOPS__[window.__STOPS__.length - 1];
				if (row) reels.forEach((r, i) => { if (prev[i] && !spinning[i] && row.at[i] === undefined) row.at[i] = Math.round(now - t); });
			}
			prev = spinning;
			requestAnimationFrame(tick);
		};
		requestAnimationFrame(tick);
		return true;
	})()`);
	if (process.env.GUARD) await p.inject(new URL('./edge_guard.js', import.meta.url).pathname);
	await p.send('Page.startScreencast', { format: 'jpeg', quality: 70, maxWidth: 960, everyNthFrame: 1 }, p.sessionId);
	const a = (await p.evaluate(scene)).find((x) => x.file.includes('/buybonus_plate.png'));
	if (!a) throw Error('buy plate missing');
	await p.click(a.x, a.y);
	await sleep(900);
	const b = await p.evaluate(`(()=>{for(const e of document.querySelectorAll('.card')){if(!e.innerText.includes('LOCKDOWN'))continue;const b=e.querySelector('button:not(:disabled)');if(!b)continue;const r=b.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;if(r.width&&x>0&&x<innerWidth&&y>0&&y<innerHeight&&b.contains(document.elementFromPoint(x,y)))return{x,y}}return null})()`);
	if (!b) throw Error('LOCKDOWN card missing');
	await p.click(b.x, b.y);
	await sleep(700);
	const conf = await p.evaluate(`(()=>{for(const e of document.querySelectorAll('[data-test="confirm-button"]')){const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;if(r.width&&x>0&&x<innerWidth&&y>0&&y<innerHeight&&e.contains(document.elementFromPoint(x,y)))return{x,y}}return null})()`);
	if (!conf) throw Error('confirm missing');
	// FORCE=<book id> plays a chosen BONUS book (e.g. 6 = fullBeam in the stub catalogue: many landing Wilds)
	if (process.env.FORCE) await p.evaluate(`__stub.force(${Number(process.env.FORCE)})`);
	const before = await p.evaluate('__stub.stats()');
	t0 = Date.now();
	await p.click(conf.x, conf.y);
	let last = Date.now();
	let settled = false;
	while (Date.now() - t0 < 240000) {
		const s = await p.evaluate('__stub.stats()');
		const idle = await p.evaluate(`(() => { const g = window.__HM_GAME__(); const r = window.__HM_REELS__(); return g.gameType === 'basegame' && r.every((x) => x.motion === 'stopped'); })()`);
		if (mode === 'turbo') await p.evaluate('window.__HM_GAME__().isTurbo || window.__HM_TURBO__(true)');
		const sawFg = await p.evaluate(`(window.__STOPS__ || []).some((r) => r.game === 'freegame')`);
		if (s.rounds === before.rounds + 1 && idle && sawFg && Date.now() - t0 > 8000) { settled = true; break; }
		if (Date.now() - last > 6000) { await p.click(p.vw / 2, p.vh * 0.42); last = Date.now(); }
		await sleep(400);
	}
	await sleep(1500);
	const rows = JSON.parse(await p.evaluate('JSON.stringify(window.__STOPS__)'));
	const fg = rows.filter((r) => r.game === 'freegame');
	const lines = fg.map((r, i) => `fg${i} turbo=${r.turbo} types=${r.types.join(',')} stops ${r.at.join(', ')} ms`);
	console.log(`settled=${settled} free spins measured ${fg.length}`);
	console.log(lines.join('\n'));
	const problems = p.problems.filter((s) => !s.startsWith('WARNING'));
	if (problems.length) console.log('problems:\n' + problems.slice(0, 8).join('\n'));
	const edge = process.env.GUARD ? JSON.parse(await p.evaluate('JSON.stringify({ ...window.__EDGE__, lastCells: undefined })')) : null;
	if (edge) console.log(`edge layer: sprites ${edge.layerSprites}, masked-skipped ${edge.maskedSkipped}, on bouncing reels ${edge.onBouncing}, max over ${Math.round(edge.maxOver)} px, textures ${JSON.stringify(edge.srcs).slice(0, 300)}`);
	if (edge) console.log(`edge guard: ${edge.frames} frames, ${edge.bouncingFrames} while a reel bounced, ${edge.hits.length} symbol(s) past the board edge, rows on top ${JSON.stringify(edge.rowsSeen)}` + (edge.hits.length ? '\n' + edge.hits.slice(0, 12).map((h) => `  ${h.why} +${h.over}px ${h.src} on reel ${h.reel + 1}${h.row != null ? ' row ' + h.row : ''}, reels ${h.motions}`).join('\n') : ''));
	const land = JSON.parse(await p.evaluate('JSON.stringify(window.__HM_LAND__ || null)'));
	if (land) console.log(`landing squash: ${land.fresh} landings started, ${land.continued} remounts carried on (each was a restart before 12-21)`);
	if (edge) console.log(`land acts: ${edge.switches} masked->top layer switches (frame before>after ${JSON.stringify(edge.switchPairs)}), ${edge.restarts.length} restarted` + (edge.restarts.length ? ' ' + JSON.stringify(edge.restarts.slice(0, 6)) : ''));
	if (edge) edge.edgeMoments = edge.edgeMoments.map((m) => ({ ...m, ms: m.at - t0 }));
	writeFileSync(path.join(out, 'result.json'), JSON.stringify({ settled, rows, problems, edge }, null, 1));
} finally {
	await p.send('Page.stopScreencast', {}, p.sessionId).catch(() => {});
	p.cleanup();
}
process.exit(0);
