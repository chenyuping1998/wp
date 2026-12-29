#!/usr/bin/env node
/**
 * The small cards (settings, and the confirm card of every mode) say everything the moment they open. They can scroll, but nothing on them says so:
 * a line under the edge is a line nobody reads, and on the boosts it is the one that says how long they stay on. For every language and window: how much
 * is left under the edge, whether the card is in the window, and whether the close button lies on its words. Exit 1 when one is wrong.
 *
 *   node design/qa_tools/opens_whole.mjs [--sizes 844x390,667x375] [--lang all|en,de] [--out dir] [--prove] [--url http://localhost:3072]
 *
 * --prove: one more line in every text; it has to be caught. One headless Chrome, a page per language, the window changed under it. Needs `pnpm dev`.
 */
import { mkdirSync } from 'node:fs';
import path from 'node:path';

import { arg, langsOf, openPage, sizesOf, sleep } from './page.mjs';

const prove = process.argv.includes('--prove');
const langs = langsOf(arg('lang', 'all'));
const sizes = sizesOf(arg('sizes', '1440x900,1024x768,1000x452,844x390,800x360,740x360,667x375,640x360,568x320,400x225,390x844,320x568'));
const out = arg('out', '');
if (out) mkdirSync(out, { recursive: true });

const LOOK = `(async () => {
	const card = document.querySelector('.pop-up-wrap .ui-popup-standard-content-wrap');
	if (!card) return ['did not open'];
	if (${prove}) {
		const last = card.querySelector('.content.column');
		const line = document.createElement('div');
		line.textContent = 'one more line';
		line.style.cssText = 'flex: none; height: 60vh';
		last.append(line);
		await new Promise((r) => setTimeout(r, 60));
	}
	const bad = [], all = card.getBoundingClientRect(), close = document.querySelector('.pop-up-wrap .close-button').getBoundingClientRect();
	for (const box of [card, ...card.querySelectorAll('*')]) {
		const under = box.scrollHeight - box.clientHeight;
		if (under > 1 && /auto|scroll|hidden/.test(getComputedStyle(box).overflowY)) bad.push(under + ' px under the edge of ' + ([...box.classList][0] ?? box.tagName));
	}
	if (all.top < -1 || all.left < -1 || all.bottom > innerHeight + 1 || all.right > innerWidth + 1) bad.push('the card is out of the window');
	// on a corner of the paper there is room for it: not on a word or a button
	for (const el of card.querySelectorAll('.ui-modal-title-wrap, .content.column, .button, .meter')) {
		const words = document.createRange();
		words.selectNodeContents(el);
		if ([...words.getClientRects()].some((r) => r.width && close.left < r.right && close.right > r.left && close.top < r.bottom && close.bottom > r.top)) { bad.push('the close button lies on its words'); break; }
	}
	// nothing on it may lie on anything else: the words on the button, a caption on its slider
	const lines = [...card.querySelectorAll('.ui-modal-title-wrap, .content.column, .ui-modal-button-wrap')].map((el) => el.getBoundingClientRect());
	if (lines.some((line, n) => n && line.top < lines[n - 1].bottom - 1)) bad.push('its parts lie on each other');
	return bad;
})()`;

/** by the buttons of the feature menu, as a player opens them */
const MODES = ['buy 1', 'buy 2', 'buy 3', 'buy 4', 'boost 1', 'boost 2'];
const open = (card) => `(async () => {
	const rest = (ms) => new Promise((r) => setTimeout(r, ms));
	window.__LAKE_PANEL__(null);
	await rest(30);
	window.__LAKE_PANEL__({ name: '${card === 'settings' ? 'settings' : 'buyBonus'}' });
	await rest(60);
	${card === 'settings' ? '' : `document.querySelectorAll('.lake-buy ${card.startsWith('buy') ? '.ticket button' : '.ante button'}')[${Number(card.at(-1)) - 1}].click();`}
	await rest(90);
	return 1;
})()`;

let problems = 0;
const page = await openPage({ seconds: 60 + langs.length * 120, base: arg('url') });
for (const lang of langs) {
	await page.boot(lang);
	for (const size of sizes) {
		await page.shape(size);
		await sleep(250);
		for (const card of ['settings', ...MODES]) {
			await page.run(open(card));
			const bad = await page.run(LOOK);
			if (bad.length) console.log(`${lang} ${size.join('x')} ${card}: ${bad.join('; ')}`);
			problems += bad.length;
			if (out) {
				await sleep(320);
				await page.shot(path.join(out, `${card.replace(' ', '')}-${size.join('x')}-${lang}.jpg`));
			}
		}
	}
}
const looked = langs.length * sizes.length;
console.log(problems ? `${problems} wrong, ${looked} windows and languages` : `every card is whole as it opens: ${looked} windows and languages`);
process.exit(prove ? (problems ? 0 : 1) : problems ? 1 : 0);
