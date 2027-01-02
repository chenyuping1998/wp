// The mech's steps, steam, core and blast effects, in Mecha Squad's palette. Rendered from PixelFX (MIT), see
// CREDITS_FX.md. Writes static/assets/sprites/mechaSquad/scene/fx.webp + fx.json (one atlas px per art px, frames
// trimmed, anchored on the effect's own origin) and src/game/mechFx.ts (frame counts).
//
//   node design/build_mecha_fx.mjs [folder for a contact sheet]
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { createFx, createFrame, clearFrame } from '../../../library/pixelfx/src/core/fx.js';

const { PNG } = createRequire(import.meta.url)('../../../../tools/gen/node_modules/pngjs');
const pal = JSON.parse(readFileSync(new URL('palette_mecha.json', import.meta.url)));
// this game has no hard rings and no little twinkling crosses: those lines are taken out of the effects as they load
const OFF = '(() => {})(';
const WITHOUT = {
	'lightning/charge-up': [[/ps\.spawn\(P\.SMOKE, /g, OFF], [/p\.ring\(/g, OFF], [/ps\.spawn\(P\.STAR, /g, OFF], [/\bflare\(p/g, `${OFF}p`], [/p\.mask\(/g, OFF], ['of edgeOf(A)) {', 'of []) {']],
	'lightning/thunderclap': [[/ps\.spawn\(P\.SMOKE, /g, OFF], [/p\.ring\(/g, OFF], [/\bband\(p/g, `${OFF}p`], [/\bsparkle\(p/g, `${OFF}p`], [/\bflare\(p/g, `${OFF}p`], [/p\.mask\(/g, OFF]],
	'impacts/ground-slam': [[/\bband\(p/g, `${OFF}p`]],
	'fire/flame-pillar': [[/\bband\(p/g, `${OFF}p`]],
	'spawn/poof': [[/ps\.spawn\(P\.STAR, /g, OFF]],
	'impacts/heavy-landing': [['if (edge && g < 0.75) band(', 'if (false) band(']],
	'impacts/bullet-impact': [['const u = (t - 0.03) / 0.18;', 'const u = -1;']],
	'impacts/ricochet': [['const g = (u - 0.02) / 0.2;', 'const g = -1;']],
	'explosions/small-explosion': [['for (const r of rings) {', 'for (const r of []) {'], ['F[6]], (g) => Math.sin(g) < 0);', 'F[6]], () => false);'], ['F[6]], (g) => Math.sin(g) >= 0);', 'F[6]], () => false);']],
	'explosions/big-explosion': [['for (const r of rings) {', 'for (const r of []) {'], ['if (t < 0.5) {\n        const u = t / 0.5, r = 34', 'if (false) {\n        const u = t / 0.5, r = 34']],
	'nature/quake': [],
	'explosions/cartoon-pow': [['if (ru > 0 && ru < 1) p.ring(', 'if (false) p.ring('], ['for (let i = 0; i < 14; i++) {', 'for (let i = 0; i < 0; i++) {'], ['if (t > IN && t < IN + 0.12) sparkle(', 'if (false) sparkle(']],
	'explosions/firework-burst': [
		['sparkle(p, q.x, q.y', 'if (false) sparkle(p, q.x, q.y'],
		['flareRays(p, 0, 0, L', 'if (false) flareRays(p, 0, 0, L'],
		['if (s.big && k < 0.6 && s.age > 0.06) for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]])', 'if (s.big && k < 0.6 && s.age > 0.06) for (const [dx, dy] of [[1, 0]])'],
		['R.chance(0.15) ? R.range(1, 1.6) : 0.5', '0.5'],
		['for (let i = 0; i < 7; i++) {\n          const a = R.range(0, TAU), d = R.range(0, 8);\n          ps.spawn(P.VAPOUR', 'for (let i = 0; i < 0; i++) {\n          const a = R.range(0, TAU), d = R.range(0, 8);\n          ps.spawn(P.VAPOUR'],
	],
};
const load = (id) => {
	const from = new URL(`../../../library/pixelfx/src/fx/${id}.js`, import.meta.url);
	let code = readFileSync(from, 'utf8').replace(/\r\n/g, '\n');
	for (const [a, b] of WITHOUT[id] ?? []) {
		if (a instanceof RegExp) {
			if (code.search(a) < 0) throw new Error(`${id}: ${a} not found`);
			code = code.replace(a, () => b);
			continue;
		}
		if (code.split(a).length !== 2) throw new Error(`${id}: '${a}' found ${code.split(a).length - 1} times`);
		code = code.replace(a, () => b);
	}
	code = code.replace(/from "(\.[^"]+)"/g, (_, rel) => `from "${new URL(rel, from).href}"`);
	return import(`data:text/javascript;base64,${Buffer.from(code).toString('base64')}`);
};
const C = (...names) => names.map((n) => pal[n]);

const FIRE = C('ink0', 'red0', 'red1', 'orange', 'amber1', 'amber2', 'ivory2', 'white');
const SMOKE = C('ink1', 'steel0', 'warm0', 'steel1', 'steel2', 'ivory1', 'ivory2');
const STEAM = C('steel1', 'steel2', 'ivory1', 'ivory2', 'white');
const DUST = C('ink0', 'ink1', 'tan0', 'tan1', 'ivory0', 'ivory1', 'white');
const CORE = C('ink0', 'core0', 'core0', 'core1', 'core1', 'core2', 'ivory2', 'white');

// name, effect, what it is drawn in, [from, to] s, frames, box x0 y0 x1 y1 round the point the game places, options
// dim: glow weaker than this (0-255) is left out, dull: paint darker than this too; box is in art px from the effect's origin plus `at`
const LIST = [
	// a foot, a hop, a body coming down
	['step', 'impacts/blunt-hit', DUST, [0, 0.5], 12, [-34, -34, 34, 14], { at: [0, -8], opts: { palette: DUST, warm: pal.tan1, dust: pal.ivory0, clod: pal.tan0, seed: 4 } }],
	['land', 'impacts/heavy-landing', DUST, [0.01, 0.66], 14, [-66, -34, 66, 14], { opts: { palette: DUST, stone: pal.steel1 }, dim: 140 }],
	// plates locking on, a line through a robot
	['spark', 'impacts/bullet-impact', [...FIRE, ...C('steel1', 'steel2')], [0.002, 0.34], 11, [-70, -46, 24, 26], { at: [0, -24], opts: { palette: FIRE, stone: pal.steel2, seed: 9 }, dim: 120 }],
	// a core goes in: the arc snaps into the chest from the core's side (drawn from the left)
	['zap', 'lightning/zap-hit', CORE, [0.02, 0.5], 12, [-70, -36, 40, 36], { opts: { palette: CORE }, dim: 150 }],
	// power gathers in a chest until the hit, and goes off on it
	['gather', 'lightning/charge-up', CORE, [0.25, 1.58], 18, [-52, -48, 52, 44], { at: [15, -21], opts: { palette: CORE, sparks: CORE }, dim: 150 }],
	['burst', 'lightning/charge-up', CORE, [1.61, 2.1], 12, [-74, -64, 74, 40], { at: [15, -21], opts: { palette: CORE, sparks: CORE }, dim: 170 }],
	// the merge: bolts into the floor, and the floor giving way
	['clap', 'lightning/thunderclap', [...CORE, ...DUST], [0.13, 0.7], 14, [-100, -92, 100, 8], { opts: { palette: CORE, sparks: CORE }, dim: 160 }],
	['slam', 'impacts/ground-slam', [...DUST, ...C('steel0', 'steel1', 'steel2', 'orange', 'amber2')], [0.005, 1.7], 22, [-112, -96, 112, 14], { opts: { palette: FIRE, stone: pal.steel1, reach: 96 }, dim: 170 }],
	// what each robot leaves behind it: rhino steam, tortoise sparks off its treads (falcon: its own after-images)
	['steam', 'spawn/poof', STEAM, [0.03, 1.1], 14, [-40, -42, 40, 8], { opts: { palette: STEAM }, dim: 150 }],
	['grind', 'impacts/ricochet', [...FIRE.slice(2), ...C('steel2')], [0.01, 0.42], 12, [-40, -44, 40, 14], { opts: { palette: FIRE, stone: pal.steel2 }, dim: 140 }],
	// the growth skills: the rhino's leap splits the floor, the tortoise's shells go off on it
	['quake', 'nature/quake', [...DUST, ...C('steel0', 'steel1', 'orange', 'amber2', 'red1')], [0.05, 1.5], 20, [-144, -60, 144, 10], { opts: { palette: C('ink0', 'ink1', 'bay0', 'steel0', 'steel0', 'steel1', 'tan1', 'ivory0'), glow: C('red0', 'red2', 'orange', 'amber2', 'ivory2'), reach: 130 }, dim: 170 }],
	['shell', 'explosions/small-explosion', [...FIRE, ...SMOKE.slice(0, 5)], [0.01, 1], 16, [-52, -70, 52, 8], { opts: { palette: FIRE, stone: pal.steel1 }, dim: 150 }],
	// the boots' burners while a robot is in the air
	['jet', 'scifi/jetpack', [...FIRE.slice(1), ...SMOKE.slice(1, 4)], [0, 0.45], 10, [-20, -4, 20, 62], { at: [0, 0], opts: { palette: FIRE, length: 22 }, dim: 150 }],
	// gulls over the harbour outside the hangar's door
	['gull', 'critters/bird', C('ink1', 'steel1', 'steel2', 'ivory2', 'white', 'amber1'), [0, 0.8], 12, [-24, -24, 24, 24], { opts: { palette: C('ink1', 'steel1', 'steel1', 'steel2', 'ivory2', 'white', 'white'), breast: C('steel1', 'steel2', 'ivory2', 'white') } }],
	// full screens
	['pillar', 'fire/flame-pillar', [...FIRE, ...SMOKE.slice(0, 4)], [0.54, 2.95], 30, [-36, -178, 36, 6], { opts: { palette: FIRE, stone: pal.steel1, height: 150 }, dim: 170 }],
	['flare', 'projectiles/flare', [...C('red0', 'red1', 'red2', 'amber1', 'ivory1', 'white'), ...SMOKE.slice(0, 5)], [0, 2.4], 40, [-30, -172, 30, 4], { opts: { palette: FIRE, smoke: SMOKE }, dim: 120 }],
	['rocketGold', 'explosions/firework-burst', C('amber0', 'amber1', 'amber2', 'orange', 'red1', 'white'), [0.42, 1.55], 24, [-90, -84, 90, 100], { opts: { palette: C('amber0', 'amber0', 'amber1', 'amber1', 'amber2', 'ivory2', 'white'), core: C('red0', 'red1', 'red1', 'red2', 'orange', 'amber2', 'white') }, dim: 190 }],
	['rocketTeal', 'explosions/firework-burst', C('teal0', 'teal1', 'teal2', 'ivory1', 'core1', 'white'), [0.42, 1.55], 24, [-90, -84, 90, 100], { opts: { palette: C('teal0', 'teal0', 'teal1', 'teal1', 'teal2', 'ivory2', 'white'), core: C('core0', 'core1', 'core1', 'core2', 'core2', 'ivory2', 'white'), seed: 17 }, dim: 190 }],
	['blast', 'explosions/big-explosion', [...FIRE, ...SMOKE.slice(0, 5)], [0.02, 2.2], 24, [-96, -182, 96, 8], { opts: { palette: FIRE }, dim: 130 }],
];

const rgbOf = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const bands = []; // { name, i, w, h, ax, ay, data }
const info = {};
for (const [name, id, colours, [from, to], count, [x0, y0, x1, y1], { at = [0, 0], opts = {}, dim = 105, dull = 0, angle = 0, hide } = {}] of LIST) {
	const mod = await load(id);
	const w = x1 - x0;
	const h = y1 - y0;
	const ramp = [...new Set(colours)].map(rgbOf);
	const fx = createFx(mod, { seed: 7, light: 0.6, ...opts, angle: 0 });
	// a turned effect is rendered upright on a big frame and sampled turned about its point
	const big = angle ? 2 * Math.max(-x0, x1, -y0, y1) + 8 : 0;
	const frame = angle ? createFrame(2 * big, 2 * big, at[0] - big, at[1] - big) : createFrame(w, h, at[0] + x0, at[1] + y0);
	info[name] = { frames: count, seconds: +(to - from).toFixed(2) };
	for (let i = 0; i < count; i++) {
		fx.update(Math.max(0, from + ((to - from) * i) / (count - 1) - fx.t));
		clearFrame(frame);
		fx.draw(frame);
		const px = new Uint8Array(w * h * 4);
		let l = w, r = -1, t = h, b = -1;
		for (let y = 0; y < h; y++)
			for (let x = 0; x < w; x++) {
				let j = y * w + x;
				if (angle) {
					const dx = x + x0;
					const dy = y + y0;
					const sx = Math.round(dx * Math.cos(angle) + dy * Math.sin(angle)) + big;
					const sy = Math.round(-dx * Math.sin(angle) + dy * Math.cos(angle)) + big;
					if (sx < 0 || sy < 0 || sx >= 2 * big || sy >= 2 * big) continue;
					// the effect's second cannon stands off to the right of the first
					if (hide === 'right' && sx - big > 92) continue;
					j = sy * 2 * big + sx;
				}
				const c = frame.color[j];
				const g = frame.light[j];
				if (!c && !g) continue;
				const solid = c >>> 24 >= 110;
				const rgb = [0, 8, 16].map((bit) => Math.min(255, (solid ? (c >>> bit) & 255 : 0) + ((g >>> bit) & 255)));
				if (Math.max(...rgb) < (solid ? dull : dim)) continue;
				let best = Infinity;
				let idx = 0;
				ramp.forEach((q, k) => {
					const d = (rgb[0] - q[0]) ** 2 * 0.9 + (rgb[1] - q[1]) ** 2 * 1.3 + (rgb[2] - q[2]) ** 2;
					if (d < best) [best, idx] = [d, k];
				});
				px.set([...ramp[idx], 255], (y * w + x) * 4);
				l = Math.min(l, x); r = Math.max(r, x); t = Math.min(t, y); b = Math.max(b, y);
			}
		if (r < 0) [l, r, t, b] = [0, 0, 0, 0];
		const cw = r - l + 1;
		const ch = b - t + 1;
		const data = Buffer.alloc(cw * ch * 4);
		for (let y = 0; y < ch; y++) Buffer.from(px.buffer, ((t + y) * w + l) * 4, cw * 4).copy(data, y * cw * 4);
		bands.push({ key: `msFx_${name}${i}`, w: cw, h: ch, ax: (-x0 - l) / cw, ay: (-y0 - t) / ch, data });
	}
}

// shelves, tallest first
const W = 2048;
const order = [...bands].sort((a, b) => b.h - a.h);
let x = 1;
let y = 1;
let shelf = 0;
for (const f of order) {
	if (x + f.w + 1 > W) { x = 1; y += shelf + 2; shelf = 0; }
	Object.assign(f, { x, y });
	x += f.w + 2;
	shelf = Math.max(shelf, f.h);
}
const H = Math.ceil((y + shelf + 1) / 4) * 4;
const sheet = new PNG({ width: W, height: H });
const frames = {};
for (const f of bands) {
	for (let row = 0; row < f.h; row++) f.data.copy(sheet.data, ((f.y + row) * W + f.x) * 4, row * f.w * 4, (row + 1) * f.w * 4);
	frames[f.key] = { frame: { x: f.x, y: f.y, w: f.w, h: f.h }, anchor: { x: +f.ax.toFixed(5), y: +f.ay.toFixed(5) }, rotated: false, trimmed: false, sourceSize: { w: f.w, h: f.h }, spriteSourceSize: { x: 0, y: 0, w: f.w, h: f.h } };
}
const dir = new URL('../static/assets/sprites/mechaSquad/scene/', import.meta.url);
const file = (u) => decodeURIComponent(u.pathname).replace(/^\/([A-Za-z]:)/, '$1');
const png = file(new URL('fx.png', dir));
writeFileSync(png, PNG.sync.write(sheet));
execFileSync('python', ['-c', 'import sys,os;from PIL import Image;p=sys.argv[1];Image.open(p).save(p[:-3]+"webp",lossless=True,exact=True,quality=100,method=4);os.remove(p)', png], { env: { ...process.env, PYTHONUTF8: '1' } });
writeFileSync(new URL('fx.json', dir), JSON.stringify({ frames, meta: { image: 'fx.webp', format: 'RGBA8888', size: { w: W, h: H }, scale: '1' } }));
writeFileSync(
	new URL('../src/game/mechFx.ts', import.meta.url),
	`/** Written by design/build_mecha_fx.mjs: drawings and running time of each effect (textures msFx_<name><n>, anchored on its point) */\nexport const MECH_FX = ${JSON.stringify(info, null, '\t').replace(/"(\w+)":/g, '$1:').replace(/\{\n\t\tframes: (\d+),\n\t\tseconds: ([\d.]+)\n\t\}/g, '{ frames: $1, seconds: $2 }')} as const;\nexport type MechFx = keyof typeof MECH_FX;\n`,
);
if (process.argv[2]) {
	// contact sheet: every effect a row on the board's green, its point marked nowhere
	const names = Object.keys(info);
	const CW = 226, CH = 190, N = 12;
	const out = new PNG({ width: CW * N, height: CH * names.length });
	for (let i = 0; i < out.data.length; i += 4) out.data.set([31, 44, 48, 255], i);
	names.forEach((name, row) => {
		for (let c = 0; c < N; c++) {
			const f = bands.find((b) => b.key === `msFx_${name}${Math.round((c * (info[name].frames - 1)) / (N - 1))}`);
			const x0 = Math.round(c * CW + CW / 2 - f.ax * f.w);
			const y0 = Math.round(row * CH + CH * 0.8 - f.ay * f.h);
			for (let y = 0; y < f.h; y++) for (let x = 0; x < f.w; x++) {
				const a = (y * f.w + x) * 4;
				const X = x0 + x, Y = y0 + y;
				if (f.data[a + 3] && X >= 0 && Y >= 0 && X < out.width && Y < out.height) f.data.copy(out.data, (Y * out.width + X) * 4, a, a + 4);
			}
		}
	});
	writeFileSync(`${process.argv[2]}/fx_sheet.png`, PNG.sync.write(out));
}
console.log(`${bands.length} drawings, ${W}x${H} (${((W * H * 4) / 1e6).toFixed(1)} MB decoded)`);
