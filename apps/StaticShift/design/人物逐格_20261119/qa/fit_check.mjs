// Static Shift 11-19: does the swap rig (idle t = 0) -> drawing 0 jump? Ticker stopped, the same figure
// rendered both ways at the same instant, two full screenshots (pixel-compared by fit_check.py).
//   BB_BASE=http://localhost:3038 node fit_check.mjs <WxH> <dj|host> [book]
import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';

const [size, who = 'dj', book = '12'] = process.argv.slice(2);
const [VW, VH] = size.split('x').map(Number);
const mobile = VW < 700 && VH > VW;
const out = path.join('/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/人物逐格_20261119/qa/out', `fit_${size}_${who}`);
mkdirSync(out, { recursive: true });
const preload =
	readFileSync('/Users/stone/stake-engine/dist/staticshift-reelstart1119/stub-data.js', 'utf8') + ';\n' +
	readFileSync('/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/playtest_stub.js', 'utf8');
const p = await open({ size, out, preload, query: `rgs_url=stub.local&sessionID=playtest&currency=USD&device=${mobile ? 'mobile' : 'desktop'}&forceBook=${book}` });
const shot = async (name) => { const { data } = await p.send('Page.captureScreenshot', { format: 'png' }, p.sessionId); writeFileSync(path.join(out, name), Buffer.from(data, 'base64')); };
await p.waitFor('!!window.__PIXI_APP__', 240);
await sleep(9000);
await p.click(VW / 2, VH / 2);
await sleep(5000);
if (who === 'host') {
	// the host only stands beside the board in the free game: spin a trigger book and click through its intro
	await p.space();
	for (let i = 0; i < 60; i++) {
		await sleep(1000);
		const inFree = await p.evaluate(`(() => { const f = (window.__ssCast || {})['ss-cast-host']; return !!(f && !f.view.destroyed && f.view.parent && f.current() === 'idle' && window.__PIXI_APP__.stage.getBounds && f.view.getBounds().height > 300); })()`);
		if (inFree && i > 12) break;
		if (i % 3 === 2) await p.click(VW / 2, VH / 2);
	}
	await sleep(1500);
}
const ok = await p.evaluate(`(() => { const f = (window.__ssCast || {})['ss-cast-${who}']; if (!f) return Object.keys(window.__ssCast || {}).join(',');
	const app = window.__PIXI_APP__; app.ticker.stop();
	const e = f.state.setAnimation(0, 'idle', true); e.mixDuration = 0; f.lastMs = null; f.update(performance.now()); app.render(); return 'ok'; })()`);
console.log('figure', ok);
await sleep(300);
const grab = async (name) => { const r = await p.evaluate(`(() => { const f = window.__ssCast['ss-cast-${who}']; const app = window.__PIXI_APP__;
	const b = f.view.getBounds(); const cv = app.renderer.extract.canvas({ target: f.view, resolution: 1 });
	return { x: b.x, y: b.y, w: b.width, h: b.height, png: cv.toDataURL('image/png') }; })()`);
	writeFileSync(path.join(out, name + '.png'), Buffer.from(r.png.split(',')[1], 'base64')); delete r.png; return r; };
const A = await grab('view_rig_idle0');
await shot('rig_idle0.png');
await p.evaluate(`(() => { const f = window.__ssCast['ss-cast-${who}']; f.play('win_big', ['win_big_end', 'idle']); window.__PIXI_APP__.render(); return f.bigDrawing(); })()`);
await sleep(300);
const B = await grab('view_drawing0');
await shot('drawing0.png');
writeFileSync(path.join(out, 'bounds.json'), JSON.stringify({ A, B }));
console.log('bounds', JSON.stringify({ A, B }));
console.log('problems', JSON.stringify([...new Set(p.problems)].map((x) => x.slice(0, 160))));
p.cleanup(); process.exit(0);
