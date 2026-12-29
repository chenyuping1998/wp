#!/usr/bin/env node
/**
 * The lead on the page of a card and the one beside the board are one person: from one frame to the next nobody changes size or place at once, and there are never two. Reads
 * every frame of a feature's way in (and, with --total, of its way out) where the figures stand on the screen and how high they are. What the cover hides does not count.
 *
 *   node design/qa_tools/one_of_her.mjs [--book base.trigHold] [--sizes 1440x900,1024x768,480x320] [--turbo 0] [--total] [--out <folder>]
 *
 * Exit 1 on a step in size of more than SIZE, a jump of more than JUMP of her height that is not a walk's, or two of them. One headless Chrome. Needs `pnpm dev`.
 */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { arg, its, openPage, sizesOf, sleep } from './page.mjs';

/** a frame may be late: shares for a 60th of a second */
const [SIZE, JUMP] = [0.045, 0.16];
const book = arg('book', 'base.trigHold');
const sizes = sizesOf(arg('sizes', '1440x900,1024x768,480x320'));
const turbo = Number(arg('turbo', '0'));
const total = process.argv.includes('--total');
const out = arg('out', '');
if (out) mkdirSync(out, { recursive: true });
const { state } = JSON.parse(readFileSync(path.resolve(import.meta.dirname, '../../src/dev/devBooks.json'), 'utf8'))[book][0];
const from = state.findIndex(({ type }) => type === 'freeSpinEnd') - 1;
const page = await openPage({ seconds: 60 + sizes.length * 60 });
await page.cdp('Page.addScriptToEvaluateOnNewDocument', { source: 'window.__LAKE_TRACE__ = []' });

const WATCH = `(async () => {
	const { sceneCover } = await import(${its('/src/game/sceneCover.svelte.ts')});
	const { stateGame } = await import(${its('/src/game/stateGame.svelte.ts')});
	const app = window.__ef.stateApp.pixiApplication;
	const rows = (window.__HER__ = []);
	const found = [];
	const walk = (node) => {
		if (!node.visible || node.alpha < 0.05) return;
		if (node.children?.some(({ label }) => label === 'torso')) {
			const { a, b, tx, ty } = node.worldTransform;
			found.push({ tall: Math.hypot(a, b) * 1500, x: tx, y: ty });
			return;
		}
		node.children?.forEach(walk);
	};
	app.ticker.add(() => {
		found.length = 0;
		walk(app.stage);
		rows.push({ t: performance.now(), shut: sceneCover.shut, card: stateGame.featureSplashShow, scene: stateGame.scene, wide: app.screen.width, who: found.map((one) => ({ ...one })) });
	}, null, -100);
	return 1;
})()`;

let bad = 0;
for (const size of sizes) {
	await page.shape(size);
	// a round that was left before its end goes on by itself once the opening card is turned over by hand
	await page.boot('en', total ? { book, resume: String(from), skipLoading: null } : { book });
	if (turbo) await page.run(`(window.__LAKE_TURBO__?.(${turbo}), 1)`);
	await page.run(WATCH);
	if (!total) await page.run(`(window.__LAKE_EMIT__({ type: 'bet' }), 1)`);
	const done = total ? `window.__LAKE_TRACE__.some((r) => r.type === 'freeSpinEnd' && r.phase === 'exit')` : `window.__LAKE_TRACE__.some((r) => r.type === 'updateFreeSpin' && r.phase === 'enter')`;
	for (let i = 0; i < 200 && !(await page.run(done)); i++) await sleep(150);
	await sleep(500);
	const rows = JSON.parse(await page.run('JSON.stringify(window.__HER__)'));
	if (out) writeFileSync(path.join(out, `${book}-${size.join('x')}${total ? '-total' : ''}.json`), JSON.stringify(rows));
	const hidden = ({ shut }) => shut >= 0.99;
	const wrong = [];
	const heights = new Set();
	let steps = 0;
	rows.forEach((row, n) => {
		if (hidden(row)) return;
		const here = row.who.filter(({ x, tall }) => x > -tall * 0.24);
		if (here.length > 1) wrong.push(`${((row.t - rows[0].t) / 1000).toFixed(2)} s: ${here.length} of them`);
		if (row.card) here.forEach(({ tall }) => heights.add(tall.toFixed(1)));
		const before = rows[n - 1];
		if (!before || hidden(before) || row.t - before.t > 200) return;
		const was = before.who.filter(({ x, tall }) => x > -tall * 0.24);
		if (was.length !== 1 || here.length !== 1) {
			// she may only come and go outside of the page: not from one frame to the next in the middle of it
			if (was.length + here.length === 1 && [...was, ...here][0].x > 0 && before.card !== row.card) wrong.push(`${((row.t - rows[0].t) / 1000).toFixed(2)} s: ${here.length ? 'there all at once' : 'gone all at once'}`);
			return;
		}
		const late = Math.max(1, (row.t - before.t) / 16.7);
		const [a, b] = [was[0], here[0]];
		const grows = Math.abs(b.tall / a.tall - 1) / late;
		steps = Math.max(steps, grows);
		if (grows > SIZE) wrong.push(`${((row.t - rows[0].t) / 1000).toFixed(2)} s: ${a.tall.toFixed(1)} -> ${b.tall.toFixed(1)} px high in one frame`);
		const goes = Math.hypot(b.x - a.x, b.y - a.y) / a.tall / late;
		if (goes > JUMP) wrong.push(`${((row.t - rows[0].t) / 1000).toFixed(2)} s: ${Math.hypot(b.x - a.x, b.y - a.y).toFixed(0)} px away in one frame`);
	});
	const last = rows.at(-1)?.who[0];
	console.log(`${size.join('x')} ${book}${total ? ' total' : ''}: ${rows.length} frames; on the card ${[...heights].join(' / ') || 'nobody'} px high, after it ${last?.tall.toFixed(1)}; the largest step in size ${(steps * 100).toFixed(1)} %${wrong.length ? `\n  WRONG ${wrong.slice(0, 8).join('\n  WRONG ')}` : '. OK'}`);
	if (wrong.length || !heights.size) bad++;
}
process.exit(bad ? 1 : 0);
