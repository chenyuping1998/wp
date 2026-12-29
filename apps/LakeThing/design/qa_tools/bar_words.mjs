#!/usr/bin/env node
/**
 * What is written on the canvas round the bet bar, in all sixteen languages, in the page itself: every line of the menu inside its
 * tile, every caption and figure of the bar as large as house-rules D10 asks (capital letters), on its plate. Exit 1 when one is not.
 *
 *   node design/qa_tools/bar_words.mjs [--replay] [--sizes 1440x900,844x390] [--lang all|en,pt] [--out dir] [--url http://localhost:3072]
 *
 * `--replay`: the row a replay has in the place of BALANCE, WIN and BET, with the longest name and figures there are.
 * One headless Chrome, a page per language, the window changed under it. `--out`: a picture of the open menu for each. Needs `pnpm dev`.
 */
import { mkdirSync } from 'node:fs';
import path from 'node:path';

import { arg, langsOf, openPage, sizesOf, sleep } from './page.mjs';

const langs = langsOf(arg('lang', 'all'));
const sizes = sizesOf(arg('sizes', '1440x900,1000x452,844x390,667x375,390x844,320x568'));
const out = arg('out', '');
if (out) mkdirSync(out, { recursive: true });

/** in the page: every text under the bar's containers with its box, the menu's tiles, all in px of the screen */
const MEASURE = `(() => {
	const app = window.__ef.stateApp.pixiApplication, k = app.canvas.getBoundingClientRect().width / app.screen.width;
	const box = (n) => { const b = n.getBounds(); return { l: b.x * k, r: (b.x + b.width) * k, t: b.y * k, b: (b.y + b.height) * k }; };
	const found = { bar: [], menu: [], sum: [] };
	const walk = (n, home, tile) => {
		if (!n.visible) return;
		if (/^bar:/.test(n.label ?? '')) home = n;
		if (home?.label === 'bar:menuPanel') for (const c of n.children ?? []) if (n !== home && 'leftWidth' in c && c.visible) tile = c;
		if (typeof n.text === 'string' && n.text) {
			const size = parseFloat(n.style.fontSize) * Math.hypot(n.worldTransform.a, n.worldTransform.b) * k;
			if (home?.label === 'bar:menuPanel') found.menu.push({ text: n.text, size, ...box(n), tile: tile && box(tile) });
			else if (/^bar:(balance|win|bet|buy)$/.test(home?.label ?? '')) found.bar.push({ at: home.label, text: n.text, size, ...box(n), plate: box(home) });
			else if (home?.label === 'bar:replay-summary') found.sum.push({ text: n.text, size, ...box(n), plate: box(home) });
		}
		for (const c of n.children ?? []) walk(c, home, tile);
	};
	walk(app.stage, null, null);
	return found;
})()`;

// the dearest mode at its highest win: the longest name and the longest figures there are
const REPLAY = { replay: 'true', game: 'g', version: '1', mode: 'evenbigger', event: '1', amount: '1000000', book: 'evenbigger.maxWin' };
const replay = process.argv.includes('--replay');

let problems = 0;
const page = await openPage({ seconds: 60 + langs.length * 40, base: arg('url') });
for (const lang of langs) {
	await page.shape(sizes[0]);
	await page.boot(lang, replay ? REPLAY : {});
	for (const size of sizes) {
		const [width, height] = size;
		await page.shape(size);
		if (!replay) await page.run(`(window.__ef.stateUi.menuOpen = true, 1)`);
		await sleep(700);
		const { bar, menu, sum } = await page.run(MEASURE);
		const bad = [];
		// 1920x1080 at 1:1 is asked for more; upright a little more than on its side
		const least = (width >= 1920 ? 19 : height > width ? 8.5 : 8) - (lang === 'vi' ? 0.5 : 0); // THẮNG: the marks over the letter have a share of the plate's height
		for (const { at, text, size: px } of bar) if (at !== 'bar:buy' && height > 300 && px * 0.7 < least - 0.05) bad.push(`${at} "${text}": capitals of ${(px * 0.7).toFixed(1)} px, wanted ${least}`);
		for (const { at, text, l, r, plate } of bar) if (l < plate.l || r > plate.r) bad.push(`${at} "${text}" is off its plate`);
		if (replay ? sum.length !== 12 : menu.length < 3 || bar.length < 8) bad.push(`found ${menu.length} lines in the menu, ${bar.length} on the bar, ${sum.length} in the replay's row`);
		for (const { text, l, r, tile, size: px } of menu) {
			const air = (tile.b - tile.t) * 0.2;
			if (l < tile.l + air || r > tile.r - air) bad.push(`menu "${text}" is ${Math.round(tile.r - air - r)} px from where its tile's field ends`);
			if (height > 300 && px < 12) bad.push(`menu "${text}": ${px.toFixed(1)} px`);
		}
		for (const [i, a] of sum.entries()) {
			if (a.l < a.plate.l + 4 || a.r > a.plate.r - 4) bad.push(`replay "${a.text}" is off its plate`);
			if (height > 300 && a.size < (height > width ? 12.1 : 11.4)) bad.push(`replay "${a.text}": ${a.size.toFixed(1)} px`);
			// a caption and its figure stand 3 px apart at the least; the boxes of two lines may share the air over the capitals
			for (const b of sum.slice(i + 1)) if (Math.min(a.r, b.r) - Math.max(a.l, b.l) > -3 && Math.min(a.b, b.b) - Math.max(a.t, b.t) > Math.min(a.size, b.size) * 0.35) bad.push(`replay "${a.text}" and "${b.text}" touch`);
		}
		if (out) await page.shot(path.join(out, `${replay ? 'replay' : 'menu'}-${width}x${height}-${lang}.jpg`));
		if (!replay) await page.run(`(window.__ef.stateUi.menuOpen = false, 1)`);
		if (bad.length) problems++;
		const smallest = (all) => Math.min(...all.map(({ size: px }) => px)).toFixed(1);
		console.log(`${bad.length ? 'BAD' : 'ok '} ${width}x${height} ${lang}: ${replay ? `the replay's row ${smallest(sum)} px` : `captions ${smallest(bar.filter(({ at }) => at !== 'bar:buy'))} px, menu ${smallest(menu)} px`}${bad.length ? `\n      ${bad.join('\n      ')}` : ''}`);
	}
}
console.log(problems ? `FAIL: ${problems}` : `OK: ${replay ? "every caption and figure of the replay's row has room" : 'every line of the menu is on its tile, every caption and figure of the bar is large enough'}`);
process.exit(problems ? 1 : 0);
