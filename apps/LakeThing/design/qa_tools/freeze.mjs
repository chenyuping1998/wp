#!/usr/bin/env node
/**
 * Does the page go on DRAWING once pictures were thrown away? Pixi unloads what was not drawn for 60 s; one destroyed source in a batch
 * it was once drawn with, and that throws in the middle of a frame: the ticker stops, sound and flow go on (Rap Sheet v38; here 12-28).
 * Makes that clean-up happen after a second instead of a minute, plays rounds through every room, and counts drawn frames.
 *
 *   node design/qa_tools/freeze.mjs [--books trigHold,trigBig,bigWin] [--size 1440x900] [--seconds 100]
 *
 * Prints who destroyed a source (stack), every page error, and the longest time without a drawn frame. Exit 1 on an error or a stop over 0.5 s.
 */
import { arg, openPage, sleep, sizesOf } from './page.mjs';

const seconds = +arg('seconds', '100');
const page = await openPage({ seconds: seconds + 60, base: arg('url', 'http://localhost:3072') });
await page.shape(sizesOf(arg('size', '1440x900'))[0]);
await page.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `window.__bad = []; addEventListener('error', (e) => __bad.push(String(e.error?.stack ?? e.message).slice(0, 900)));` });
await page.boot('en', { book: arg('books', 'trigHold,trigBig,bigWin') });
await page.run(`(() => {
	const app = window.__ef.stateApp.pixiApplication, { renderer } = app;
	Object.assign(renderer.textureGC, { maxIdle: 60, checkCountMax: 20 });
	window.__gone = {};
	const seen = new Set();
	const hook = () => { for (const source of renderer.texture.managedTextures) {
		if (seen.has(source)) continue; seen.add(source);
		source.once('destroy', () => { const who = source.label + ' ' + source.uploadMethodId + ' ' + source.pixelWidth + 'x' + source.pixelHeight + '\\n' + new Error().stack.split('\\n').slice(2, 12).join('\\n'); __gone[who] = (__gone[who] ?? 0) + 1; });
	} };
	window.__drawn = { n: 0, last: performance.now(), longest: 0, at: 0 };
	const render = renderer.render.bind(renderer);
	renderer.render = (...all) => { const out = render(...all); const now = performance.now(); if (now - __drawn.last > __drawn.longest) { __drawn.longest = now - __drawn.last; __drawn.at = now; } __drawn.last = now; __drawn.n++; hook(); return out; };
	return 1;
})()`);
const until = Date.now() + seconds * 1000;
while (Date.now() < until) {
	await page.cdp('Input.dispatchKeyEvent', { type: 'keyDown', key: ' ', code: 'Space', windowsVirtualKeyCode: 32 });
	await page.cdp('Input.dispatchKeyEvent', { type: 'keyUp', key: ' ', code: 'Space', windowsVirtualKeyCode: 32 });
	await sleep(900);
}
const { gone, bad, drawn, now } = await page.run(`({ gone: __gone, bad: __bad, drawn: __drawn, now: performance.now() })`);
const longest = Math.max(drawn.longest, now - drawn.last);
for (const [who, times] of Object.entries(gone)) console.log(`destroyed ${times}×: ${who}`);
for (const text of bad) console.log(`ERROR ${text}`);
console.log(`${drawn.n} frames drawn, longest without one ${Math.round(longest)} ms, ${Object.keys(gone).length} kinds of source destroyed, ${bad.length} errors`);
process.exit(bad.length || longest > 500 ? 1 : 0);
