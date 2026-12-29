// 1126J: the MG <-> FG transition (src/game/transitionFlag.ts, drawn by TransitionAnimation.svelte).
// Runs the very geometry the game draws and fails when:
//  1. the timing is not the placeholder's (in 400 / hold 400 / out 400 ms) or TransitionAnimation.svelte
//     does not fire onblack at IN, onclear at IN + HOLD and oncomplete at TOTAL from TRANSITION_MS;
//  2. at any sampled moment from IN (the scene swap) to IN + HOLD (the cover lifts), at normal and turbo
//     speed, on any of the screen sizes below, a screen sample point lies outside the cloth (the
//     fluttering edges and the lean included), or the wash is not opaque;
//  3. the cloth folds over itself (a triangle flips), anywhere in the sweep;
//  4. at mount (elapsed 0) or unmount (TOTAL) any part of the cloth or a visible smoke puff is on screen,
//     or a puff is still on screen in the last sampled frame of the sweep in (they vanish at IN).
// node design/check_transition_cover.mjs [--report]
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
	CLOTH_GRID,
	SMOKE_BASE_HEIGHT,
	TRANSITION_MS,
	clothGrid,
	clothPoint,
	clothPositions,
	flagFrame,
	puffs,
} from '../src/game/transitionFlag.ts';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const report = process.argv.includes('--report');
const bad = [];

// 1. timing
if (TRANSITION_MS.in !== 400 || TRANSITION_MS.hold !== 400 || TRANSITION_MS.out !== 400)
	bad.push(`TRANSITION_MS ${JSON.stringify(TRANSITION_MS)} is not the placeholder's 400 / 400 / 400`);
const svelte = readFileSync(path.join(app, 'src/components/TransitionAnimation.svelte'), 'utf8');
const wants = [
	[/const IN_MS = featureScaled\(TRANSITION_MS\.in\)/, 'IN_MS = featureScaled(TRANSITION_MS.in)'],
	[/const HOLD_MS = featureScaled\(TRANSITION_MS\.hold\)/, 'HOLD_MS = featureScaled(TRANSITION_MS.hold)'],
	[/const OUT_MS = featureScaled\(TRANSITION_MS\.out\)/, 'OUT_MS = featureScaled(TRANSITION_MS.out)'],
	[/elapsed >= IN_MS\)\s*\{\s*blackFired = true;\s*props\.onblack\?\.\(\)/, 'onblack at IN_MS'],
	[/elapsed >= IN_MS \+ HOLD_MS\)\s*\{\s*clearFired = true;\s*props\.onclear\?\.\(\)/, 'onclear at IN_MS + HOLD_MS'],
	[/elapsed >= TOTAL_MS\)\s*\{\s*if \(!completed\)\s*\{\s*completed = true;\s*props\.oncomplete\(\)/, 'oncomplete at TOTAL_MS'],
];
for (const [re, what] of wants) if (!re.test(svelte)) bad.push(`TransitionAnimation.svelte: ${what} not found`);

// smoke frame sizes (PNG IHDR), for the puffs' on-screen boxes
const smoke = Array.from({ length: 12 }, (_, i) => {
	const png = readFileSync(path.join(app, `design/_png_sources/assets/sprites/hairpinHeat/fx/smoke_${String(i).padStart(2, '0')}.png`));
	return { w: png.readUInt32BE(16), h: png.readUInt32BE(20) };
});
if (smoke[0].h !== SMOKE_BASE_HEIGHT) bad.push(`smoke_00 is ${smoke[0].h} px tall, transitionFlag.ts SMOKE_BASE_HEIGHT says ${SMOKE_BASE_HEIGHT}`);

const SIZES = [
	[1920, 1080], [1440, 900], [1280, 960], [1366, 768], [1024, 576], [800, 450], [400, 225],
	[2560, 1080], [390, 844], [320, 568], [844, 390],
];
const SPEEDS = [['normal', 1], ['turbo', 2]];
const { cols, rows } = CLOTH_GRID;
const grid = clothGrid(cols, rows);
const pos = new Float32Array(grid.vx * grid.vy * 2);

// the cloth's outline, in order: top (v 0, u 0->1), trailing edge, bottom (u 1->0), leading edge (v 1->0)
const outline = (frame) => {
	const pts = [];
	for (let c = 0; c <= cols; c++) pts.push(clothPoint(frame, c / cols, 0));
	for (let r = 1; r <= rows; r++) pts.push(clothPoint(frame, 1, r / rows));
	for (let c = cols - 1; c >= 0; c--) pts.push(clothPoint(frame, c / cols, 1));
	for (let r = rows - 1; r >= 1; r--) pts.push(clothPoint(frame, 0, r / rows));
	return pts;
};
const inside = (poly, x, y) => {
	let hit = false;
	for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
		const [xi, yi] = poly[i];
		const [xj, yj] = poly[j];
		if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) hit = !hit;
	}
	return hit;
};
const samples = (W, H) => {
	const out = [];
	for (let i = 0; i <= 32; i++) for (let j = 0; j <= 20; j++) out.push([(W * i) / 32, (H * j) / 20]);
	return out;
};
const folds = (frame) => {
	clothPositions(frame, pos, cols, rows);
	let sign = 0;
	let flipped = 0;
	for (let n = 0; n < grid.indices.length; n += 3) {
		const [a, b, c] = [grid.indices[n] * 2, grid.indices[n + 1] * 2, grid.indices[n + 2] * 2];
		const area = (pos[b] - pos[a]) * (pos[c + 1] - pos[a + 1]) - (pos[c] - pos[a]) * (pos[b + 1] - pos[a + 1]);
		const s = Math.sign(area);
		if (s === 0) flipped++;
		else if (sign === 0) sign = s;
		else if (s !== sign) flipped++;
	}
	return flipped;
};
const puffOnScreen = (frame, W, H) =>
	puffs(frame).some((p) => {
		if (p.alpha <= 0.001) return false;
		const { w, h } = smoke[p.frame];
		const r = (Math.hypot(w, h) / 2) * p.scale; // rotation-safe box
		return p.x + r > 0 && p.x - r < W && p.y + r > 0 && p.y - r < H;
	});

let frames = 0;
let worstMargin = Infinity;
const lines = [];
for (const [W, H] of SIZES) {
	for (const [speed, scale] of SPEEDS) {
		const timing = { inMs: TRANSITION_MS.in / scale, holdMs: TRANSITION_MS.hold / scale, outMs: TRANSITION_MS.out / scale };
		const total = timing.inMs + timing.holdMs + timing.outMs;
		const tag = `${W}x${H} ${speed}`;
		const pts = samples(W, H);
		// 2. full cover from the swap to the lift, every 1 ms
		let uncovered = 0;
		let minMargin = Infinity;
		for (let e = timing.inMs; e <= timing.inMs + timing.holdMs + 1e-9; e += 1) {
			const frame = flagFrame(e, W, H, timing);
			frames++;
			if (frame.wash < 1) bad.push(`${tag} t=${e}ms: the wash is ${frame.wash.toFixed(3)}, not opaque`);
			const poly = outline(frame);
			for (const [x, y] of pts) if (!inside(poly, x, y)) uncovered++;
			// how far the leading / trailing edges and the top / bottom stay outside the screen
			const lead = Math.max(...Array.from({ length: rows + 1 }, (_, r) => clothPoint(frame, 0, r / rows)[0]));
			const trail = Math.min(...Array.from({ length: rows + 1 }, (_, r) => clothPoint(frame, 1, r / rows)[0]));
			const top = Math.max(...Array.from({ length: cols + 1 }, (_, c) => clothPoint(frame, c / cols, 0)[1]));
			const bottom = Math.min(...Array.from({ length: cols + 1 }, (_, c) => clothPoint(frame, c / cols, 1)[1]));
			minMargin = Math.min(minMargin, -lead, trail - W, -top, bottom - H);
		}
		if (uncovered) bad.push(`${tag}: ${uncovered} screen sample(s) outside the cloth during the hold`);
		worstMargin = Math.min(worstMargin, minMargin / Math.min(W, H));
		// 3. no fold, over the whole sweep (every 5 ms)
		let flips = 0;
		for (let e = 0; e <= total; e += 5) flips += folds(flagFrame(e, W, H, timing));
		if (flips) bad.push(`${tag}: ${flips} flipped triangle(s) during the sweep`);
		// 4. nothing on screen at mount / unmount; puffs gone before they vanish at IN
		for (const [e, when] of [[0, 'mount'], [total, 'unmount']]) {
			const frame = flagFrame(e, W, H, timing);
			const poly = outline(frame);
			const on = pts.filter(([x, y]) => inside(poly, x, y)).length;
			if (on) bad.push(`${tag} ${when}: the cloth covers ${on} screen sample(s)`);
			if (puffOnScreen(frame, W, H)) bad.push(`${tag} ${when}: a smoke puff is on screen`);
		}
		// the last frame a 60 fps screen can show before the swap (puffs vanish at IN: none may be left)
		const lastIn = flagFrame(timing.inMs - 1000 / 60, W, H, timing);
		if (puffOnScreen(lastIn, W, H)) bad.push(`${tag}: a smoke puff is still on screen 1/60 s before the swap (they vanish at IN)`);
		lines.push(`${tag.padEnd(16)} hold covered, edges off screen by >= ${Math.round(minMargin)} px, folds ${flips}`);
	}
}

if (report) for (const line of lines) console.log(line);
if (bad.length) {
	console.error(`check_transition_cover FAIL (${bad.length})\n  ${bad.slice(0, 40).join('\n  ')}`);
	process.exit(1);
}
console.log(
	`check_transition_cover OK — ${SIZES.length} sizes x normal/turbo, ${frames} hold frames fully covered (cloth edges >= ${(worstMargin * 100).toFixed(1)} % of the short side off screen), no folds, nothing on screen at mount / unmount`,
);
