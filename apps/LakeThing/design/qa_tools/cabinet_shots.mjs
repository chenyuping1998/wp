#!/usr/bin/env node
/**
 * The wall over the board as the game draws it, a picture for every state of the cabinet, for design/slots/cabinet_match.py: that holds
 * them part by part to the drawings of new-games/lake-thing/art/s8. The clock stands still, so that nothing rocks and no door stirs.
 *
 *   node design/qa_tools/cabinet_shots.mjs --out <folder> [--size 387x844] [--only six,twos] [--url http://localhost:3072]
 *
 * 387 wide, one px to one: there a reel is as wide as in art/s8/pick/two.png (59 px). wall.json says which wall each picture is of, and
 * where on it the first reel and the frame's upper edge are. Needs `pnpm dev`.
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

import { arg, openPage, sizesOf, sleep } from './page.mjs';

const out = path.resolve(arg('out', 'design/qa/cabinet'));
mkdirSync(out, { recursive: true });
const [size] = sizesOf(arg('size', '387x844'));
const only = arg('only', '').split(',').filter(Boolean);
const base = (lake, more) => ({ gameType: 'basegame', lake, ...more });
const free = (feature, lake) => ({ feature, lake, spin: 5, spins: 12 });
/** `state`: how cabinet.py calls it; `lake`: 0 is an empty place, as in the game */
export const WALLS = {
	six: { state: 'main', view: base([2, 3, 2, 4, 10, 3]) },
	gap: { state: 'main', view: base([0, 2, 0, 3, 0, 0]), gap: [2] },
	short: { state: 'main', view: base([2, 3, 0, 4, 10, 0]), gap: [2, 5] },
	short2: { state: 'main', view: base([0, 3, 2, 0, 10, 3]), gap: [0, 3] },
	short3: { state: 'main', view: base([0, 0, 2, 4, 0, 0]), gap: [1, 4] },
	hold: { state: 'hold', view: free('hold', [2, 1, 2, 4, 1, 3]), quiet: [1, 4] },
	holdMost: { state: 'hold', view: free('hold', [1, 3, 1, 1, 10, 1]), quiet: [0, 2, 3, 5] },
	bigStart: { state: 'grow', view: free('big', [1, 1, 1, 1, 1, 1]) },
	bigGrown: { state: 'grow', view: free('big', [3, 1, 2, 1, 5, 4]) },
	bigMost: { state: 'grow', view: free('big', [10, 20, 21, 30, 10, 20]) },
	n10: { state: 'main', view: base([10, 10, 10, 10, 10, 10]) },
	n20: { state: 'main', view: base([20, 20, 20, 20, 20, 20]) },
	n21: { state: 'main', view: base([21, 21, 21, 21, 21, 21]) },
	n30: { state: 'main', view: base([30, 30, 30, 30, 30, 30]) },
};
const page = await openPage({ seconds: 240, base: arg('url', 'http://localhost:3072') });
await page.shape(size);
await page.boot('en');
// at the very beginning: nothing stirs by itself until the wall has been quiet for a while (components/LakeRow.svelte `calm`)
await page.run(`(window.__LAKE_FEATURE__.hold(0), 1)`);
const walls = {};
for (const [name, { view, ...of }] of Object.entries(WALLS)) {
	if (only.length && !only.includes(name)) continue;
	await page.run(`(window.__LAKE_FEATURE__.page(${JSON.stringify(view)}), 1)`);
	// the light behind the frame in a feature (components/BoardFrame.svelte) shines round the feet and the books: it is no part of the cabinet
	await page.run(`(window.__LAKE_EMIT__({ type: 'boardFrameGlowHide' }), 1)`);
	// the pictures of its scene come in, and the page's letters
	await sleep(900);
	const { cell, lake } = await page.run(`(() => { const { cell, lake } = window.__LAKE_PAGE__(); return { cell, lake }; })()`);
	const clip = { x: 0, y: Math.floor(lake.y + lake.height - 1.75 * cell - 4), width: size[0], height: Math.ceil(1.95 * cell) + 8, scale: 1 };
	writeFileSync(path.join(out, `${name}.png`), Buffer.from((await page.cdp('Page.captureScreenshot', { format: 'png', clip })).data, 'base64'));
	walls[name] = { ...of, nums: view.lake, cell, x: lake.x, y: lake.y + lake.height - clip.y };
}
writeFileSync(path.join(out, 'wall.json'), JSON.stringify(walls, null, '\t') + '\n');
console.log(`${Object.keys(walls).length} walls in ${out}`);
process.exit(0);
