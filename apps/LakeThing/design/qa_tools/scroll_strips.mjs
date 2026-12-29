#!/usr/bin/env node
/**
 * Every panel that scrolls: does its scroll bar have a strip of its own, on whichever side the language puts it, and does a table stay inside the card it stands in?
 * The stake list is opened by its plate, as a player does, and may not lie on the bar's readouts where there is room over the bar. Exit 1 when one is wrong.
 *
 *   node design/qa_tools/scroll_strips.mjs [--sizes 1440x900,844x390] [--lang en,ar,de] [--out dir] [--url http://localhost:3072]
 *
 * One headless Chrome. Needs `pnpm dev`.
 */
import { mkdirSync } from 'node:fs';
import path from 'node:path';

import { arg, langsOf, openPage, sizesOf, sleep } from './page.mjs';

const langs = langsOf(arg('lang', 'en,ar,de'));
const sizes = sizesOf(arg('sizes', '1920x1080,1440x900,1366x768,1024x768,844x390,390x844,320x568'));
const out = arg('out', '');
if (out) mkdirSync(out, { recursive: true });

const PLATE = `(() => {
	const app = window.__ef.stateApp.pixiApplication, k = app.canvas.getBoundingClientRect().width / app.screen.width, found = [];
	const walk = (n) => { if (!n.visible) return; if (/^bar:(bet|balance|win)$/.test(n.label ?? '')) { const b = n.getBounds(); found.push({ name: n.label, x: b.x * k, y: b.y * k, w: b.width * k, h: b.height * k }); } (n.children ?? []).forEach(walk); };
	walk(app.stage);
	return found;
})()`;
const LOOK = `(() => {
	const bad = [], strip = 5;
	for (const box of document.querySelectorAll('.bet-amount-grid, .lake-buy .page, .lake-book-scroll, .replay-rows, .pop-up-wrap *')) {
		if (!/auto|scroll/.test(getComputedStyle(box).overflowY) || box.scrollHeight - box.clientHeight < 9) continue;
		const all = box.getBoundingClientRect(), left = getComputedStyle(box).direction === 'rtl';
		// where the bar takes room of its own, what is under it here is measured as on a phone, whose bar lies over the words
		const own = box.matches('.lake-book-scroll') ? box.offsetWidth - box.clientWidth : 0;
		const [from, to] = left ? [all.left + own, all.left + own + strip] : [all.right - own - strip, all.right - own];
		for (const el of box.querySelectorAll('button, .ticket, .antes, .wp-card, table, img, p, h2, h3')) {
			const { left: a, right: b, width } = el.getBoundingClientRect();
			if (width && a < to - 0.5 && b > from + 0.5) { bad.push('the scroll bar of .' + [...box.classList][0] + ' lies on ' + (el.className || el.tagName)); break; }
		}
	}
	// a table on the painted card: the plain paper begins 56 of the 125 px that a corner of the drawing has (barKit.ts popPanel)
	for (const table of document.querySelectorAll('.wp-card table, .lake-pays [role=table]')) {
		const book = table.closest('.lake-book'), [a, b] = [table, book].map((el) => el.getBoundingClientRect());
		const paper = (parseFloat(getComputedStyle(book).borderImageWidth) / 125) * 56 + 3, scroll = table.closest('.lake-book-scroll');
		if (a.left < b.left + paper || a.right > b.right - paper) bad.push('a table comes ' + Math.round(Math.max(b.left + paper - a.left, a.right - b.right + paper)) + ' px too near to the edge of its card');
		if (scroll.scrollWidth > scroll.clientWidth + 1) bad.push('a table is ' + (scroll.scrollWidth - scroll.clientWidth) + ' px wider than its card');
	}
	const list = document.querySelector('.bet-panel')?.getBoundingClientRect();
	return { bad, list: list && { x: list.x, y: list.y, w: list.width, h: list.height } };
})()`;

let problems = 0;
const page = await openPage({ seconds: 60 + langs.length * sizes.length * 20, base: arg('url') });
const mouse = (type, x, y) => page.cdp('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: type === 'mouseMoved' ? 0 : 1 });
for (const lang of langs) {
	await page.shape(sizes[0]);
	await page.boot(lang);
	for (const size of sizes) {
		const [width, height] = size;
		await page.shape(size);
		await sleep(500);
		const plates = await page.run(PLATE);
		const bet = plates.find(({ name }) => name === 'bar:bet');
		const tell = async (name, look) => {
			if (out) await page.shot(path.join(out, `${name}-${width}x${height}-${lang}.jpg`));
			const { bad, list } = await page.run(LOOK);
			if (list && height > 500 && width > height) for (const one of plates) if (one.x < list.x + list.w && list.x < one.x + one.w && one.y < list.y + list.h && list.y < one.y + one.h) bad.push(`the stake list lies on ${one.name}`);
			if (name === 'stakes' && !list) bad.push('the stake list does not open by its plate');
			if (bad.length) problems++;
			console.log(`${bad.length ? 'BAD' : 'ok '} ${width}x${height} ${lang} ${name}${bad.length ? `\n      ${bad.join('\n      ')}` : ''}`);
		};
		const [x, y] = [bet.x + bet.w / 2, bet.y + bet.h / 2];
		for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await mouse(type, x, y);
		await mouse('mouseMoved', 4, height / 3);
		await sleep(700);
		await tell('stakes');
		for (const name of ['buyBonus', 'gameRules', 'payTable', 'settings']) {
			await page.run(`(window.__LAKE_PANEL__({ name: '${name}' }), 1)`);
			await sleep(700);
			if (name === 'gameRules') await page.run(`(document.querySelector('.wp-card table')?.scrollIntoView({ block: 'center' }), 1)`);
			await tell(name);
		}
		await page.run(`(window.__LAKE_PANEL__(null), 1)`);
		await sleep(250);
	}
}
console.log(problems ? `FAIL: ${problems}` : 'OK: every scroll bar has its own strip, every table is inside its card, the stake list is clear of the bar');
process.exit(problems ? 1 : 0);
