#!/usr/bin/env node
/**
 * Plays dev books one after another in one headless Chrome and says how long each round took, from the press to the next one that
 * counts, and the longest frame of every part of it, and the longest the graphics card had to work on one.
 *
 *   node design/qa_tools/walk.mjs --books base.dead,base.stirHit [--turbo 0,1,2] [--size 1440x900] [--fresh] [--times 1]
 *        [--auto 3] [--answer 150] [--cues] [--shots "<event>:<s>,..." [--max 1] --out <folder>] [--json <file>] [--seconds 900]
 *
 * --fresh   a new page for every round: the first time everything is drawn, that is where frames hang
 * --cues    what the leads were told, and when
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { arg, openPage, sizesOf, sleep } from './page.mjs';

const flag = (name) => process.argv.includes(`--${name}`);
const books = arg('books', '').split(',').filter(Boolean);
const tiers = arg('turbo', '0').split(',').map(Number);
/** ms the server takes for every answer; the mock one takes none */
const answer = Number(arg('answer', '0'));
/** so many rounds in a row, by themselves */
const auto = Number(arg('auto', '0'));
const [size] = sizesOf(arg('size', '1440x900'));
const out = arg('out', '');
const shots = arg('shots', '').split(',').filter(Boolean).map((s) => ({ type: s.split(':')[0], delay: Number(s.split(':')[1]) }));
/** of one kind of event */
const most = Number(arg('max', '1'));
if (out) mkdirSync(path.resolve(out), { recursive: true });

const page = await openPage({ seconds: Number(arg('seconds', '900')), base: arg('url', 'http://localhost:3072') });
await page.shape(size);
const modeOf = (book) => (book.includes('.') ? book.split('.')[0] : 'base').toUpperCase();
/** every frame, with how long it took; and the first moment the round is over and Spin would answer */
const WATCH = `(() => {
	const w = (window.__WALK__ = { frames: [], long: [], gpu: [], start: 0, idle: 0 });
	// how long the graphics card is still busy with what a frame has asked for: pictures that go up, shaders that are built
	const device = window.__ef.stateApp.pixiApplication?.renderer?.gpu?.device;
	new PerformanceObserver((list) => { for (const e of list.getEntries()) w.long.push([e.startTime, e.duration]); }).observe({ entryTypes: ['longtask'] });
	let last = performance.now();
	requestAnimationFrame(function tick(now) {
		if (w.start && !w.idle) { w.frames.push([now, now - last]); if (now - w.start > 200 && window.__LAKE_IDLE__()) w.idle = now; }
		last = now;
		if (device && w.start && !w.idle) { const at = performance.now(); void device.queue.onSubmittedWorkDone().then(() => w.gpu.push([at, performance.now() - at])); }
		requestAnimationFrame(tick);
	});
	return 1;
})()`;

const rows = [];
let drawnBy = '';
let booted = '';
for (let round = 0; round < Number(arg('times', '1')); round++) for (const book of books) for (const turbo of tiers) {
	const name = `${book}@${turbo}`;
	if (flag('fresh') || booted !== book) {
		await page.boot('en', { book });
		booted = book;
		await page.run(WATCH);
		drawnBy ||= await page.run(`(() => { const gl = document.createElement('canvas').getContext('webgl2'); const info = gl?.getExtension('WEBGL_debug_renderer_info'); return info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : 'no webgl'; })()`).then((what) => (console.log(`drawn by ${what}`), what));
		if (answer) await page.run(`(() => { const ask = window.fetch.bind(window); window.fetch = (...what) => new Promise((go) => setTimeout(go, ${answer})).then(() => ask(...what)); return 1; })()`);
		await sleep(1200);
	}
	// after a purchase the bar goes back to the plain mode by itself
	await page.run(`window.__LAKE_BETMODE__('${modeOf(book)}')`);
	await page.run(`window.__LAKE_TURBO__(${turbo})`);
	await page.run(`(() => { const w = window.__WALK__; w.frames.length = w.long.length = w.gpu.length = 0; w.idle = 0; window.__LAKE_TRACE__ = []; w.start = performance.now(); window.__ef.stateBet.autoSpinsCounter = ${auto}; window.__LAKE_EMIT__({ type: ${auto} ? 'autoBet' : 'bet' }); return 1; })()`);
	const taken = new Set();
	for (let i = 0; i < 6000; i++) {
		const now = await page.run(`({ idle: window.__WALK__.idle, at: performance.now(), trace: window.__LAKE_TRACE__.filter((r) => r.phase === 'enter').map((r) => [r.type, r.t, window.__LAKE_TRACE__.find((q) => q.phase === 'exit' && q.i === r.i)?.t ?? 1e12]) })`);
		if (now.idle) break;
		const due = [];
		for (const shot of shots) now.trace.filter(([type]) => type === shot.type).forEach(([, at, gone], n) => {
			const id = `${shot.type}${n + 1}-${shot.delay}`;
			if (taken.has(id) || now.at < at + shot.delay * 1000 || at + shot.delay * 1000 > gone || n >= most) return;
			taken.add(id);
			due.push(path.resolve(out, `${name}-${id}.jpg`));
		});
		// a picture holds the page up: these are to look at, not to measure
		for (const file of due) await page.shot(file);
		await sleep(40);
	}
	const got = await page.run(`(() => { const w = window.__WALK__; return { start: w.start, idle: w.idle, frames: w.frames, long: w.long, gpu: w.gpu, trace: window.__LAKE_TRACE__, cast: window.__LAKE_CAST__?.().rows ?? [] }; })()`);
	const total = (got.idle - got.start) / 1000;
	const parts = [];
	const open = {};
	for (const row of got.trace) {
		if (row.phase === 'enter') open[row.type] = row.t;
		const worstIn = (list) => Math.max(0, ...list.filter(([at]) => at >= open[row.type] && at <= row.t + 20).map(([, ms]) => ms));
		if (row.phase === 'exit') parts.push({ type: row.type, from: (open[row.type] - got.start) / 1000, seconds: (row.t - open[row.type]) / 1000, frame: worstIn(got.frames), card: worstIn(got.gpu) });
	}
	const worst = Math.max(0, ...got.frames.map(([, ms]) => ms));
	rows.push({ book, turbo, total, worst, parts, cast: got.cast.filter(({ at }) => at >= got.start).map(({ at, ...rest }) => ({ s: (at - got.start) / 1000, ...rest })) });
	const busy = Math.max(0, ...got.long.filter(([at]) => at >= got.start).map(([, ms]) => ms));
	const card = Math.max(0, ...got.gpu.map(([, ms]) => ms));
	Object.assign(rows.at(-1), { busy, card });
	console.log(`${name.padEnd(26)} ${total.toFixed(2)} s  longest frame ${worst.toFixed(0)} ms, over 34 ms ${got.frames.filter(([, ms]) => ms > 34).length} of ${got.frames.length}, longest task ${busy.toFixed(0)} ms, graphics card ${card.toFixed(0)} ms`);
	console.log(parts.filter(({ seconds }) => seconds > 0.004).map((p) => `  ${p.type} @${p.from.toFixed(2)} ${p.seconds.toFixed(2)}s ${p.frame.toFixed(0)}ms, card ${p.card.toFixed(0)}ms`).join('\n'));
	// when they were, to be looked up in the show
	const late = (list, ms) => list.filter(([, took]) => took > ms).map(([at, took]) => `${((at - got.start) / 1000).toFixed(2)} (${took.toFixed(0)} ms)`).join(', ');
	if (worst > 20) console.log(`  late frames at ${late(got.frames, 20)}`);
	if (card > 20) console.log(`  graphics card slow at ${late(got.gpu, 20)}`);
	if (flag('cues')) console.log(`  cues ${rows.at(-1).cast.map(({ s, who, cue }) => `${s.toFixed(2)} ${who} ${cue}`).join(' | ')}`);
}
if (arg('json', '')) writeFileSync(path.resolve(arg('json')), JSON.stringify(rows));
process.exit(0);
