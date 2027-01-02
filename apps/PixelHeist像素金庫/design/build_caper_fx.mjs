// The crew's hits and what the loot lets off, in the heist palette. Rendered from PixelFX (MIT), see CREDITS_SKILLS.md.
// Writes static/assets/sprites/pixelHeist/scene/caper.webp + caper.json (one atlas px per art px, trimmed, anchored on the
// effect's own point) and src/game/caperFx.ts (drawings and running times).
//
//   node design/build_caper_fx.mjs [contact sheet.png]
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { createFx, createFrame, clearFrame } from '../../../library/pixelfx/src/core/fx.js';

const { PNG } = createRequire(import.meta.url)('../../../../tools/gen/node_modules/pngjs');
const pal = JSON.parse(readFileSync(new URL('palette_heist.json', import.meta.url)));
// no hard rings, no little twinkling crosses in this game: those calls are taken out as the effects load
const MUTE = /(?<!function )(?<![\w.])((?:p\.ring|p\.glowRing|ps\.spawn\(P\.STAR|sparkle|flare|band|tilted|brokenRing|star)(?:\(|(?<=STAR)))/g;
const load = (id) => {
	const from = new URL(`../../../library/pixelfx/src/fx/${id}.js`, import.meta.url);
	const code = readFileSync(from, 'utf8')
		.replace(MUTE, 'void 0 && $1')
		.replace(/from "(\.[^"]+)"/g, (_, rel) => `from "${new URL(rel, from).href}"`);
	return import(`data:text/javascript;base64,${Buffer.from(code).toString('base64')}`);
};
const C = (...names) => names.map((n) => pal[n]);
const FIRE = C('ink0', 'red0', 'red1', 'orange1', 'orange2', 'gold0', 'gold1', 'cream', 'white');
const SMOKE = C('ink1', 'cloth0', 'cloth1', 'steel0', 'steel1', 'steel2');
const VOLT = C('night1', 'purple0', 'purple1', 'purple2', 'blue', 'cyan2', 'white');
const GOLD = C('red0', 'orange0', 'gold0', 'gold1', 'cream', 'white');

// name, effect, colours, [from, to] s, drawings (`play`: shown in this many s instead), box x0 y0 x1 y1 round the point the game places, options (at: that point)
const LIST = [
	['hack', 'explosions/plasma-explosion', VOLT, [0.02, 0.35], 11, [-52, -52, 52, 52], { opts: { palette: C('night1', 'purple1', 'blue', 'cyan2', 'cyan2', 'white', 'white'), accent: C('purple0', 'purple1', 'purple1', 'purple2', 'purple2') }, dim: 150 }],
	['clash', 'impacts/parry', GOLD, [0.06, 0.66], 14, [-64, -46, 64, 34], { at: [0, -26], opts: { palette: C('red0', 'orange0', 'orange2', 'gold0', 'gold1', 'cream', 'white'), height: 26 }, dim: 120 }],
	['boom', 'explosions/barrel-explosion', [...FIRE, ...SMOKE], [0.81, 2.05], 26, [-78, -112, 78, 15], { at: [0, -16], opts: { palette: C('red0', 'red1', 'orange1', 'orange2', 'gold0', 'gold1', 'cream', 'white'), barrel: C('ink0', 'red0', 'red1', 'red2', 'orange2', 'cream') }, dim: 130, play: 0.9 }],
	['bang', 'explosions/grenade', [...FIRE, ...SMOKE], [1.63, 2.45], 18, [-50, -62, 50, 9], { at: [45, -10], opts: { palette: C('red0', 'red1', 'orange1', 'orange2', 'gold0', 'gold1', 'cream', 'white') }, dim: 130, play: 0.58 }],
	['coins', 'spawn/coin-drop', [...GOLD, ...C('orange1', 'steel1', 'steel2', 'steel3')], [0.05, 0.78], 18, [-46, -50, 46, 21], { at: [0, -20], opts: { palette: C('red0', 'orange0', 'orange1', 'gold0', 'gold0', 'gold1', 'cream', 'white'), smoke: C('steel0', 'steel1', 'steel2', 'steel3'), coins: 9 }, dim: 170 }],
	['shards', 'ice/ice-shatter', C('blue', 'cyan1', 'cyan2', 'marble1', 'white'), [0.69, 1.25], 14, [-44, -44, 62, 17], { at: [2, -18], opts: {}, dim: 170 }],
	['puff', 'spawn/poof', C('cloth1', 'steel0', 'steel1', 'steel2', 'steel3', 'white'), [0.2, 1.1], 16, [-36, -40, 36, 28], { at: [0, -12], opts: {}, dim: 200, play: 0.55 }],
];
const rgbOf = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const cels = [];
const info = {};
for (const [name, id, colours, [from, to], count, [x0, y0, x1, y1], { at = [0, 0], opts = {}, dim = 105, light = 0.5, play = to - from } = {}] of LIST) {
	const fx = createFx(await load(id), { seed: 7, light, ...opts });
	const w = x1 - x0;
	const h = y1 - y0;
	const ramp = [...new Set(colours)].map(rgbOf);
	const frame = createFrame(w, h, at[0] + x0, at[1] + y0);
	info[name] = { frames: count, seconds: +play.toFixed(2) };
	for (let i = 0; i < count; i++) {
		fx.update(Math.max(0, from + ((to - from) * i) / (count - 1) - fx.t));
		clearFrame(frame);
		fx.draw(frame);
		const px = new Uint8Array(w * h * 4);
		let l = w, r = -1, t = h, b = -1;
		for (let y = 0; y < h; y++)
			for (let x = 0; x < w; x++) {
				const j = y * w + x;
				const c = frame.color[j];
				const g = frame.light[j];
				const solid = c >>> 24 >= 110;
				if (!solid && !g) continue;
				const rgb = [0, 8, 16].map((bit) => Math.min(255, (solid ? (c >>> bit) & 255 : 0) + ((g >>> bit) & 255)));
				if (!solid && Math.max(...rgb) < dim) continue;
				// the far edge of the box is thinned out, so nothing is ever cut in a straight line
				const edge = Math.min(x, y, w - 1 - x, h - 1 - y);
				if (edge < 4 && (x + y) % 2 && (x * 3 + y) % 4 >= edge) continue;
				let best = Infinity;
				let idx = 0;
				ramp.forEach((q, k) => {
					const d = (rgb[0] - q[0]) ** 2 * 0.9 + (rgb[1] - q[1]) ** 2 * 1.3 + (rgb[2] - q[2]) ** 2;
					if (d < best) [best, idx] = [d, k];
				});
				px.set([...ramp[idx], 255], j * 4);
				l = Math.min(l, x); r = Math.max(r, x); t = Math.min(t, y); b = Math.max(b, y);
			}
		if (r < 0) [l, r, t, b] = [0, 0, 0, 0];
		const cw = r - l + 1;
		const ch = b - t + 1;
		const data = Buffer.alloc(cw * ch * 4);
		for (let y = 0; y < ch; y++) Buffer.from(px.buffer, ((t + y) * w + l) * 4, cw * 4).copy(data, y * cw * 4);
		cels.push({ key: `phCf_${name}${i}`, w: cw, h: ch, ax: (-x0 - l) / cw, ay: (-y0 - t) / ch, data });
	}
}
const W = 1400;
let x = 0, y = 0, shelf = 0;
for (const f of [...cels].sort((a, b) => b.h - a.h)) {
	if (x + f.w > W) { x = 0; y += shelf + 2; shelf = 0; }
	Object.assign(f, { x, y });
	x += f.w + 2;
	shelf = Math.max(shelf, f.h);
}
const H = Math.ceil((y + shelf) / 4) * 4;
const sheet = new PNG({ width: W, height: H });
const frames = {};
for (const f of cels) {
	for (let row = 0; row < f.h; row++) f.data.copy(sheet.data, ((f.y + row) * W + f.x) * 4, row * f.w * 4, (row + 1) * f.w * 4);
	frames[f.key] = { frame: { x: f.x, y: f.y, w: f.w, h: f.h }, anchor: { x: +f.ax.toFixed(5), y: +f.ay.toFixed(5) }, rotated: false, trimmed: false, sourceSize: { w: f.w, h: f.h }, spriteSourceSize: { x: 0, y: 0, w: f.w, h: f.h } };
}
const dir = new URL('../static/assets/sprites/pixelHeist/scene/', import.meta.url);
const png = decodeURIComponent(new URL('caper.png', dir).pathname).replace(/^\/([A-Za-z]:)/, '$1');
writeFileSync(png, PNG.sync.write(sheet));
execFileSync('python', ['-c', 'import sys,os;from PIL import Image;p=sys.argv[1];Image.open(p).save(p[:-3]+"webp",lossless=True,exact=True,quality=100,method=4);os.remove(p)', png], { env: { ...process.env, PYTHONUTF8: '1' } });
writeFileSync(new URL('caper.json', dir), JSON.stringify({ frames, meta: { image: 'caper.webp', format: 'RGBA8888', size: { w: W, h: H }, scale: '1' } }));
writeFileSync(
	new URL('../src/game/caperFx.ts', import.meta.url),
	`/** Written by design/build_caper_fx.mjs: drawings and running time of each effect (textures phCf_<name><n>, anchored on its point) */\nexport const CAPER_FX = {\n${Object.entries(info).map(([k, v]) => `\t${k}: { frames: ${v.frames}, seconds: ${v.seconds} },\n`).join('')}} as const;\nexport type CaperFx = keyof typeof CAPER_FX;\n`,
);
console.log(`${cels.length} drawings, ${W}x${H} (${((W * H * 4) / 1e6).toFixed(1)} MB decoded)`);
if (process.argv[2]) {
	const cw = 110, ch = 100, cols = 13;
	const names = Object.keys(info);
	const out = new PNG({ width: cw * cols, height: ch * names.length });
	for (let i = 0; i < out.data.length; i += 4) out.data.set([58, 42, 70, 255], i);
	names.forEach((n, r) => {
		const list = cels.filter((f) => f.key.replace(/\d+$/, '') === `phCf_${n}`);
		for (let i = 0; i < cols; i++) {
			const f = list[Math.round((i * (list.length - 1)) / (cols - 1))];
			const x0 = Math.round(i * cw + 55 - f.ax * f.w), y0 = Math.round(r * ch + 64 - f.ay * f.h);
			for (let y = 0; y < f.h; y++) for (let x = 0; x < f.w; x++) { const X = x0 + x, Y = y0 + y; if (X >= i * cw && X < i * cw + cw && Y >= 0 && Y < out.height && f.data[(y * f.w + x) * 4 + 3]) f.data.copy(out.data, (Y * out.width + X) * 4, (y * f.w + x) * 4, (y * f.w + x) * 4 + 4); }
		}
	});
	writeFileSync(process.argv[2], PNG.sync.write(out));
}
