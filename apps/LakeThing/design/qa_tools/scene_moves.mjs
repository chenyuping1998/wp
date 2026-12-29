#!/usr/bin/env node
/**
 * What is really seen moving behind the board (house rule C2), counted on pictures of the page; design/check_scene_layout.mjs counts the same
 * from the layout alone. The show's clock is put on a row of seconds (src/game/showTime.svelte.ts holdTime), one picture each, and in every
 * thing's own place the px are counted that are not the same as a moment before. What lies in front of the room (board, logo, plate, lead,
 * bar, clock) is left out, and so is whatever another moving thing reaches: nobody is counted for his neighbour. The tree's shadow is over the whole wall
 * and is taken off for it (`--shade`: it stays, for the pictures). Needs `pnpm dev`.
 *
 *   node design/qa_tools/scene_moves.mjs [--sizes 1440x900,...] [--scenes mg,hold,big,sky] [--out <folder for the pictures>]
 */
import { mkdirSync } from 'node:fs';
import path from 'node:path';

import { arg, openPage, sizesOf, sleep } from './page.mjs';

const sizes = sizesOf(arg('sizes', '1440x900,1920x1080,1024x768,390x844,375x667,768x1024'));
const scenes = arg('scenes', 'mg,hold,big,sky').split(',');
const out = arg('out', '');
if (out) mkdirSync(out, { recursive: true });
/** seconds of the clock: `STEP` apart, over a whole gust and more */
const [FROM, STEP, SHOTS] = [600, 1.3, 9];
/** how different a px has to be, 0 to 765, and how many of them: less than that nobody sees */
const [DIFFERENT, SEEN] = [36, 24];
/** `always` is: at this share of the moments, whenever one looks */
const OFTEN = 0.6;
const LEAST = 3;
const VIEW = {
	mg: { gameType: 'basegame', lake: [0, 2, 0, 3, 0, 0] },
	hold: { feature: 'hold', lake: [2, 3, 0, 4, 1, 0], spin: 3, spins: 10 },
	big: { feature: 'big', lake: [1, 2, 1, 1, 1, 1], product: 2, spin: 3, spins: 10 },
	// ... after the roof is through
	sky: { feature: 'big', lake: [2, 3, 5, 4, 1, 7], product: 840, spin: 3, spins: 10 },
};
const page = await openPage({ seconds: Number(arg('seconds', 600)) });
await page.shape(sizes[0]);
await page.boot('en');
if (!process.argv.includes('--shade')) await page.run(`(window.__LAKE_FEATURE__.shade(false), 1)`);
let wrong = 0;
for (const view of scenes) {
	const scene = view === 'sky' ? 'big' : view;
	await page.run(`(window.__LAKE_FEATURE__.hold(null), window.__LAKE_FEATURE__.page(${JSON.stringify(VIEW[view])}), 1)`);
	await sleep(2500);
	for (const [width, height] of sizes) {
		await page.shape([width, height]);
		await sleep(1200);
		const [shots, things] = [[], []];
		for (let n = 0; n < SHOTS; n++) {
			await page.run(`window.__LAKE_FEATURE__.hold(${FROM + n * STEP})`);
			await sleep(180);
			shots.push((await page.cdp('Page.captureScreenshot', { format: 'png' })).data);
			things.push(await page.run(`Object.entries(window.__LAKE_FEATURE__.things()).filter(([layer]) => layer.split(' ')[0] === ${JSON.stringify(scene)}).flatMap(([, all]) => all)`));
			if (out && n === 0) await page.shot(path.join(out, `${view}-${width}x${height}.jpg`));
		}
		await page.run(`window.__LAKE_FEATURE__.hold(null)`);
		const got = await page.run(`(async () => {
			const [{ pageLayout }, { takenBy }, { barOn }] = await Promise.all(['/src/game/pageLayout.ts', '/src/game/sceneLayout.ts', '/src/components/ui/mummyBarGeometry.ts'].map((file) => import(file)));
			const canvas = { width: ${width}, height: ${height} };
			const page = pageLayout(canvas, ${JSON.stringify(scene)});
			const taken = takenBy({ scene: ${JSON.stringify(scene)}, page, canvas, bar: barOn(canvas, page, ${JSON.stringify(scene === 'mg' ? 'base' : 'fg')}) });
			const front = Object.entries(taken);
			const context = new OffscreenCanvas(canvas.width, canvas.height).getContext('2d', { willReadFrequently: true });
			const read = async (data) => {
				context.drawImage(await createImageBitmap(await (await fetch('data:image/png;base64,' + data)).blob()), 0, 0);
				return context.getImageData(0, 0, canvas.width, canvas.height).data;
			};
			const pictures = [];
			for (const one of ${JSON.stringify(shots)}) pictures.push(await read(one));
			const moments = ${JSON.stringify(things)};
			const inside = (x, y, { x: a, y: b, width, height }) => x >= a - 1 && y >= b - 1 && x < a + width + 1 && y < b + height + 1;
			const names = [...new Set(moments.flat().filter(({ moves }) => moves !== 'never').map(({ as }) => as))];
			return names.map((name) => {
				const mine = moments.flat().filter(({ as }) => as === name);
				const lowWall = (thing) => taken['low wall'] && thing.box.y >= taken['low wall'].y;
				const counts = pictures.slice(1).map((picture, n) => {
					const pair = [...moments[n], ...moments[n + 1]].filter(({ shown }) => shown);
					const [own, others] = [pair.filter(({ as }) => as === name), pair.filter(({ as, moves }) => as !== name && moves !== 'never')];
					if (!own.length) return 0;
					const wall = own.some(lowWall);
					let count = 0;
					const at = own.map(({ box }) => box);
					const [x0, y0] = [Math.max(0, Math.floor(Math.min(...at.map(({ x }) => x)))), Math.max(0, Math.floor(Math.min(...at.map(({ y }) => y))))];
					const [x1, y1] = [Math.min(canvas.width, Math.max(...at.map(({ x, width }) => x + width))), Math.min(canvas.height, Math.max(...at.map(({ y, height }) => y + height)))];
					for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
						const i = (y * canvas.width + x) * 4;
						const other = Math.abs(picture[i] - pictures[n][i]) + Math.abs(picture[i + 1] - pictures[n][i + 1]) + Math.abs(picture[i + 2] - pictures[n][i + 2]);
						if (other <= ${DIFFERENT}) continue;
						if (!at.some((box) => inside(x, y, box)) || others.some(({ box }) => inside(x, y, box))) continue;
						if (front.some(([what, box]) => !(wall && what === 'low wall') && inside(x, y, box))) continue;
						count++;
					}
					return count;
				});
				return { name, moves: mine.some(({ moves }) => moves === 'always') ? 'always' : 'now', counts };
			});
		})()`);
		const seen = got.filter(({ counts }) => counts.filter((count) => count >= SEEN).length >= counts.length * OFTEN);
		if (seen.length < LEAST) wrong++;
		console.log(`${seen.length < LEAST ? 'FAIL' : 'OK  '} ${`${width}x${height}`.padEnd(9)} ${view.padEnd(4)} ${seen.length} seen moving: ${seen.map(({ name }) => name).join(', ')}`);
		for (const { name, moves, counts } of got) console.log(`       ${name.padEnd(17)} ${moves.padEnd(6)} px a moment: ${counts.join(' ')}`);
	}
}
process.exit(wrong ? 1 : 0);
