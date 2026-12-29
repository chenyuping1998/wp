#!/usr/bin/env node
/**
 * The cards and buttons of the panels are nine-slices (CSS border-image). Where two pieces of one meet, a screen whose px are not whole CSS px can let what is
 * behind through as a faint line. For every panel and every device pixel ratio: the page as it is, and every nine-slice of it once more with nothing written on it,
 * for design/qa_tools/seams.py, which measures along the lines where the pieces meet. At whole ratios it is also taken without the flat colours that lie under the pieces
 * (src/components/ui/_nine.scss): then it has to look the same, or they stand out beyond the painted edge.
 *
 *   node design/qa_tools/seams.mjs --out <folder> [--dpr 1,1.25,1.5,1.75,2,2.625,3] [--sizes 1280x720,412x915] [--only error,confirm,settings,pays,buy,stakes,opening,replay]
 *   python3 design/qa_tools/seams.py <folder>
 *
 * PNG, one set per ratio: `<panel>-<size>@<ratio>.png` with the words, `...bare.png` without, `...with.png` and `...flat.png` without the board, with the flat colours and
 * without them, `...json` where the pieces meet. One headless Chrome. Needs `pnpm dev`.
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { arg, openPage, sizesOf, sleep } from './page.mjs';

const out = path.resolve(arg('out', 'design/qa/seams'));
mkdirSync(out, { recursive: true });
const ratios = arg('dpr', '1,1.25,1.5,1.75,2,2.625,3').split(',').map(Number);
const sizes = sizesOf(arg('sizes', '1280x720,412x915'));
const only = arg('only', 'error,confirm,settings,pays,buy,stakes,opening,replay').split(',');
const page = await openPage({ seconds: 240 + ratios.length * sizes.length * only.length * 12 });

/** every nine-slice in the window: its box, and how thick its frame is drawn; then nothing is seen of what is on them */
const LOOK = `(() => {
	const found = [];
	for (const el of document.querySelectorAll('body *')) {
		const style = getComputedStyle(el);
		if (style.borderImageSource === 'none' || style.visibility === 'hidden') continue;
		const box = el.getBoundingClientRect();
		if (box.width < 8 || box.height < 8 || box.bottom < 0 || box.top > innerHeight || box.right < 0 || box.left > innerWidth || !el.checkVisibility({ opacityProperty: true })) continue;
		const borders = ['Top', 'Right', 'Bottom', 'Left'].map((side) => parseFloat(style['border' + side + 'Width']));
		const said = style.borderImageWidth.split(' ');
		const [t, r = t, b = t, l = r] = said;
		const px = [t, r, b, l].map((one, n) => (one.endsWith('px') ? parseFloat(one) : one === 'auto' ? borders[n] : parseFloat(one) * borders[n]));
		const fit = Math.min(1, box.height / (px[0] + px[2]), box.width / (px[1] + px[3]));
		found.push({ what: el.tagName.toLowerCase() + '.' + [...el.classList].filter((name) => !/^s(velte)?-/.test(name)).join('.'), x: box.x, y: box.y, width: box.width, height: box.height, frame: px.map((v) => v * fit) });
		el.dataset.seam = '';
	}
	return found;
})()`;
const HIDE = '[data-seam] * { visibility: hidden !important } [data-seam] [data-seam] { visibility: visible !important } [data-seam] { color: transparent !important } * { caret-color: transparent !important }';

const panel = (modal) => page.run(`(window.__LAKE_PANEL__(${JSON.stringify(modal)}), 1)`);
const mouse = (type, x, y) => page.cdp('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: type === 'mouseMoved' ? 0 : 1 });
const OPEN = {
	error: () => panel({ name: 'error', error: 'Failed to fetch' }),
	settings: () => panel({ name: 'settings' }),
	pays: () => panel({ name: 'payTable' }),
	buy: () => panel({ name: 'buyBonus' }),
	confirm: async () => {
		await panel({ name: 'buyBonus' });
		await sleep(700);
		await page.run(`([...document.querySelectorAll('.ticket button')].at(1).click(), 1)`);
	},
	stakes: async () => {
		const [x, y] = await page.run(`(() => {
			const app = window.__ef.stateApp.pixiApplication, k = app.canvas.getBoundingClientRect().width / app.screen.width, found = [];
			const walk = (n) => { if (!n.visible) return; if (n.label === 'bar:bet') { const b = n.getBounds(); found.push([(b.x + b.width / 2) * k, (b.y + b.height / 2) * k]); } (n.children ?? []).forEach(walk); };
			walk(app.stage);
			return found[0];
		})()`);
		for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await mouse(type, x, y);
		await mouse('mouseMoved', 4, 200);
	},
};
const save = async (file) => writeFileSync(path.join(out, file), Buffer.from((await page.cdp('Page.captureScreenshot', { format: 'png' })).data, 'base64'));
const take = async (name) => {
	const pieces = await page.run(LOOK);
	await save(`${name}.png`);
	await page.run(`(() => { const style = document.createElement('style'); style.id = 'seams'; style.textContent = ${JSON.stringify(HIDE)}; document.head.append(style); return 1; })()`);
	await sleep(120);
	await save(`${name}.bare.png`);
	if (Number.isInteger(+name.split('@')[1])) {
		// without the board: it moves
		const dress = (what) => page.run(`(document.querySelectorAll('canvas').forEach((el) => (el.style.visibility = ${what === null ? "''" : "'hidden'"})), document.querySelectorAll('[data-seam]').forEach((el) => el.style.${what ? "setProperty('background', 'none', 'important')" : "removeProperty('background')"}), 1)`);
		for (const [file, bare] of [['with', false], ['flat', true]]) {
			await dress(bare);
			await sleep(150);
			await save(`${name}.${file}.png`);
		}
		await dress(null);
	}
	await page.run(`(document.getElementById('seams').remove(), document.querySelectorAll('[data-seam]').forEach((el) => delete el.dataset.seam), 1)`);
	writeFileSync(path.join(out, `${name}.json`), JSON.stringify(pieces));
	console.log(name, pieces.length);
};

for (const [width, height] of sizes) {
	const shape = (deviceScaleFactor) => page.cdp('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor, mobile: false });
	const each = async (what, stands) => {
		for (const ratio of ratios) {
			await shape(ratio);
			await sleep(500);
			if (!stands) (await OPEN[what](), await sleep(900));
			await take(`${what}-${width}x${height}@${ratio}`);
			if (!stands) (await panel(null), await page.run(`(document.querySelector('.inline-bet-scrim, .scrim')?.click(), 1)`), await sleep(350));
		}
	};
	await shape(1);
	if (only.some((what) => OPEN[what])) await page.boot('en');
	for (const what of only.filter((one) => OPEN[one])) await each(what);
	if (only.includes('opening')) {
		await page.cdp('Page.navigate', { url: `http://localhost:3072/?${new URLSearchParams({ mock: '1', sessionID: 'qa', rgs_url: 'mock.local', currency: 'USD', device: 'desktop', lang: 'en', lakedebug: '1' })}` });
		await page.until(`window.__ef?.stateApp?.loaded && document.querySelector('.lake-intro.armed') && !document.querySelector('.lake-cta.waiting')`, 'the opening card');
		await sleep(900);
		await each('opening', true);
	}
	if (only.includes('replay')) {
		await page.boot('en', { replay: 'true', game: 'g', version: '1', mode: 'BASE', event: '1', amount: '1000000', book: 'base.stirHit' });
		await each('replay', true);
	}
}
process.exit(0);
