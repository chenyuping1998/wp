#!/usr/bin/env node
/**
 * One round, picture by picture, the whole window: for what crosses the board, the sheets and the scene (acts_film.mjs is for one cell).
 * The clock is stepped (stepped.mjs), 60 pictures a second. Needs `pnpm dev`.
 *
 *   node design/qa_tools/round_film.mjs --out <folder> --book base.stirHit [--size 1440x900] [--lang en] [--mode BASE] [--tier 0|1|2] [--dpr 1]
 *        [--on <event>[:enter|exit][#n]] [--from 0] [--to 120] [--every 6]      pictures from `from` to `to` sixtieths after the event (left out: after the bet)
 *        [--clip x,y,w,h]                                                        only this part of the window
 *   node design/qa_tools/round_film.mjs --jobs <file.json>                       a list of such rounds, in one Chrome: [{ "out": ..., "book": ..., "size": ... }]
 *
 * The files are named <book>-<size>-t<sixtieths after the bet>. Prints the trace of the events with their times.
 */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { arg, openPage, sleep } from './page.mjs';
import { stepped } from './stepped.mjs';

const jobs = process.argv.includes('--jobs') ? JSON.parse(readFileSync(arg('jobs'), 'utf8')) : [Object.fromEntries(['out', 'book', 'size', 'lang', 'mode', 'tier', 'dpr', 'on', 'from', 'to', 'every', 'clip', 'name'].map((name) => [name, arg(name)]).filter(([, value]) => value !== undefined))];
const page = await openPage({ seconds: Number(arg('seconds', 3000)) });
await stepped(page);
let booted = '';
for (const job of jobs) {
	const { out, book, size = '1440x900', lang = 'en', mode = 'BASE', tier = 0, dpr = 1, on = '', from = 0, to = 120, every = 6, clip = '', name = book.replace(/^base\./, ''), link = {} } = job;
	const [width, height] = size.split('x').map(Number);
	mkdirSync(out, { recursive: true });
	await page.cdp('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: Number(dpr), mobile: false });
	const address = JSON.stringify([book, lang, link]);
	if (booted !== address) {
		await page.boot(lang, { book, ...link });
		booted = address;
	}
	await sleep(900);
	const [, event, phase = 'enter', count = '1'] = /^(\w+)(?::(\w+))?(?:#(\d+))?$/.exec(on) ?? [];
	await page.run(`(async () => {
		window.__STEP__.hold();
		window.__LAKE_TURBO__(${Number(tier)});
		if (${JSON.stringify(mode)} !== 'BASE') window.__LAKE_BETMODE__(${JSON.stringify(mode)});
		await window.__STEP__.on(4);
		window.__LAKE_TRACE__ = [];
		window.__T__ = 0;
		window.__LAKE_EMIT__({ type: 'bet' });
		const there = () => ${event ? `window.__LAKE_TRACE__.filter((row) => row.type === ${JSON.stringify(event)} && row.phase === ${JSON.stringify(phase)}).length >= ${Number(count)}` : 'true'};
		const seen = [];
		window.__MARKS__ = seen;
		let known = 0;
		window.__GO__ = async (n, until) => {
			for (let i = 0; i < n; i++) {
				await window.__STEP__.on(1);
				window.__T__++;
				for (const row of window.__LAKE_TRACE__.slice(known)) seen.push(window.__T__ + ' ' + row.type + ' ' + row.phase);
				known = window.__LAKE_TRACE__.length;
				if (until?.()) return true;
			}
			return false;
		};
		if (${Boolean(event)}) await window.__GO__(9000, there);
		return 1;
	})()`);
	await page.run(`window.__GO__(${Number(from)}).then(() => 1)`);
	const [x, y, w, h] = clip ? String(clip).split(',').map(Number) : [];
	for (let t = Number(from); t <= Number(to); t += Number(every)) {
		const at = await page.run('window.__T__');
		const { data } = await page.cdp('Page.captureScreenshot', { format: 'jpeg', quality: 90, ...(clip ? { clip: { x, y, width: w, height: h, scale: 1 } } : {}) });
		writeFileSync(path.join(out, `${name}-${size}${lang === 'en' ? '' : `-${lang}`}${Number(tier) ? `-s${tier}` : ''}-t${String(at).padStart(5, '0')}.jpg`), Buffer.from(data, 'base64'));
		await page.run(`window.__GO__(${Number(every)}).then(() => 1)`);
	}
	console.log(`${name} ${size} speed ${tier}: ${(await page.run('window.__MARKS__')).filter((row) => row.endsWith('enter')).map((row) => row.replace(' enter', '')).join(', ')}`);
	// ... and to its end without a picture
	await page.run(`window.__STEP__.on(12000, () => !window.__LAKE_IDLE__()).then(() => (window.__STEP__.free(), 1))`);
	if (mode !== 'BASE') booted = '';
}
process.exit();
