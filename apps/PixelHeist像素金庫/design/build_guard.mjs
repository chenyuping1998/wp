// Original low-resolution cels for the lobby guard. Run with node design/build_guard.mjs.
// Pose coordinates are relative to the stone threshold. Build each silhouette on the
// final pixel grid, including the dropped torch and the cap's independent arc.
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
const dir = fileURLToPath(new URL('../static/assets/sprites/pixelHeist/scene/', import.meta.url));
const { PNG } = createRequire(import.meta.url)('../../../../tools/gen/node_modules/pngjs');
const palette = JSON.parse(readFileSync(new URL('palette_heist.json', import.meta.url)));
const colors = Object.fromEntries(
	Object.entries(palette).map(([key, hex]) => [key, Buffer.from(hex.slice(1) + 'ff', 'hex')]),
);
const ink = 'ink0',
	dark = 'ink1',
	navy = 'steel0',
	denim = 'steel1',
	rim = 'steel2',
	light = 'steel3';
const gold = 'gold0',
	yellow = 'gold1',
	skin = 'skin1',
	shade = 'skin0',
	tea = 'orange0';
const w = 92,
	h = 92,
	cols = 10;
const frames = {};
// hip x/y, spine tilt, head lag, near knee/ankle, lamp hand, far hand, cap lift.
const poses = [
	[0, -24, 0, 0, 8, -14, 11, -4, -12, -33, -12, -20, 0],
	[0, -24, 0, 0, 8, -14, 11, -4, -12, -33, -12, -20, 0], // blink
	[0, -24, -1, 0, 8, -14, 11, -4, -13, -34, -12, -20, 0],
	[0, -24, -2, -2, 8, -14, 11, -4, -14, -36, -12, -21, 0],
	[0, -24, -3, -3, 8, -14, 11, -4, -15, -38, -12, -21, 0],
	[0, -25, -2, -3, 8, -14, 11, -4, -14, -37, -13, -22, 1], // startle
	[0, -27, 1, 4, 7, -15, 10, -4, -13, -39, -17, -27, 4],
	[0, -28, 6, 7, 7, -15, 10, -4, -9, -43, -19, -32, 8],
	[0, -27, 9, 8, 7, -15, 10, -4, -6, -45, -18, -34, 10],
	[-1, -24, 7, 5, 4, -14, 10, -4, -4, -43, -18, -33, 8],
	[-2, -21, 2, -3, 0, -13, 10, -4, -7, -39, -19, -32, 5],
	[-4, -18, -5, -7, -4, -12, 9, -4, -10, -35, -21, -30, 2],
	[-6, -14, 0, -8, -8, -12, 6, -4, -8, -30, -21, -28, 0],
	[-9, -10, 14, -8, -13, -13, 0, -4, -5, -23, -23, -24, 1],
	[-12, -9, 29, -5, -18, -13, -8, -4, 1, -18, -23, -20, 3],
	[-15, -9, 50, 1, -23, -13, -15, -4, 5, -12, -20, -17, 4],
	[-16, -10, 67, 3, -24, -12, -22, -4, 7, -7, -18, -12, 3],
	[-17, -13, 78, 0, -26, -10, -28, -4, 6, -4, -14, -7, 0],
	[-17, -14, 72, 0, -26, -11, -27, -4, 5, -5, -14, -8, 0],
	[-17, -13, 77, 0, -26, -10, -28, -4, 6, -4, -14, -7, 0],
];
// Lean forward, narrow eyes, recoil and return. Keep feet planted throughout.
const reactions = [
 [0,-24,-1,0,-12,-34],[-1,-24,-2,0,-13,-35],[-1,-23,-4,-2,-14,-36],[-2,-23,-6,-2,-15,-37],
 [-2,-22,-8,-3,-16,-39],[-3,-22,-9,-3,-17,-40],[-3,-22,-10,-3,-18,-41],[-3,-22,-11,-3,-18,-42],
 [-3,-22,-10,-2,-18,-41],[-3,-21,-11,-1,-18,-40],[-2,-21,-10,1,-17,-39],[-1,-22,-7,3,-16,-38],
 [0,-24,-3,2,-14,-36],[1,-26,0,1,-13,-35],[2,-27,3,0,-12,-34],[2,-26,5,-2,-11,-33],
 [1,-25,3,-2,-12,-34],[0,-23,1,-3,-12,-33],[-1,-22,-1,-6,-13,-31],[0,-23,0,-3,-12,-32]
];
for(const [x,y,a,n,u,v] of reactions) poses.push([x,y,a,n,8,-14,10,-4,u,v,-14+x,-32,0]);
// ── expressions (2027-01-02) ─────────────────────────────────────────────
// One cel: where he moves from rest (x y hips, a spine, n head, hx hy lamp hand, fx fy other hand, front: that hand passes in
// front of his face, lift: cap off the brow) and his face (eyes [kind, dx, dy] front/back, brows [outer, inner] heights
// front/back, mouth, tash: ends up, red: how angry, and what comes off him).
const O = (dx = 0, dy = 0) => [['open', dx, dy], ['open', dx, dy]];
const E = (kind, dx = 0, dy = 0) => [[kind, dx, dy], [kind, dx, dy]];
const UP = [[3, 3], [3, 3]], FLAT = [[1, 1], [1, 1]], ANGRY = [[2, -1], [2, -1]], SAD = [[0, 3], [0, 3]];
const ACTS = {
	// nobody about: a yawn that takes his whole head along
	yawn: [
		[2, { e: E('half'), b: FLAT, m: 'flat' }],
		[2, { n: 3, lift: 1, e: E('half'), b: UP, m: 'o' }],
		[2, { n: 7, a: 2, lift: 2, hy: 1, e: E('shut'), b: UP, m: 'yawn', k: 1 }],
		[3, { n: 11, a: 4, lift: 3, hy: 2, e: E('tight'), b: UP, m: 'yawn', k: 3 }],
		[6, { n: 13, a: 5, lift: 3, hy: 2, e: E('tight'), b: UP, m: 'yawn', k: 4, tear: 1 }],
		[3, { n: 9, a: 3, lift: 2, hy: 1, e: E('tight'), b: UP, m: 'yawn', k: 2, tear: 2 }],
		[2, { n: 3, lift: 1, e: E('shut'), b: FLAT, m: 'o', tear: 3 }],
		[2, { n: -3, e: E('half'), b: FLAT, m: 'flat', tash: 1 }],
		[2, { n: -1, e: E('half'), b: FLAT, m: 'wavy' }],
		[2, { n: -3, e: E('half'), b: FLAT, m: 'flat', tash: 1 }],
		[3, { e: O(), b: FLAT, m: 'smile' }],
	],
	// the lids come down, a bubble at his nose; it pops and he looks round to see who saw
	doze: [
		[3, { e: E('half'), b: FLAT, m: 'flat' }],
		[2, { n: -4, e: E('half'), b: FLAT, m: 'flat', hy: 2 }],
		[2, { n: -9, a: -2, e: E('shut'), b: FLAT, m: 'flat', hy: 4 }],
		[3, { n: -5, a: -1, e: E('shut'), b: FLAT, m: 'flat', hy: 4, bubble: 2 }],
		[3, { n: -10, a: -3, y: 1, e: E('shut'), b: FLAT, m: 'o', hy: 6, bubble: 3, z: 1 }],
		[3, { n: -13, a: -4, y: 1, e: E('shut'), b: FLAT, m: 'flat', hy: 7, bubble: 5, z: 2 }],
		[3, { n: -11, a: -3, y: 1, e: E('shut'), b: FLAT, m: 'o', hy: 6, bubble: 4, z: 3 }],
		[3, { n: -15, a: -5, y: 2, e: E('shut'), b: FLAT, m: 'flat', hy: 8, bubble: 6, z: 4 }],
		[2, { n: 4, a: 3, y: -2, lift: 6, e: E('wide'), b: UP, m: 'o', hy: -4, pop: 1 }],
		[2, { n: 6, a: 4, y: -2, lift: 5, e: E('wide', -1), b: UP, m: 'grit', hy: -4, pop: 2 }],
		[3, { n: 2, lift: 2, e: E('wide', 1), b: UP, m: 'grit', sweat: 1 }],
		[3, { n: -1, lift: 1, e: O(2), b: FLAT, m: 'smile', sweat: 2 }],
		[3, { e: O(-1), b: FLAT, m: 'smile' }],
	],
	// something does not add up: one brow goes up, the other eye narrows, the moustache twitches
	suspect: [
		[2, { e: O(-1), b: FLAT, m: 'flat' }],
		[2, { x: -1, a: -3, n: -2, lift: 1, e: [['open', -1, 0], ['half', -1, 0]], b: [[2, 3], [0, 0]], m: 'flat' }],
		[4, { x: -2, a: -6, n: -4, lift: 3, hy: -2, e: [['wide', -1, 0], ['half', -1, 0]], b: [[4, 5], [0, -1]], m: 'flat', tash: 1 }],
		[2, { x: -2, a: -6, n: -3, lift: 3, hy: -2, e: [['wide', 0, 0], ['half', 0, 0]], b: [[4, 5], [0, -1]], m: 'flat' }],
		[4, { x: -2, a: -6, n: -2, lift: 3, hy: -2, e: [['wide', 1, 0], ['half', 2, 0]], b: [[4, 5], [0, -1]], m: 'flat', tash: 1 }],
		[2, { x: -2, a: -6, n: -4, lift: 2, hy: -3, e: [['half', 1, 0], ['open', 1, 0]], b: [[0, -1], [3, 3]], m: 'flat' }],
		[4, { x: -2, a: -7, n: -5, lift: 3, hy: -3, e: [['half', -1, 0], ['wide', -1, 0]], b: [[0, -1], [5, 4]], m: 'wavy', tash: 1 }],
		[2, { x: -1, a: -3, n: -2, lift: 1, e: E('half', -1), b: FLAT, m: 'flat' }],
		[2, { e: O(), b: FLAT, m: 'flat' }],
	],
	// a tune to pass the time, looking anywhere but at the vault
	whistle: [
		[2, { lift: 1, e: O(1, -1), b: UP, m: 'flat' }],
		[3, { a: 2, n: 3, lift: 2, e: O(2, -1), b: UP, m: 'pucker', note: 1 }],
		[3, { a: 3, n: 5, y: 1, lift: 2, e: O(2, -1), b: UP, m: 'pucker', tash: 1, note: 2 }],
		[3, { a: 1, n: 2, lift: 2, e: O(1, -1), b: UP, m: 'o', note: 3 }],
		[3, { a: -2, n: -3, y: 1, lift: 2, e: O(0, -1), b: UP, m: 'pucker', tash: 1, note: 4 }],
		[3, { a: -3, n: -5, lift: 2, e: O(-1, -1), b: UP, m: 'pucker', note: 5 }],
		[3, { a: -1, n: -2, y: 1, lift: 2, e: E('happy'), b: UP, m: 'o', tash: 1, note: 6 }],
		[3, { a: 1, n: 2, lift: 1, e: E('happy'), b: UP, m: 'smile', note: 7 }],
		[2, { e: O(), b: FLAT, m: 'smile' }],
	],
	// very pleased with the moustache
	proud: [
		[2, { e: O(-1), b: FLAT, m: 'smile', fx: -17, fy: -40 }],
		[2, { a: 2, n: 2, lift: 1, e: O(-1, 1), b: UP, m: 'smile', fx: -18, fy: -49, front: 1 }],
		[3, { a: 4, n: 3, lift: 2, e: E('half'), b: UP, m: 'grin', fx: -18, fy: -54, front: 1, tash: 1 }],
		[3, { a: 4, n: 5, lift: 2, e: E('happy'), b: UP, m: 'grin', fx: -20, fy: -56, front: 1, tash: 2 }],
		[3, { a: 4, n: 3, lift: 2, e: E('half'), b: [[4, 4], [1, 1]], m: 'grin', fx: -18, fy: -54, front: 1, tash: 1 }],
		[3, { a: 4, n: 5, lift: 2, e: E('happy'), b: [[1, 1], [4, 4]], m: 'grin', fx: -20, fy: -57, front: 1, tash: 2 }],
		[3, { a: 5, n: 6, lift: 2, e: E('happy'), b: UP, m: 'grin', fx: -18, fy: -44, tash: 2 }],
		[2, { a: 2, n: 2, lift: 1, e: O(-1), b: UP, m: 'smile', fx: -14, fy: -32, tash: 1 }],
	],
	// the board has paid: he goes red, steams and shakes his fist
	angry: [
		[2, { a: -2, n: -3, e: E('glare'), b: ANGRY, m: 'flat', red: 1, fx: -17, fy: -36 }],
		[2, { y: 1, a: -4, n: -6, e: E('glare'), b: ANGRY, m: 'grit', red: 2, fx: -19, fy: -44 }],
		[2, { y: -1, a: -7, n: -3, lift: 3, e: E('glare'), b: ANGRY, m: 'shout', red: 3, fx: -25, fy: -57, steam: 1, tash: 2 }],
		[2, { a: -8, n: -5, lift: 1, e: E('glare'), b: ANGRY, m: 'grit', red: 3, fx: -28, fy: -49, steam: 2 }],
		[2, { y: -1, a: -7, n: -2, lift: 3, e: E('glare'), b: ANGRY, m: 'shout', red: 3, fx: -25, fy: -58, steam: 3, tash: 2 }],
		[2, { a: -8, n: -5, lift: 1, e: E('glare'), b: ANGRY, m: 'grit', red: 3, fx: -28, fy: -49, steam: 4 }],
		[2, { y: -1, a: -6, n: -2, lift: 2, e: E('glare'), b: ANGRY, m: 'shout', red: 2, fx: -24, fy: -56, steam: 5, tash: 1 }],
		[3, { a: -4, n: -4, e: E('glare', -1), b: ANGRY, m: 'grit', red: 2, fx: -20, fy: -42, steam: 6 }],
		[3, { a: -2, n: -2, e: E('half', -1), b: ANGRY, m: 'wavy', red: 1, fx: -16, fy: -34 }],
		[2, { e: E('half'), b: FLAT, m: 'flat' }],
	],
	// the vaults are open: hands to his face, the cap leaves his head
	panic: [
		[2, { y: 1, a: 2, n: 3, lift: 1, e: E('wide'), b: UP, m: 'o', sweat: 1 }],
		[2, { y: -2, a: 4, n: 6, lift: 8, e: E('wide', -1), b: SAD, m: 'yawn', k: 2, fx: -18, fy: -46, sweat: 2 }],
		[2, { y: -2, a: 5, n: 8, lift: 12, e: E('wide'), b: SAD, m: 'yawn', k: 4, fx: -16, fy: -52, front: 1, sweat: 3 }],
		[2, { y: -1, a: 3, n: 4, lift: 10, e: E('wide', 1), b: SAD, m: 'yawn', k: 3, fx: -17, fy: -51, front: 1, sweat: 4 }],
		[2, { y: -1, a: 5, n: 8, lift: 7, e: E('wide', -1), b: SAD, m: 'yawn', k: 4, fx: -16, fy: -52, front: 1, sweat: 5 }],
		[2, { a: 3, n: 4, lift: 5, e: E('wide', 1), b: SAD, m: 'yawn', k: 3, fx: -17, fy: -51, front: 1, sweat: 1 }],
		[2, { a: 5, n: 8, lift: 4, e: E('wide', -1), b: SAD, m: 'yawn', k: 4, fx: -16, fy: -52, front: 1, sweat: 2 }],
		[2, { a: 3, n: 4, lift: 3, e: E('wide', 1), b: SAD, m: 'yawn', k: 3, fx: -17, fy: -51, front: 1, sweat: 3 }],
		[3, { a: 1, n: 0, lift: 2, e: E('wide'), b: SAD, m: 'grit', fx: -16, fy: -42, sweat: 4 }],
		[3, { n: -2, lift: 1, e: O(), b: SAD, m: 'wavy', sweat: 5 }],
	],
	// that was close: he mops his brow and breathes out
	relief: [
		[2, { lift: 2, e: E('wide'), b: SAD, m: 'wavy', sweat: 1, fx: -15, fy: -38 }],
		[2, { a: 2, n: 3, lift: 4, e: O(0, -1), b: SAD, m: 'wavy', sweat: 2, fx: -17, fy: -54, front: 1 }],
		[2, { a: 3, n: 5, lift: 5, e: E('shut'), b: SAD, m: 'o', fx: -14, fy: -63, front: 1 }],
		[2, { a: 3, n: 4, lift: 5, e: E('shut'), b: SAD, m: 'o', fx: -8, fy: -64, front: 1 }],
		[2, { a: 3, n: 3, lift: 4, e: E('shut'), b: SAD, m: 'o', fx: -15, fy: -62, front: 1 }],
		[2, { a: -1, n: -3, y: 1, lift: 2, e: E('shut'), b: SAD, m: 'pucker', puff: 1, fx: -18, fy: -44 }],
		[3, { a: -3, n: -6, y: 2, lift: 1, e: E('shut'), b: SAD, m: 'pucker', puff: 2, fx: -15, fy: -34 }],
		[3, { a: -3, n: -5, y: 2, lift: 1, e: E('shut'), b: FLAT, m: 'pucker', puff: 3 }],
		[3, { a: -1, n: -1, y: 1, e: E('happy'), b: UP, lift: 1, m: 'smile', puff: 4 }],
		[3, { e: E('happy'), b: FLAT, m: 'smile', tash: 1 }],
	],
};
const FIRST = poses.length;
const looks = [];
const table = {};
for (const [name, cels] of Object.entries(ACTS)) {
	table[name] = { first: poses.length, holds: cels.map(([hold]) => hold) };
	for (const [, c] of cels) {
		const { x = 0, y = 0, a = 0, n = 0, hy = 0, lift = 0 } = c;
		looks.push(c);
		poses.push([x, -24 + y, a, n, 8, -14, 10, -4, -12 + x + Math.round(a / 3), -33 + y + hy, c.fx ?? -12 + x, c.fy ?? -20 + y, lift]);
	}
}
const sheet = new PNG({ width: cols * (w + 2), height: Math.ceil(poses.length / cols) * (h + 2) });
for (const [index, pose] of poses.entries()) {
	const look = looks[index - FIRST];
	// a red face is a red face: the same planes, hotter
	const [skin, shade, tea] = [['skin1', 'skin0', 'orange0'], ['orange2', 'skin0', 'orange0'], ['orange2', 'orange1', 'red1'], ['orange1', 'red2', 'red1']][look?.red ?? 0];
	const i=index<20?index:0;
	const [hipX, hipY, angle, nod, kx, ky, ax, ay, hx, hy, fx, fy, lift] = pose;
	const ox = (index % cols) * (w + 2),
		oy = Math.floor(index / cols) * (h + 2);
	const pixel = (x, y, c) => {
		x += 46;
		y += 89;
		if (x < 0 || x >= w || y < 0 || y >= h) throw Error([i, x, y]);
		colors[c].copy(sheet.data, 4 * ((oy + y) * sheet.width + ox + x));
	};
	const part = (cx, cy, degrees = 0) => {
		const a = (degrees * Math.PI) / 180,
			cos = Math.cos(a),
			sin = Math.sin(a);
		const pos = (x, y) => [Math.round(cx + x * cos - y * sin), Math.round(cy + x * sin + y * cos)];
		// Inverse sample rectangles to keep one-pixel piping solid at every angle.
		const box = (x, y, bw, bh, c) => {
			const corners = [pos(x, y), pos(x + bw, y), pos(x, y + bh), pos(x + bw, y + bh)];
			const xs = corners.map((p) => p[0]),
				ys = corners.map((p) => p[1]);
			const right = Math.max(...xs) + 1,
				bottom = Math.max(...ys) + 1;
			for (let py = Math.min(...ys) - 1; py <= bottom; py++)
				for (let px = Math.min(...xs) - 1; px <= right; px++) {
					const u = Math.round((px - cx) * cos + (py - cy) * sin) - x,
						v = Math.round((py - cy) * cos - (px - cx) * sin) - y;
					if (u >= 0 && v >= 0 && u < bw && v < bh) pixel(px, py, c);
				}
		};
		const cut = (x, y, bw, bh, n, c) => {
			box(x + n, y, bw - 2 * n, bh, c);
			box(x, y + n, bw, bh - 2 * n, c);
			for (let j = 1; j < n; j++) box(x + n - j, y + j, bw - 2 * n + 2 * j, bh - 2 * j, c);
		};
		return { pos, box, cut };
	};
	const limb = (a, b, r, base, hi) => {
		const dx = b[0] - a[0],
			dy = b[1] - a[1],
			n = Math.max(Math.abs(dx), Math.abs(dy), 1);
		for (const [rad, c] of [
			[r, ink],
			[r - 1, base],
			[r - 3, hi],
		])
			for (let j = 0; j <= n; j++) {
				const x = Math.round(a[0] + (dx * j) / n),
					y = Math.round(a[1] + (dy * j) / n);
				part(x, y).cut(-rad, -rad, 2 * rad + 1, 2 * rad + 1, Math.min(rad, 2), c);
			}
	};
	const body = part(hipX, hipY, angle);
	const leg = (x, y, footX, footY, near) => {
		const start = body.pos(near ? 5 : -5, 0);
		limb(start, [x, y], 6, dark, near ? navy : 'cloth0');
		limb([x, y], [footX, footY - 2], 5, dark, near ? navy : 'cloth0');
		const boot = part(footX, footY);
		boot.cut(-8, -3, 14, 8, 2, ink);
		boot.box(-9, 1, 14, 3, ink);
		boot.box(-6, 0, 9, 2, dark);
		boot.box(-6, 0, 4, 1, rim);
		boot.box(-3, -4, 7, 2, denim);
		boot.box(-8, 3, 12, 1, 'cloth1');
	};
	leg(-9 - Math.max(i - 10, 0) * 3, -14 + Math.max(0, i - 9), -10 - Math.max(0, i - 10) * 3, -4, false);
	leg(kx, ky, ax, ay, true);
	const farArm = (lit) => {
		const from = body.pos(-8, -17);
		// bent at the elbow when the hand is up by the face
		const bend = look && fy < -38 ? [Math.round((from[0] + fx) / 2) - 7, Math.round((from[1] + fy) / 2) + 7] : null;
		if (bend) limb(from, bend, 5, navy, denim);
		limb(bend ?? from, [fx, fy], 5, navy, denim);
		part(fx, fy).cut(-4, -4, 9, 9, 2, ink);
		part(fx, fy).cut(-3, -3, 7, lit ? 7 : 6, 2, shade);
		if (lit) part(fx, fy).cut(-3, -3, 6, 5, 1, skin);
	};
	if (!look?.front) farArm(look && fy < -38);
	const { box: b, cut: c } = body;
	// Padded uniform, epaulets, collar, tie, shield, belt and radio.
	c(-11, -23, 23, 27, 5, ink);
	c(-10, -22, 21, 23, 4, navy);
	c(-10, -21, 18, 19, 3, denim);
	b(-9, -17, 4, 12, rim);
	b(-10, -18, 1, 10, light);
	b(-10, -21, 5, 2, gold);
	b(-6, -20, 10, 3, light);
	b(-4, -18, 4, 3, dark);
	b(-3, -16, 2, 9, ink);
	b(-4, -11, 4, 5, dark);
	b(1, -15, 5, 4, gold);
	b(2, -11, 3, 1, gold);
	b(2, -15, 3, 3, yellow);
	b(2, -15, 2, 1, 'white');
	b(-10, -4, 21, 5, ink);
	b(-10, -4, 20, 1, 'cloth1');
	b(-5, -4, 6, 5, gold);
	b(-4, -3, 4, 3, dark);
	b(-4, -3, 3, 1, yellow);
	c(6, -5, 7, 8, 1, ink);
	b(7, -4, 5, 3, navy);
	b(9, -3, 1, 1, light);
	const head = part(...body.pos(0, -32), angle + nod);
	const { box: f, cut: q } = head;
	// Sideburns, broad jaw, angry brows, cheek and handlebar moustache.
	q(-12, -12, 25, 25, 6, ink);
	q(-11, -11, 22, 23, 5, tea);
	q(-11, -7, 19, 18, 4, shade);
	q(-11, -6, 17, 15, 3, skin);
	f(-11, 5, 3, 2, shade);
	f(-6, 9, 8, 1, skin);
	f(6, -8, 5, 11, dark);
	f(9, -6, 2, 5, 'cloth1');
	q(6, -1, 6, 7, 2, ink);
	q(6, 0, 5, 5, 1, skin);
	f(8, 2, 2, 2, tea);
	if (!look) for (const x of [-10, -2]) {
		if(index>=20 && index<=27) {
			const dir = Math.floor((index-20)/3);
			f(x,-3,6,5,'white');f(x+dir,-3,3,5,ink);f(x+dir,-3,1,1,'white');
			f(x,-5,5,1,ink);
		} else if(index>=28 && index<=31){
			f(x,-1,6,3,'white');f(x+1,-1,2,3,ink);
			f(x,-4,6,2,ink);f(x+(x===-10?3:0),-3,3,2,ink);
		} else if(index>=32 && index<=36){
			q(x-1,-4,8,8,2,ink);q(x,-4,6,7,1,'white');
			f(x+1,-2,2,3,ink);f(x,-6,5,1,ink);
			f(6,-3,2,5,'cyan2');f(6,-2,1,2,'white');
		} else if (i === 1 || i >= 11 || index>=37) {
			f(x, -1, 5, 1, ink);
			f(x + 1, 0, 3, 1, tea);
		} else if (i >= 5) {
			f(x, -3, 5, 5, 'white');
			f(x + 1, -2, 2, 3, ink);
			f(x, -6, 5, 1, ink);
		} else {
			f(x, -2, 5, 4, 'white');
			f(x, -2, 2, 4, ink);
			f(x, -4, 5, 2, ink);
			f(x + (x < -5 ? 3 : 0), -3, 2, 2, ink);
		}
	}
	if (look) {
		look.e.forEach(([kind, dx, dy], side) => {
			const x = side ? -2 : -10;
			if (kind === 'open') f(x, -4, 6, 6, 'white'), f(x + 1 + dx, -3 + dy, 3, 4, ink), f(x + 1 + dx, -3 + dy, 1, 1, 'white');
			else if (kind === 'wide') q(x - 1, -6, 8, 10, 2, ink), q(x, -5, 6, 8, 1, 'white'), f(x + 2 + dx, -2 + dy, 2, 3, ink);
			else if (kind === 'half') f(x, -3, 6, 2, shade), f(x, 0, 6, 2, 'white'), f(x + 1 + dx, 0, 3, 2, ink), f(x, -1, 6, 1, ink);
			else if (kind === 'glare') f(x, -2, 6, 4, 'white'), f(x + 1 + dx, -1, 2, 3, 'red1'), f(x + 1 + dx, 0, 2, 1, ink);
			else if (kind === 'shut') f(x, 0, 6, 1, ink), f(x + 1, 1, 4, 1, shade);
			else if (kind === 'happy') f(x, 0, 1, 2, ink), f(x + 1, -1, 4, 1, ink), f(x + 5, 0, 1, 2, ink);
			else if (kind === 'tight') for (const [row, far] of [[-3, 0], [-2, 2], [-1, 4], [0, 2], [1, 0]]) f(side ? x + 4 - far : x + far, row, 2, 1, ink);
		});
		const { m, k = 0, tash = 0 } = look;
		if (m === 'yawn') {
			// the jaw goes down with it
			q(-10, 6, 16, 6 + 2 * k, 3, ink), q(-9, 5, 14, 6 + 2 * k, 3, skin);
			q(-9, 5, 11, 4 + 2 * k, 2, ink), q(-8, 6, 9, 2 + 2 * k, 2, 'red0');
			f(-6, 5 + 2 * k, 5, 2, 'red2');
			if (k > 2) f(-6, 7, 5, 1, 'white');
		} else if (m === 'shout') q(-11, 4, 14, 9, 2, ink), q(-10, 5, 12, 7, 1, 'red0'), f(-9, 7, 10, 2, 'white'), f(-7, 10, 6, 1, 'red2');
		else if (m === 'grit') {
			q(-11, 5, 14, 7, 2, ink), f(-9, 7, 10, 3, 'white');
			for (const x of [-7, -4, -1]) f(x, 7, 1, 3, rim);
			f(-9, 8, 10, 1, light);
		} else if (m === 'grin') q(-11, 4, 15, 7, 2, ink), f(-9, 7, 11, 2, 'white');
		else if (m === 'o') q(-7, 5, 7, 7, 2, ink), f(-5, 8, 3, 2, 'red0');
		else if (m === 'pucker') q(-9, 6, 6, 5, 2, ink), q(-8, 7, 4, 3, 1, 'red2'), f(-8, 8, 1, 1, ink);
		else if (m === 'smile') f(-7, 9, 7, 1, ink), f(-8, 8, 1, 1, ink), f(0, 7, 1, 2, ink);
		else if (m === 'wavy') for (const j of [0, 1, 2, 3]) f(-8 + 2 * j, 8 + (j % 2), 2, 1, ink);
		else f(-6, 8, 6, 1, ink);
		q(-13, 3, 16, 4, 1, ink);
		for (let j = 0; j <= tash; j++) f(-14 - j, 5 - 2 * j, 4 - (j > 0), 2, ink), f(1 + j + (j > 0), 5 - 2 * j, 4 - (j > 0), 2, ink);
		f(-4, 3, 5, 1, 'cloth0');
	} else {
		q(-9, 5, 10, 5, 2, ink);
		f(-7, 7, 6, 2, i >= 5 ? 'red1' : 'white');
		q(-13, 3, 16, 4, 1, ink);
		f(-14, 5, 4, 2, ink);
		f(1, 5, 4, 2, ink);
		f(-4, 3, 5, 1, 'cloth0');
	}
	q(-10, 1, 6, 4, 1, tea);
	f(-10, 1, 5, 2, skin);
	f(-10, 1, 2, 1, 'cream');
	if(index>=32 && index<=36){
		q(-8,6,8,6,2,ink);f(-6,9,4,2,'red2');
	} else if(index>=37) {
		f(-8,7,9,3,skin);f(-7,7,7,1,ink);
	}
	const cap = part(...head.pos(0, -9 - lift), angle + nod - lift * 1.4);
	cap.cut(-15, -9, 30, 12, 4, ink);
	cap.cut(-14, -8, 28, 10, 3, navy);
	cap.cut(-13, -8, 23, 7, 3, denim);
	cap.box(-10, -8, 14, 1, light);
	cap.box(-12, -7, 7, 1, rim);
	cap.box(11, -5, 2, 4, 'purple1');
	cap.box(-13, -2, 25, 6, ink);
	cap.box(-13, -1, 22, 2, gold);
	cap.box(-13, -1, 12, 1, yellow);
	cap.cut(-18, 2, 23, 4, 1, ink);
	cap.box(-16, 2, 16, 1, 'cloth1');
	cap.cut(-9, -7, 9, 9, 2, ink);
	cap.cut(-8, -6, 7, 7, 2, gold);
	cap.box(-7, -5, 5, 3, yellow);
	cap.box(-6, -5, 2, 2, 'white');
	cap.box(-6, -2, 3, 2, tea);
	if (look) {
		// brows over the cap's edge, each end at its own height
		look.b.forEach(([outer, inner], side) => {
			for (let j = 0; j < 7; j++) {
				const u = (side ? 6 - j : j) / 6;
				f((side ? -3 : -11) + j, -5 - Math.round(outer + (inner - outer) * u), 1, 2, ink);
			}
		});
		const [X, Y] = head.pos(0, 0);
		const r = (x, y, bw, bh, c) => part(X + x, Y + y).box(0, 0, bw, bh, c);
		const ball = (x, y, n, edge, fill, hi) => {
			if (n < 2) return n > 0 && r(x, y, 2, 2, fill);
			part(X + x, Y + y).cut(-n, -n, 2 * n + 1, 2 * n + 1, Math.ceil(n / 2), edge);
			part(X + x, Y + y).cut(1 - n, 1 - n, 2 * n - 1, 2 * n - 1, Math.max(1, Math.ceil(n / 2) - 1), fill);
			if (n > 2) r(x - n + 2, y - n + 2, 2, 2, hi);
		};
		const drop = (x, y) => (r(x, y, 2, 1, 'white'), r(x - 1, y + 1, 3, 3, 'cyan2'), r(x, y + 4, 2, 1, 'blue'));
		const { tear, bubble, z, pop, sweat, note, steam, puff } = look;
		if (tear) drop(6, [0, 1, 4, 8][tear]);
		if (bubble) ball(-13 - bubble, 2, bubble, 'cyan1', 'cyan2', 'white');
		if (pop) for (const [x, y] of [[-16, -4], [-22, 1], [-17, 8], [-24, -6]]) r(x - 2 * pop, y + pop, 3 - pop, 1, 'cyan2');
		if (z) for (let j = 0; j < Math.min(z, 3); j++) {
			const n = 4 + j, x = 12 + 5 * j + (z % 2), y = -22 - 6 * j + ((z + j) % 2);
			r(x - 1, y - 1, n + 2, n + 2, ink), r(x, y, n, 1, 'white'), r(x, y + n - 1, n, 1, 'white');
			for (let d = 1; d < n - 1; d++) r(x + n - 1 - d, y + d, 1, 1, 'white');
		}
		if (sweat) drop(15 + sweat, -8 + sweat * 2), drop(-17 - ((sweat * 2) % 5), -12 + ((sweat * 3) % 7)), sweat > 2 && drop(20 - sweat, -15 + sweat);
		if (note) {
			const at = (age) => {
				if (age < 0 || age > 4) return;
				const x = -19 - 2 * age + (age % 2) * 3, y = -2 - 5 * age;
				r(x, y, 5, 4, ink), r(x + 3, y - 7, 3, 8, ink), r(x + 5, y - 7, 3, 4, ink);
				r(x + 1, y + 1, 3, 2, gold), r(x + 4, y - 6, 1, 8, yellow), r(x + 5, y - 6, 2, 2, yellow);
			};
			at(note - 1), at(note - 4);
		}
		if (steam) for (const side of [-1, 1]) for (let j = 0; j < 3; j++) {
			const age = steam - j * 2;
			if (age > 0 && age < 5) ball(side < 0 ? -15 - 3 * age : 14 + 3 * age, -7 - 2 * age - j, Math.min(4, 1 + age), rim, light, 'white');
		}
		if (puff) ball(-16 - 4 * puff, 8 + (puff >> 1), [0, 2, 4, 4, 2][puff], rim, light, 'white'), puff > 1 && ball(-10 - 4 * puff, 10, 2, rim, light, 'white');
		if (look.front) farArm(true);
	}
	// Near sleeve crosses in front of the belly. The torch slips loose on the way down.
	const elbow = body.pos(10, -7);
	limb(body.pos(9, -17), elbow, 5, navy, denim);
	body.box(8, -20, 6, 2, rim);
	body.box(9, -17, 4, 3, gold);
	body.box(10, -16, 2, 1, yellow);
	limb(elbow, [hx + 2, hy + 1], 4, denim, rim);
	const lightX = i < 12 ? hx : [-13, -17, -20, -24, -27, -29, -30, -31][i - 12];
	const lightY = i < 12 ? hy : [-32, -29, -24, -17, -9, -4, -6, -4][i - 12];
	const torch = part(lightX, lightY, i < 12 ? 0 : [18, 38, 82, 130, 164, 181, 174, 180][i - 12]);
	torch.cut(-10, -4, 17, 8, 2, ink);
	torch.box(-5, -2, 11, 4, navy);
	torch.box(-4, -2, 9, 1, light);
	torch.cut(-11, -5, 8, 10, 2, ink);
	torch.box(-9, -4, 4, 8, denim);
	torch.box(-10, -3, 3, 6, i < 12 ? 'cream' : rim);
	torch.box(-10, -2, 2, 4, i < 12 ? 'white' : light);
	const hand = part(hx, hy + 2);
	hand.cut(-4, -4, 9, 9, 2, ink);
	hand.cut(-3, -3, 7, 7, 2, tea);
	hand.cut(-3, -3, 6, 5, 1, skin);
	hand.box(-3, 0, 4, 1, shade);
	const id = 'guard_' + String(index).padStart(2, '0');
	frames[id] = {
		frame: { x: ox, y: oy, w, h },
		rotated: false,
		trimmed: false,
		spriteSourceSize: { x: 0, y: 0, w, h },
		sourceSize: { w, h },
		anchor: { x: 46 / w, y: 89 / h },
	};
}
writeFileSync(dir + 'guard.png', PNG.sync.write(sheet));
writeFileSync(
	dir + 'guard.json',
	JSON.stringify({
		frames,
		meta: { image: 'guard.png', size: { w: sheet.width, h: sheet.height }, scale: '1' },
		animations: { guard: Object.keys(frames) },
	}),
);
// where his lamp is in each of the expression cels, and how long each is held (in 50 ms steps)
const beam = poses.slice(FIRST).map(([, , , , , , , , hx, hy]) => [10 - hx, -hy]);
writeFileSync(
	new URL('../src/game/guardCels.ts', import.meta.url),
	`/** Written by design/build_guard.mjs: the guard's expression acts (first drawing, holds in 50 ms steps) and his lamp in them */
export const GUARD_FIRST = ${FIRST};
export const GUARD_COUNT = ${poses.length};
export const GUARD_ACTS = ${JSON.stringify(table).replace(/"(\w+)":/g, '$1: ')} as const;
export const GUARD_BEAM: readonly (readonly [number, number])[] = ${JSON.stringify(beam)};
`,
);
