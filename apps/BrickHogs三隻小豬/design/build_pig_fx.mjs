// Houses going up and coming down, the wolf's wind and the paper confetti, in Brick Hogs's palette. Rendered from PixelFX (MIT), see
// CREDITS_FX.md. Writes static/assets/sprites/brickHogs/scene/fx.webp + fx.json (one atlas px per art px, frames
// trimmed, anchored on the effect's own origin) and src/game/pigFx.ts (frame counts).
//
//   node design/build_pig_fx.mjs [folder for a contact sheet]
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { createFx, createFrame, clearFrame } from '../../../library/pixelfx/src/core/fx.js';

const { PNG } = createRequire(import.meta.url)('../../../../tools/gen/node_modules/pngjs');
const pal = JSON.parse(readFileSync(new URL('palette_pigs.json', import.meta.url)));
// this game has no hard rings and no little twinkling crosses: those lines are taken out of the effects as they load
const OFF = '(() => {})(';
const WITHOUT = {
	'spawn/poof': [[/ps\.spawn\(P\.STAR, /g, OFF]],
	'impacts/heavy-landing': [['if (edge && g < 0.75) band(', 'if (false) band(']],
	'impacts/bullet-impact': [['const u = (t - 0.03) / 0.18;', 'const u = -1;']],
	'explosions/dirt-explosion': [[/\bband\(p/g, `${OFF}p`]],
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

const PAPER = C('paper0', 'paper1', 'paper2', 'white');
const EARTH = C('ink0', 'wood0', 'wood1', 'wood2', 'paper0', 'paper1', 'paper2');
const STRAW = C('wood0', 'straw0', 'straw0', 'straw1', 'straw1', 'straw2', 'paper2');
const BRICK = C('ink0', 'brick0', 'brick0', 'brick1', 'brick2', 'mortar', 'paper2');
const WIND = C('wolf1', 'wolf2', 'wolf3', 'sky2', 'paper2', 'white');
const PARTY = C('brick1', 'straw2', 'grass2', 'blue1', 'pig1', 'white');

// name, effect, what it is drawn in, [from, to] s, frames, box x0 y0 x1 y1 round the point the game places, options
// dim: glow weaker than this (0-255) is left out, dull: paint darker than this too; box is in art px from the effect's origin plus `at`
const LIST = [
	// a house springs up out of its page; paper dust
	['puff', 'spawn/poof', PAPER, [0.17, 1.15], 16, [-44, -46, 44, 10], { opts: { palette: PAPER }, dim: 150 }],
	// it stands: dust on both sides
	['thud', 'impacts/heavy-landing', EARTH, [0.01, 0.66], 14, [-66, -34, 66, 14], { opts: { palette: EARTH, stone: pal.paper0 }, dim: 140 }],
	// straw torn off, planks and bricks knocked about
	['hay', 'nature/leaf-storm', STRAW, [0, 1.2], 20, [-48, -62, 48, 10], { opts: { palette: STRAW, leaves: STRAW, wind: pal.paper2 }, dim: 130 }],
	['rubble', 'explosions/dirt-explosion', [...EARTH, ...BRICK], [0.05, 0.62], 16, [-70, -96, 70, 12], { opts: { palette: EARTH, dirt: BRICK, stone: pal.brick2 }, dim: 140 }],
	// the wolf's own weather, and the party
	['twister', 'nature/tornado', WIND, [0, 1.9], 24, [-64, -150, 64, 10], { opts: { palette: WIND, height: 130 }, dim: 130 }],
	['confetti', 'ui/confetti', PARTY, [0, 2.4], 30, [-110, -150, 110, 14], { opts: { palette: PARTY, colors: PARTY }, dim: 110 }],
	['chip', 'impacts/bullet-impact', [...STRAW, ...PAPER], [0.002, 0.34], 11, [-70, -46, 24, 26], { at: [0, -24], opts: { palette: STRAW, stone: pal.paper1, seed: 9 }, dim: 120 }],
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
		bands.push({ key: `bhFx_${name}${i}`, w: cw, h: ch, ax: (-x0 - l) / cw, ay: (-y0 - t) / ch, data });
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
const dir = new URL('../static/assets/sprites/brickHogs/scene/', import.meta.url);
const file = (u) => decodeURIComponent(u.pathname).replace(/^\/([A-Za-z]:)/, '$1');
const png = file(new URL('fx.png', dir));
writeFileSync(png, PNG.sync.write(sheet));
execFileSync('python', ['-c', 'import sys,os;from PIL import Image;p=sys.argv[1];Image.open(p).save(p[:-3]+"webp",lossless=True,exact=True,quality=100,method=4);os.remove(p)', png], { env: { ...process.env, PYTHONUTF8: '1' } });
writeFileSync(new URL('fx.json', dir), JSON.stringify({ frames, meta: { image: 'fx.webp', format: 'RGBA8888', size: { w: W, h: H }, scale: '1' } }));
writeFileSync(
	new URL('../src/game/pigFx.ts', import.meta.url),
	`/** Written by design/build_pig_fx.mjs: drawings and running time of each effect (textures bhFx_<name><n>, anchored on its point) */\nexport const PIG_FX = ${JSON.stringify(info, null, '\t').replace(/"(\w+)":/g, '$1:').replace(/\{\n\t\tframes: (\d+),\n\t\tseconds: ([\d.]+)\n\t\}/g, '{ frames: $1, seconds: $2 }')} as const;\nexport type PigFx = keyof typeof PIG_FX;\n`,
);
if (process.argv[2]) {
	// contact sheet: every effect a row on the board's green, its point marked nowhere
	const names = Object.keys(info);
	const CW = 226, CH = 190, N = 12;
	const out = new PNG({ width: CW * N, height: CH * names.length });
	for (let i = 0; i < out.data.length; i += 4) out.data.set([75, 139, 70, 255], i);
	names.forEach((name, row) => {
		for (let c = 0; c < N; c++) {
			const f = bands.find((b) => b.key === `bhFx_${name}${Math.round((c * (info[name].frames - 1)) / (N - 1))}`);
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
