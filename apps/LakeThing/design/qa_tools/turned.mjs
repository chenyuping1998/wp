#!/usr/bin/env node
/**
 * Are the figures still whole after a phone was turned and turned back? The numbers on the doors, the total and WIN are set from glyphs
 * that are drawn once for each size (src/game/inkFigures.ts); a turn throws one set away and draws another on the same canvas, and on a
 * screen of two or three px to one they once came out twice too large and cut off.
 *
 *   node design/qa_tools/turned.mjs [--sizes 390x844,320x568] [--out <folder>: the pictures] [--url http://localhost:3072]
 *
 * It takes the wall and WIN before and after, and counts the px that are not the same. The show's clock stands still for that, at the same
 * second in both pictures (src/game/showTime.svelte.ts holdTime): a label that curls, a stool that rocks and the lamp behind it would be
 * counted as well. A third picture with nothing turned says whether everything really stands still. Needs `pnpm dev`. Exit 1 when they differ.
 *
 *   --prove   src/game/inkFigures.ts is served without the line that puts a canvas back as it was: that has to be noticed. No file is changed
 */
import { mkdirSync } from 'node:fs';
import path from 'node:path';

import { arg, its, openPage, sizesOf, sleep } from './page.mjs';

/** share of the px that may differ; a set of glyphs gone wrong was 14 % */
const SAME = 0.01;
/** ... and with nothing turned at all: what still moves although the clock stands */
const STILL = 0.001;
const prove = process.argv.includes('--prove');
const out = arg('out', '') && path.resolve(arg('out', ''));
if (out) mkdirSync(out, { recursive: true });
const sizes = sizesOf(arg('sizes', '390x844,320x568'));
const page = await openPage({ seconds: 60 + sizes.length * 90, base: arg('url', 'http://localhost:3072') });
let wrong = 0;
if (prove) {
	const RESET = '.resetTransform()';
	await page.cdp('Fetch.enable', { patterns: [{ urlPattern: '*/src/game/inkFigures.ts*', requestStage: 'Response' }] });
	page.on('Fetch.requestPaused', async ({ requestId, responseHeaders }) => {
		const { body, base64Encoded } = await page.cdp('Fetch.getResponseBody', { requestId });
		const code = base64Encoded ? Buffer.from(body, 'base64').toString('utf8') : body;
		if (!code.includes(RESET)) throw new Error(`${RESET} is not in inkFigures.ts any more: this counterexample has to be written anew`);
		await page.cdp('Fetch.fulfillRequest', { requestId, responseCode: 200, responseHeaders: responseHeaders.filter(({ name }) => !/content-length|etag|cache-control/i.test(name)), body: Buffer.from(code.replaceAll(RESET, '.save()')).toString('base64') });
	});
}
for (const [width, height] of sizes) for (const sharp of [2, 3]) {
	const turn = async (w, h) => {
		await page.cdp('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: sharp, mobile: false });
		// long enough for what is not used any more to be thrown away
		await sleep(3200);
	};
	const picture = async (name) => {
		if (out) await page.shot(path.join(out, `${width}x${height}@${sharp}-${name}.jpg`));
		return (await page.cdp('Page.captureScreenshot', { format: 'png' })).data;
	};
	await turn(width, height);
	await page.boot('en');
	await page.run(`(window.__LAKE_FEATURE__.page({ gameType: 'basegame', lake: [7, 9, 9, 13, 9, 6], over: true }), 1)`);
	// until all of it stands there and nothing is asked of it any more
	await sleep(2500);
	const held = await page.run(`window.__LAKE_FEATURE__.hold(performance.now() / 1000)`);
	await sleep(400);
	const before = await picture('before');
	await sleep(1500);
	const still = await picture('still');
	await turn(height, width);
	await turn(width, height);
	await turn(height, width);
	await turn(width, height);
	const after = await picture('after');
	if ((await page.run(`window.__LAKE_FEATURE__.hold(${held})`)) !== held) throw new Error('the clock did not stand still');
	const differs = (other) => page.run(`(async () => {
		const { pageLayout } = await import('/src/game/pageLayout.ts');
		const { barSpots } = await import(${its('/src/game/barSpots.svelte.ts')});
		const { lake } = pageLayout({ width: ${width}, height: ${height} }, 'mg');
		const read = async (data) => {
			const image = await createImageBitmap(await (await fetch('data:image/png;base64,' + data)).blob());
			const context = new OffscreenCanvas(image.width, image.height).getContext('2d', { willReadFrequently: true });
			context.drawImage(image, 0, 0);
			return ([x, y, w, h]) => context.getImageData(x * ${sharp}, y * ${sharp}, w * ${sharp}, h * ${sharp}).data;
		};
		const [one, two] = [await read(${JSON.stringify(before)}), await read(${JSON.stringify(other)})];
		const places = { 'the wall': [lake.x, lake.y, lake.width, lake.height], WIN: [barSpots.win.x - 40, barSpots.win.top, 80, 36] };
		return Object.fromEntries(Object.entries(places).map(([what, place]) => {
			const [a, b] = [one(place), two(place)];
			let count = 0;
			for (let i = 0; i < a.length; i += 4) count += Math.abs(a[i] - b[i]) > 60;
			return [what, count / (a.length / 4)];
		}));
	})()`);
	for (const [other, least, words] of [[still, STILL, 'nothing turned'], [after, SAME, 'turned twice and back']]) for (const [what, share] of Object.entries(await differs(other))) {
		if (share > least) wrong++;
		console.log(`${share > least ? 'FAIL' : 'OK  '} ${width}x${height} at ${sharp} px to one, ${words}: ${(share * 100).toFixed(2)} % of ${what} is not as it was`);
	}
}
if (prove) {
	console.log(wrong ? 'noticed: canvases that are not put back as they were' : 'MISSED: canvases that are not put back as they were');
	process.exit(wrong ? 0 : 1);
}
process.exit(wrong ? 1 : 0);
