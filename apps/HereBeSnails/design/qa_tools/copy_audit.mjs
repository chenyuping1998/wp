#!/usr/bin/env node
/**
 * Every word of the pay table, the rules, the buy menu, its confirm cards, the bet menu and the replay card, in all sixteen
 * languages: does any of it leave its box, lie over another word, lose the marks over its capitals, keep an unfilled {hole}, or get too small to read? With
 * --social also: does any of it use a word that social play forbids?
 *
 *   node design/qa_tools/copy_audit.mjs [--sizes 1440x900,390x844,400x225] [--lang all|en,de] [--panels payTable,gameRules]
 *        [--social] [--shots all|none|en,de] [--out design/qa/copy] [--url http://localhost:3071]
 *
 * One Chrome, a page per language, the window changed under it. A panel longer than the window is measured whole and its
 * picture is the whole panel. Exit 1 when anything was found. Needs `pnpm dev`.
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { restricted } from '../restricted_words.mjs';
import { arg, LANGS as ALL, openPage, sizesOf, sleep } from './page.mjs';

const social = process.argv.includes('--social');
const list = (name, fallback, all) => (arg(name, fallback) === 'all' ? all : arg(name, fallback).split(','));
const langs = social ? ['en'] : list('lang', 'all', ALL);
const shots = arg('shots', 'all') === 'none' ? [] : list('shots', 'all', ALL);
const out = path.resolve(arg('out', 'design/qa/copy'));
const sizes = sizesOf(arg('sizes', '1440x900,390x844,400x225'));
/** the smallest type a player is asked to read, in px (src/app.html --marg-least): 13, upright 12, 10.5 on a pop-out S */
const floorOf = (width, height) => Number(arg('floor', height > width ? 12 : height <= 300 ? 10.5 : 13));
mkdirSync(out, { recursive: true });

/** a confirm card: it has to show all of its words and its button at once */
const CARD = '.ui-popup-standard-content-wrap';
/** what is opened, and the box its words live in; `fixed`: nothing to scroll, it must fit the window as it stands */
const PANELS = {
	payTable: { open: `__SNAILS_PANEL__({name:'payTable'})`, box: '.marg-book' },
	gameRules: { open: `__SNAILS_PANEL__({name:'gameRules'})`, box: '.marg-book' },
	buyBonus: { open: `__SNAILS_PANEL__({name:'buyBonus'})`, box: '.marg-buy' },
	confirmBuy: { open: `__SNAILS_PANEL__({name:'buyBonus'}),await new Promise((r)=>setTimeout(r,500)),[...document.querySelectorAll('.ticket button')].at(-1).click()`, box: CARD, fixed: true },
	confirmBoost: { open: `__SNAILS_PANEL__({name:'buyBonus'}),await new Promise((r)=>setTimeout(r,500)),[...document.querySelectorAll('.ante button')].at(-1).click()`, box: CARD, fixed: true },
	betMenu: { open: `__SNAILS_PANEL__({name:'betAmountMenu'})`, box: '.bet-panel', fixed: true },
	/** it stands over a page of its own: a replay link */
	replay: { link: { replay: 'true', game: 'g', version: '1', mode: 'royalgilt', event: '1', amount: '1000000', book: 'royalgilt.maxWin' }, box: '.replay-card', fixed: true },
};
const panels = Object.entries(PANELS).filter(([name]) => list('panels', 'all', Object.keys(PANELS)).includes(name));

/** in the page: the panel at its full height, then every line of text against its own box and against every other */
const MEASURE = (box, floor, fixed) => `(() => {
	const panel = [...document.querySelectorAll('${box}')].at(-1);
	if (!panel) return { bad: ['the panel did not open'] };
	const bad = [];
	if (panel.scrollWidth > panel.clientWidth + 1) bad.push('scrolls sideways: ' + panel.scrollWidth + ' > ' + panel.clientWidth);
	const win = panel.getBoundingClientRect();
	if (win.left < -1 || win.right > innerWidth + 1) bad.push('the panel leaves the window');
	if (${fixed} && (win.top < -1 || win.bottom > innerHeight + 1 || panel.scrollHeight > panel.clientHeight + 1)) bad.push('the card is higher than the window: ' + Math.round(win.top) + ' to ' + Math.round(win.bottom) + ', inside ' + panel.scrollHeight + '/' + panel.clientHeight);
	// a card's own words may not be scrolled away either: there is no bar that says so
	if (${fixed && box === CARD}) for (const el of panel.querySelectorAll('*')) if (/auto|scroll/.test(getComputedStyle(el).overflowY) && el.scrollHeight > el.clientHeight + 1) bad.push('words under the edge: ' + el.scrollHeight + ' in ' + el.clientHeight);
	const walker = document.createTreeWalker(panel, NodeFilter.SHOW_TEXT);
	const words = [], pen = document.createElement('canvas').getContext('2d');
	let least = 99, holes = 0;
	while (walker.nextNode()) {
		const node = walker.currentNode, text = node.textContent.trim();
		if (!text) continue;
		let el = node.parentElement;
		const css = getComputedStyle(el);
		if (css.visibility === 'hidden' || !el.getClientRects().length || parseFloat(css.fontSize) < 1) continue;
		if (/\\{\\w+\\}|undefined|NaN/.test(text)) bad.push('unfilled: ' + text.slice(0, 60));
		const size = parseFloat(css.fontSize);
		// the word in a small picture of a button (ui/BarIcon.svelte): its size is the drawing's, and the control's name stands beside it
		const drawn = el.namespaceURI.endsWith('svg');
		if (size < least && !drawn) least = size;
		if (size < ${floor - 0.05} && !drawn) bad.push(size.toFixed(1) + ' px: ' + text.slice(0, 40));
		while (getComputedStyle(el).display === 'inline') el = el.parentElement;
		// rows of a list that scrolls inside the panel: only the ones that show
		let list = el;
		while (list !== panel && !(/auto|scroll/.test(getComputedStyle(list).overflowY) && list.scrollHeight > list.clientHeight + 1)) list = list.parentElement;
		const seen = list === panel ? null : list.getBoundingClientRect();
		const room = el.getBoundingClientRect(), range = document.createRange();
		range.selectNodeContents(node);
		for (const r of range.getClientRects()) {
			if (r.width < 1 || (seen && (r.top < seen.top || r.bottom > seen.bottom))) continue;
			if (r.left < room.left - 1.5 || r.right > room.right + 1.5) { bad.push('out of its box by ' + Math.round(Math.max(room.left - r.left, r.right - room.right)) + ': ' + text.slice(0, 40)); break; }
			if (r.left < win.left || r.right > win.right || r.top < win.top - 1 || r.bottom > win.bottom + 1) { bad.push('out of the panel: ' + text.slice(0, 40)); break; }
			// the marks over a capital (Ö, İ, Ã) stand above the line's box: what clips there cuts them off for good, no one can
			// scroll above the first line
			pen.font = css.fontStyle + ' ' + css.fontWeight + ' ' + css.fontSize + ' ' + css.fontFamily;
			const ink = pen.measureText(css.textTransform === 'uppercase' ? text.toLocaleUpperCase(document.documentElement.lang || undefined) : text);
			// a word in a drawing (ui/BarIcon.svelte) is as large as the drawing makes it
			const k = drawn ? r.height / (ink.fontBoundingBoxAscent + ink.fontBoundingBoxDescent) : 1;
			const top = (r.top + r.bottom) / 2 + (k * (ink.fontBoundingBoxAscent - ink.fontBoundingBoxDescent)) / 2 - k * ink.actualBoundingBoxAscent;
			for (let clip = el; clip && clip !== document.body; clip = clip.parentElement) {
				if (getComputedStyle(clip).overflowY === 'visible') continue;
				const edge = clip.getBoundingClientRect().top + clip.clientTop - clip.scrollTop;
				if (top < edge - 0.5) { bad.push('its marks are cut off by ' + (edge - top).toFixed(1) + ' px: ' + text.slice(0, 40)); break; }
			}
			// the ink of a line, not its leading
			const pad = Math.max(0, (r.height - size) / 2);
			words.push({ l: r.left, r: r.right, t: r.top + pad, b: r.bottom - pad, text, node });
		}
	}
	// the close button stands over the corner of every panel
	const close = [...document.querySelectorAll('.pop-up-wrap .close-button')].at(-1)?.getBoundingClientRect();
	if (close) words.push({ l: close.left, r: close.right, t: close.top, b: close.bottom, text: 'the close button', node: null });
	for (let i = 0; i < words.length; i++) for (let j = i + 1; j < words.length; j++) {
		const a = words[i], b = words[j];
		if (a.node === b.node) continue;
		if (Math.min(a.r, b.r) - Math.max(a.l, b.l) > 2 && Math.min(a.b, b.b) - Math.max(a.t, b.t) > 3) bad.push('lies on another: "' + a.text.slice(0, 24) + '" / "' + b.text.slice(0, 24) + '"');
	}
	return { bad: [...new Set(bad)].slice(0, 8), least: Math.round(least * 10) / 10, words: words.length };
})()`;
const UNROLL = `(() => {
	const style = document.createElement('style');
	style.id = '__copy_audit__';
	style.textContent = '.pop-up-wrap{position:absolute!important;inset:0 0 auto 0!important;display:block!important;height:auto!important;min-height:100%!important;overflow:visible!important}.pop-up-wrap .top-layer{position:static!important;display:block!important;height:auto!important;overflow:visible!important}.marg-book,.marg-buy{margin:0 auto!important;max-height:none!important}.marg-pays .head{position:static!important}*{animation:none!important;transition:none!important}';
	document.head.append(style);
	return true;
})()`;

let problems = 0;
let looked = 0;
const page = await openPage({ seconds: 60 + langs.length * sizes.length * panels.length * 8, base: arg('url') });
const { run } = page;
for (const lang of langs) {
	const boot = async (link = {}) => {
		await page.boot(lang, { currency: social ? 'XGC' : 'USD', ...(social ? { social: 'true' } : {}), ...link });
		await run('(window.__copy_audit_page__ = 1, document.fonts.ready.then(() => 1))');
	};
	await page.shape(sizes[0]);
	let at = null;
	for (const [name, { open, link, box, fixed }] of panels) for (const [width, height] of sizes) {
		const size = `${width}x${height}`;
		let got;
		await page.shape([width, height]);
		if (at !== (link ?? 'game')) await boot(link);
		at = link ?? 'game';
		// a page vite has reloaded in the meantime is booted again and the panel opened once more
		for (let turn = 0; turn < 3; turn++) {
			try {
				if (open) await run(`(async () => (${open}, 1))()`);
				await sleep(open ? 450 : 200);
				if (!(await run('window.__copy_audit_page__ === 1'))) throw new Error('reloaded');
				if (!fixed) await run(`document.getElementById('__copy_audit__') ? 1 : ${UNROLL}`);
				await sleep(150);
				got = await run(MEASURE(box, floorOf(width, height), !!fixed));
				if (social) {
					const said = await run(`((box) => box.innerText + ' ' + [...box.querySelectorAll('[aria-label],[alt],[title]')].map((el) => [el.ariaLabel, el.alt, el.title].join(' ')).join(' '))([...document.querySelectorAll('${box}')].at(-1))`);
					for (const [word] of said.matchAll(restricted)) got.bad.push(`a word social play may not use: ${word}`);
					got.bad = [...new Set(got.bad)];
				}
				if (shots.includes(lang)) {
					const clip = await run(`(() => { const r = [...document.querySelectorAll('${box}')].at(-1).getBoundingClientRect(); return ${!!fixed} ? { x: 0, y: 0, width: innerWidth, height: innerHeight, scale: 1 } : { x: 0, y: Math.max(0, r.top + scrollY - 8), width: innerWidth, height: Math.max(innerHeight, r.height + 16), scale: 1 }; })()`);
					const { data } = await page.cdp('Page.captureScreenshot', { format: 'jpeg', quality: 80, captureBeyondViewport: true, clip });
					writeFileSync(path.join(out, `${name}-${size}-${social ? 'social' : lang}.jpg`), Buffer.from(data, 'base64'));
				}
				if (await run('window.__copy_audit_page__ === 1')) break;
			} catch (error) {
				got = { bad: [String(error).slice(0, 120)] };
			}
			await boot(link);
		}
		await run(`(document.getElementById('__copy_audit__')?.remove(), __SNAILS_PANEL__(null), 1)`).catch(() => null);
		await sleep(150);
		looked++;
		if (got.bad.length) problems++;
		console.log(`${got.bad.length ? 'BAD' : 'ok '} ${size} ${social ? 'social' : lang} ${name}: ${got.words ?? 0} lines, smallest ${got.least ?? '?'} px${got.bad.length ? `\n      ${got.bad.join('\n      ')}` : ''}`);
	}
}
console.log(`${looked} panels looked at, ${problems} with something wrong. ${shots.length ? out : ''}`);
process.exit(problems ? 1 : 0);
