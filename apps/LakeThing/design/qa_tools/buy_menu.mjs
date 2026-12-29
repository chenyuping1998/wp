#!/usr/bin/env node
/**
 * The feature menu as it opens: is every BUY on the screen (a window lying down; house rule D9), is the MAX WIN line whole, does
 * SCROLL FOR MORE stand there exactly while there is something under the edge, at the top and at the end, and does any name, price
 * or button run out of its card? Does one thing lie on another: the price under a button, a card or a button under the scroll bar, a stub cut off by its painting, a
 * line of a card cut through by the panel's foot? Exit 1 when one is wrong.
 *
 *   node design/qa_tools/buy_menu.mjs [--sizes 1440x900,844x390] [--lang all|en,de] [--out dir] [--url http://localhost:3072]
 *                                     [--currency MXN --bet 20000]   the longest prices there are
 *
 * One headless Chrome, a page per language, the window changed under it. Needs `pnpm dev`.
 */
import { mkdirSync } from 'node:fs';
import path from 'node:path';

import { arg, langsOf, openPage, sizesOf, sleep } from './page.mjs';

const langs = langsOf(arg('lang', 'all'));
const sizes = sizesOf(arg('sizes', '1920x1080,1440x900,1280x800,1280x720,1024x768,1000x452,844x390,800x450,667x375,390x844,320x568'));
const out = arg('out', '');
if (out) mkdirSync(out, { recursive: true });

const LOOK = `(async () => {
	const panel = document.querySelector('.lake-buy'), page = panel.querySelector('.page'), foot = panel.querySelector('footer');
	const [all, seen] = [panel, page].map((el) => el.getBoundingClientRect());
	const hint = () => !!foot.querySelector('span') && getComputedStyle(foot.querySelector('span')).visibility === 'visible';
	const under = () => page.scrollHeight - page.clientHeight - page.scrollTop > 8;
	const buys = [...panel.querySelectorAll('.ticket button')].map((el) => Math.round(el.getBoundingClientRect().bottom - Math.min(seen.bottom, innerHeight)));
	const max = foot.querySelector('strong').getBoundingClientRect();
	const wide = [...panel.querySelectorAll('.ticket h3, .ticket button, .ticket .price, .ticket .stub, .ante h3, .ante button, .ante .cost, header h2, footer strong, footer span')].filter((el) => {
		const card = (el.closest('.ticket, .ante') ?? panel).getBoundingClientRect(), words = document.createRange();
		words.selectNodeContents(el);
		const { left, right } = words.getBoundingClientRect();
		return left < card.left + 2 || right > card.right - 2;
	}).map((el) => el.textContent.trim().slice(0, 24));
	const top = [hint(), under()];
	const inkOf = (el) => { const words = document.createRange(); words.selectNodeContents(el); return words.getBoundingClientRect(); };
	const meet = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
	const laid = [...panel.querySelectorAll('.ante')].filter((ante) => [...ante.querySelectorAll('.cost > *, .text > *')].some((el) => meet(inkOf(el), ante.querySelector('button').getBoundingClientRect()))).map(() => 'a price or a text under its button');
	for (const stub of panel.querySelectorAll('.stub')) {
		const [a, b] = [stub, stub.parentElement].map((el) => el.getBoundingClientRect());
		if (a.top < b.top + 1 || a.right > b.right - 1) laid.push('the stub ' + stub.textContent.trim().slice(0, 14) + ' is cut off');
	}
	// the scroll bar's strip: 5 px at the end of the line, also where the system lays it over the page
	if (page.scrollHeight - page.clientHeight > 8) {
		const left = getComputedStyle(page).direction === 'rtl';
		const strip = left ? { left: seen.left, right: seen.left + 6, top: seen.top, bottom: seen.bottom } : { left: seen.right - 6, right: seen.right, top: seen.top, bottom: seen.bottom };
		for (const el of panel.querySelectorAll('.ticket, .page button, .antes')) if (meet(el.getBoundingClientRect(), strip)) { laid.push('the scroll bar lies on ' + (el.className || 'a button')); break; }
	}
	const through = [...panel.querySelectorAll('.ticket .foot')].filter((el) => { const { top, bottom } = inkOf(el); return top < seen.bottom - 1 && bottom > seen.bottom + 1; }).length;
	if (through && innerWidth > innerHeight) laid.push(through + ' RTP lines cut through by the foot');
	page.scrollTop = 1e6;
	await new Promise((r) => setTimeout(r, 120));
	const end = hint();
	page.scrollTop = 0;
	return { buys, wide, laid, top, end, sideways: page.scrollWidth - page.clientWidth, max: max.top >= seen.bottom - 1 && max.bottom <= Math.min(all.bottom, innerHeight), on: all.top >= -1 && all.bottom <= innerHeight + 1 && all.left >= -1 && all.right <= innerWidth + 1 };
})()`;

let problems = 0;
const page = await openPage({ seconds: 60 + langs.length * 60, base: arg('url') });
for (const lang of langs) {
	await page.shape(sizes[0]);
	await page.boot(lang, { currency: arg('currency', 'USD') });
	if (arg('bet')) await page.run(`(window.__ef.stateBet.betAmount = ${+arg('bet')})`);
	for (const size of sizes) {
		const [width, height] = size;
		await page.shape(size);
		await page.run(`(window.__LAKE_PANEL__({ name: 'buyBonus' }), 1)`);
		await sleep(800);
		if (out) await page.shot(path.join(out, `buy-${width}x${height}-${lang}.jpg`));
		const { buys, wide, laid, top, end, sideways, max, on } = await page.run(LOOK);
		await page.run(`(window.__LAKE_PANEL__(null), 1)`);
		await sleep(250);
		const bad = [];
		const cut = Math.max(...buys);
		if (width > height && height > 300 && cut > 1) bad.push(`a BUY is ${cut} px under the edge`);
		bad.push(...laid);
		if (wide.length) bad.push(`too wide: ${wide.join(' | ')}`);
		if (top[0] !== top[1]) bad.push(top[1] ? 'nothing says that there is more' : 'SCROLL FOR MORE, and there is no more');
		if (end) bad.push('SCROLL FOR MORE at the end');
		if (sideways > 1) bad.push(`it scrolls sideways, by ${sideways} px`);
		if (!max) bad.push('MAX WIN is not whole');
		if (!on) bad.push('the panel leaves the window');
		if (bad.length) problems++;
		console.log(`${bad.length ? 'BAD' : 'ok '} ${width}x${height} ${lang}: BUY ${-cut} px over the edge${top[1] ? ', more below' : ''}${bad.length ? `\n      ${bad.join('\n      ')}` : ''}`);
	}
}
console.log(problems ? `FAIL: ${problems}` : 'OK: every BUY and MAX WIN on the screen, every name and price in its card');
process.exit(problems ? 1 : 0);
