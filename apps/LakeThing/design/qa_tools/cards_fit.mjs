#!/usr/bin/env node
/**
 * What is written on the sheets that the canvas draws, in all sixteen languages: the loading screen with each of its three tips, the card
 * before either feature, the total after either of them, and what names the maximum win on the wall or over WIN. Does any of it leave the painted
 * field of its sheet or the window, lie on another line, or get smaller than LEAST px?
 *
 *   node design/qa_tools/cards_fit.mjs [--sizes 1440x900,390x844,320x568] [--lang all|en,de] [--shots none|all|en,de]
 *        [--out design/qa/cards] [--url http://localhost:3072] [--report]
 *
 * It reads the texts off the running stage: their real bounds against the bounds of the picture under them. The opening card is HTML:
 * play.mjs --keep-loading --lang all measures that one. The three rules of a feature's card, one by one: card_text.mjs.
 * One headless Chrome, a page per language, the window changed under it. Exit 1 when anything was found. Needs `pnpm dev`.
 */
import { mkdirSync } from 'node:fs';
import path from 'node:path';

import { arg, LANGS, langsOf, openPage, sizesOf, sleep } from './page.mjs';

const LEAST = 11.5;
const sizes = sizesOf(arg('sizes', '1440x900,390x844,320x568'));
const langs = langsOf(arg('lang', 'all'));
const shots = { none: [], all: LANGS }[arg('shots', 'none')] ?? arg('shots', 'none').split(',');
const out = path.resolve(arg('out', 'design/qa/cards'));
if (shots.length) mkdirSync(out, { recursive: true });

/** every text that can be seen on the stage: its box, px of its letters, the sheet it stands on and the field of that sheet */
const READ = `(() => {
	const app = window.__ef.stateApp;
	const nameOf = new Map(Object.entries(app.loadedAssets).map(([key, asset]) => [asset, key]));
	/** where words may stand, from the game's own table (src/game/artMetrics.ts): on the paper, or, for the small line over it, on the painted band */
	const { sheets, inset } = window.__SHEETS__;
	const box = (node) => { const b = node.getBounds(); return { x: b.x, y: b.y, right: b.x + b.width, bottom: b.y + b.height }; };
	const found = [];
	const walk = (node, alpha, over) => {
		if (!node.visible || alpha * node.alpha < 0.25) return;
		if (typeof node.text === 'string' && node.text) {
			let sheet = null;
			const at = box(node);
			const middle = { x: (at.x + at.right) / 2, y: (at.y + at.bottom) / 2 };
			for (const parent of [...over].reverse()) {
				for (const child of parent.children) {
					const key = nameOf.get(child.texture);
					if (!key || !(key in sheets || key === 'lkPanel')) continue;
					const b = box(child);
					if (middle.x < b.x || middle.x > b.right || middle.y < b.y || middle.y > b.bottom) continue;
					const k = Math.abs(child.worldTransform.a);
					const [w, h] = [b.right - b.x, b.bottom - b.y];
					if (key === 'lkPanel') sheet = { key, x: b.x + inset.side * k, y: b.y + inset.top * k, right: b.right - inset.side * k, bottom: b.bottom - inset.foot * k };
					else {
						const { fieldW, fieldH, fieldCy, band } = sheets[key];
						const [from, to] = middle.y < b.y + (fieldCy - fieldH / 2) * h ? [band.cy - band.h / 2, band.cy + band.h / 2] : [fieldCy - fieldH / 2, fieldCy + fieldH / 2];
						sheet = { key, x: b.x + ((1 - fieldW) / 2) * w, y: b.y + from * h, right: b.right - ((1 - fieldW) / 2) * w, bottom: b.y + to * h };
					}
				}
				if (sheet) break;
			}
			found.push({ text: node.text.replace(/[\\u2066-\\u2069]/g, '').replace(/\\n/g, ' / '), ...at, px: parseFloat(node.style.fontSize) * Math.hypot(node.worldTransform.c, node.worldTransform.d), sheet });
		}
		for (const child of node.children ?? []) walk(child, alpha * node.alpha, [...over, node]);
	};
	walk(app.pixiApplication.stage, 1, []);
	return found;
})()`;
/** a sheet sways a few px, and the box of a text has air over and under its letters */
const SWAY = 3;
const AIR = 0.16;
const judge = (texts, [width, height], only) => {
	const wrong = [];
	const seen = texts.filter(({ text, sheet }) => only(text, sheet));
	for (const [n, one] of seen.entries()) {
		const air = (one.bottom - one.y) * AIR;
		const name = `"${one.text.slice(0, 40)}"`;
		if (one.x < -0.5 || one.right > width + 0.5 || one.y + air < -0.5 || one.bottom - air > height + 0.5) wrong.push(`${name} leaves the window`);
		if (one.sheet) {
			const by = Math.max(one.sheet.x - one.x, one.right - one.sheet.right, one.sheet.y - one.y - air, one.bottom - air - one.sheet.bottom);
			if (by > SWAY) wrong.push(`${name} is ${by.toFixed(0)} px over the frame of ${one.sheet.key}`);
		}
		if (one.px < LEAST) wrong.push(`${name} is written in ${one.px.toFixed(1)} px`);
		for (const other of seen.slice(n + 1)) {
			const w = Math.min(one.right, other.right) - Math.max(one.x, other.x);
			const h = Math.min(one.bottom - air, other.bottom - (other.bottom - other.y) * AIR) - Math.max(one.y + air, other.y + (other.bottom - other.y) * AIR);
			if (w > 1 && h > 2) wrong.push(`${name} lies on "${other.text.slice(0, 40)}" by ${h.toFixed(0)} px`);
		}
	}
	return { wrong, least: Math.min(...seen.map(({ px }) => px)), count: seen.length };
};

const page = await openPage({ seconds: 60 + langs.length * 60, base: arg('url', 'http://localhost:3072') });
const rows = [];
const emit = (event) => page.run(`(void window.__LAKE_EMIT__(${JSON.stringify(event)}), 1)`);
const look = async (lang, what, only) => {
	for (const size of sizes) {
		await page.shape(size);
		await sleep(420);
		const texts = await page.run(READ);
		rows.push({ lang, what, size: size.join('x'), ...judge(texts, size, only) });
		if (shots.includes(lang)) await page.shot(path.join(out, `${what.replaceAll(' ', '-')}-${size.join('x')}-${lang}.jpg`));
	}
};
for (const lang of langs) {
	await page.shape(sizes[0]);
	await page.boot(lang, { skipLoading: null });
	await page.run(`(async () => {
		const { HUD_ART, PANEL_SLICE } = await import('/src/game/artMetrics.ts');
		window.__SHEETS__ = { sheets: Object.fromEntries([HUD_ART.introHold, HUD_ART.introBig, HUD_ART.outro].map((one) => [one.key, one])), inset: PANEL_SLICE.inset };
		return 1;
	})()`);
	const goOn = await page.run(`(async () => (await import('/src/game/i18nText.ts')).gameText('pressToContinue'))()`);
	/** on a sheet, or the line over or under it that says how it goes on */
	const onSheet = (text, sheet) => !!sheet || text.replaceAll(' / ', ' ') === goOn;
	// what names the maximum win, beside any cabinet and whatever stands next to it, on phones and in pop-outs (components/LakeRow.svelte):
	// design/check_page_layout.mjs has its places for every window, and estimates how wide the words are; here they are measured
	const maximum = await page.run(`(async () => {
		const from = (await (await fetch('/src/game/fitText.ts')).text()).match(/from "([^"]*pixi[^"]*)"/)[1];
		const { CanvasTextMetrics, TextStyle } = await import(from);
		const { pageLayout, labelOf, LINE, maximumAt } = await import('/src/game/pageLayout.ts');
		const { GAME_FONT, GAME_FONT_WEIGHT } = await import('/src/game/fonts.ts');
		const { gameText, trackingFor } = await import('/src/game/i18nText.ts');
		const words = gameText('introMaxWin', { max: '|' }).split(/\\s*\\|/).map((part, n) => (n ? '25,000' + part : part));
		let least = Infinity;
		for (const [width, height] of [[390, 844], [360, 740], [320, 568], [844, 390], [740, 360], [667, 375], [480, 320], [400, 225]])
			for (let from = 0; from < 5; from++) for (let to = from + 1; to < 6; to++) for (let left = 0; left <= from; left++) for (let end = to; end < 6; end++) {
				const at = pageLayout({ width, height }, 'mg');
				const { box, rows, letter } = maximumAt(at, labelOf(at, { from, to }, to - from > 2 ? '398,034×' : '9,261×'), words, { x: width / 2, top: height * 0.8 }, { from: left, to: end });
				const is = CanvasTextMetrics.measureText(words.join(rows === 2 ? '\\n' : ' '), new TextStyle({ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: letter, letterSpacing: trackingFor(1), stroke: { width: Math.max(1, letter * 0.06), color: 0 } })).width;
				least = Math.min(least, letter * Math.min(1, (box.width - letter * LINE.air) / is));
			}
		return { words: words.join(' / '), least };
	})()`);
	rows.push({ lang, what: 'maximum win', size: 'phones', wrong: maximum.least >= LEAST ? [] : [`"${maximum.words}" is written in ${maximum.least.toFixed(1)} px`], least: maximum.least, count: 1 });
	for (const feature of ['hold', 'big']) {
		await emit({ type: 'featureCardShow', feature, spins: 10, open: 0 });
		await emit({ type: 'featureCardWait', ms: 60_000 });
		await sleep(1700);
		await look(lang, `card ${feature}`, onSheet);
		await emit({ type: 'featureCardHide' });
	}
	for (const feature of ['hold', 'big']) {
		await emit({ type: 'featureTotalShow', feature });
		await emit({ type: 'featureTotalCount', amount: 2_500_000, won: 2_500_000, from: 0, winLevelData: null, covers: true, spins: 10, of: 10 });
		await sleep(2100);
		await look(lang, `total ${feature}`, onSheet);
		await emit({ type: 'featureTotalHide' });
	}
	for (const tip of [0, 1, 2]) {
		// it began a tip or two ago, and is loaded
		await page.run(`(() => { const now = performance.now.bind(performance); const { stateLayout } = window.__ef; stateLayout.showLoadingScreen = false; setTimeout(() => { performance.now = () => now() - ${4200 * tip + 1600}; stateLayout.showLoadingScreen = true; setTimeout(() => (performance.now = now), 60); }, 60); return 1; })()`);
		await sleep(500);
		await look(lang, `loading tip ${tip + 1}`, () => true);
	}
	console.error(`${lang} done`);
}
const bad = rows.filter(({ wrong }) => wrong.length);
for (const what of new Set(rows.map((row) => row.what))) for (const size of new Set(rows.filter((row) => row.what === what).map((row) => row.size))) {
	const here = rows.filter((row) => row.what === what && row.size === size);
	const least = here.reduce((a, b) => (b.least < a.least ? b : a));
	console.log(`${what.padEnd(14)} ${size.padEnd(9)} ${here.length} languages, ${least.count} texts, the smallest ${least.least.toFixed(1)} px (${least.lang})${here.some(({ wrong }) => wrong.length) ? `  WRONG in ${here.filter(({ wrong }) => wrong.length).map(({ lang }) => lang).join(' ')}` : ''}`);
}
if (process.argv.includes('--report')) for (const { lang, what, size, least, count } of rows) console.log(`   ${lang} ${what} ${size}: ${count} texts, ${least.toFixed(1)} px`);
if (bad.length) console.error(`FAIL: ${bad.length} of ${rows.length}\n  ${bad.map(({ lang, what, size, wrong }) => `${size} ${lang} ${what}: ${wrong.join('; ')}`).join('\n  ')}`);
else console.log(`OK: ${rows.length} pages, every word is on its sheet`);
process.exit(bad.length ? 1 : 0);
