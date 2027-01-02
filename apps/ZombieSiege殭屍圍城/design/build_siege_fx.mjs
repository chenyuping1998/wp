// The siege's hit, muzzle, landing and sky effects, in Zombie Siege's palette. Rendered from PixelFX (MIT), see
// CREDITS_FX.md. Writes static/assets/sprites/zombieSiege/scene/fx.webp + fx.json (one atlas px per art px, frames
// trimmed, anchored on the effect's own origin) and src/game/siegeFx.ts (frame counts).
//
//   node design/build_siege_fx.mjs [folder for a contact sheet]
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { createFx, createFrame, clearFrame } from '../../../library/pixelfx/src/core/fx.js';

const { PNG } = createRequire(import.meta.url)('../../../../tools/gen/node_modules/pngjs');
const pal = JSON.parse(readFileSync(new URL('palette_zombie.json', import.meta.url)));
// this game has no hard rings and no little twinkling crosses: those lines are taken out of the effects as they load
const WITHOUT = {
	'impacts/heavy-landing': [['if (edge && g < 0.75) band(', 'if (false) band(']],
	'impacts/bullet-impact': [['const u = (t - 0.03) / 0.18;', 'const u = -1;']],
	'impacts/ricochet': [['const g = (u - 0.02) / 0.2;', 'const g = -1;']],
	'explosions/small-explosion': [['if (k < 1) band(', 'if (false) band(', true], ['for (const r of rings) {', 'for (const r of []) {'], ['F[6]], (g) => Math.sin(g) < 0);', 'F[6]], () => false);'], ['F[6]], (g) => Math.sin(g) >= 0);', 'F[6]], () => false);']],
	'explosions/big-explosion': [['if (k < 1) band(', 'if (false) band(', true], ['for (const r of rings) {', 'for (const r of []) {'], ['if (t < 0.5) {\n        const u = t / 0.5, r = 34', 'if (false) {\n        const u = t / 0.5, r = 34']],
	'explosions/cartoon-pow': [['if (ru > 0 && ru < 1) p.ring(', 'if (false) p.ring('], ['for (let i = 0; i < 14; i++) {', 'for (let i = 0; i < 0; i++) {'], ['if (t > IN && t < IN + 0.12) sparkle(', 'if (false) sparkle(']],
	'explosions/firework-burst': [
		['sparkle(p, q.x, q.y', 'if (false) sparkle(p, q.x, q.y'],
		['flareRays(p, 0, 0, L', 'if (false) flareRays(p, 0, 0, L'],
		['if (s.big && k < 0.6 && s.age > 0.06) for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]])', 'if (s.big && k < 0.6 && s.age > 0.06) for (const [dx, dy] of [[1, 0]])'],
		['R.chance(0.15) ? R.range(1, 1.6) : 0.5', '0.5'],
		['for (let i = 0; i < 7; i++) {\n          const a = R.range(0, TAU), d = R.range(0, 8);\n          ps.spawn(P.VAPOUR', 'for (let i = 0; i < 0; i++) {\n          const a = R.range(0, TAU), d = R.range(0, 8);\n          ps.spawn(P.VAPOUR'],
	],
	'fire/flame-pillar': [['(t - ERUPT) / 0.45', '-1', true]],
	'impacts/crit-hit': [['if (t >= 0.03 && u < 1) {', 'if (false) {'], ['ps.spawn(P.STAR', 'if (false) ps.spawn(P.STAR'], ['if (f > 0 && f < 1) {', 'if (false) {']],
	'water/geyser': [['(t - ERUPT) / 0.4', '-1', true], ['rings.draw(p, C, -1);', ''], ['rings.draw(p, C, 1);', ''], ['ps.spawn(P.STAR', 'if (false) ps.spawn(P.STAR', true], ['if (pk > 0)\n        p.each(', 'if (false)\n        p.each(']],
	'status/charmed': [['for (const e of eyes(a)) {', 'for (const e of []) {'], ['(ph - t0) / 0.5', '-1'], ['\n      sparkle(p, x, y', '\n      if (false) sparkle(p, x, y'], ['if (th > 0.5) sparkle(', 'if (false) sparkle('], ['\n    sparkle(p, hx', '\n    if (false) sparkle(p, hx']],
};
const load = (id) => {
	const from = new URL(`../../../library/pixelfx/src/fx/${id}.js`, import.meta.url);
	let code = readFileSync(from, 'utf8').replace(/\r\n/g, '\n');
	for (const [a, b, every] of WITHOUT[id] ?? []) {
		if (every) {
			if (!code.includes(a)) throw new Error(`${id}: '${a}' not found`);
			code = code.replaceAll(a, () => b);
			continue;
		}
		if (code.split(a).length !== 2) throw new Error(`${id}: '${a}' found ${code.split(a).length - 1} times`);
		code = code.replace(a, () => b);
	}
	code = code.replace(/from "(\.[^"]+)"/g, (_, rel) => `from "${new URL(rel, from).href}"`);
	return import(`data:text/javascript;base64,${Buffer.from(code).toString('base64')}`);
};
const C = (...names) => names.map((n) => pal[n]);

const FIRE = C('ink0', 'red0', 'red1', 'rust', 'dusk2', 'gold1', 'yellow', 'white');
const SMOKE = C('ink1', 'steel0', 'stone0', 'steel1', 'stone1', 'steel2', 'cream1');
const GOO = C('ink0', 'green0', 'green1', 'leaf', 'lime', 'green2', 'yellow', 'white');
const PARTY = C('pink1', 'dusk2', 'yellow', 'lime', 'teal1', 'night2', 'white');
const DUST = C('ink0', 'ink1', 'stone0', 'skin0', 'cream0', 'cream1', 'white');

// name, effect, what it is drawn in, [from, to] s, frames, box x0 y0 x1 y1 round the point the game places, options
// skip: see below, light: how much glow is added
// dim: glow weaker than this (0-255) is left out, dull: paint darker than this too; box is in art px from the effect's origin plus `at`
const LIST = [
	// out of the survivor's hands
	['mzSheriff', 'projectiles/muzzle-pistol', [...FIRE, ...SMOKE], [0, 0.72], 16, [-14, -46, 50, 26], { at: [0, -26], opts: { palette: FIRE, smoke: SMOKE, brass: C('wood0', 'gold0', 'gold1', 'yellow') } }],
	['mzShotgun', 'projectiles/muzzle-shotgun', [...FIRE, ...SMOKE], [0, 0.62], 16, [-14, -46, 74, 26], { at: [0, -26], opts: { palette: FIRE, smoke: SMOKE, shell: C('red0', 'red1', 'pink1', 'gold0', 'gold1') } }],
	['mzCheer', 'ui/confetti', [...PARTY, '#fde5b9'], [0.1, 0.8], 17, [3, -56, 84, 44], { at: [-67, -10], opts: { palette: PARTY, seed: 4 }, angle: Math.PI / 2 - 0.62, hide: 'right', dull: 118 }],
	['mzCourier', 'impacts/blunt-hit', DUST, [0, 0.5], 12, [-30, -28, 34, 24], { at: [0, -22], opts: { palette: DUST, warm: pal.dusk2, dust: pal.cream0, clod: pal.wood1 } }],
	// on the zombie
	['hitSheriff', 'impacts/bullet-impact', [...FIRE, ...C('stone0', 'stone1')], [0.002, 0.34], 11, [-70, -46, 24, 26], { at: [0, -24], opts: { palette: C('ink0', 'red0', 'rust', 'dusk2', 'gold1', 'yellow', 'white'), stone: pal.stone1, seed: 9 }, dim: 120 }],
	['hitCheer', 'explosions/firework-burst', [...C('pink0', 'pink1', 'dusk0', 'cream1', 'gold1', 'yellow', 'teal1', 'white')], [0.44, 0.95], 15, [-52, -46, 52, 52], { opts: { palette: C('pink0', 'pink0', 'pink1', 'pink1', 'dusk0', 'cream1', 'white'), core: C('gold0', 'gold0', 'gold1', 'gold1', 'yellow', 'cream1', 'white') }, dim: 190 }],
	['hitCourier', 'impacts/blunt-hit', DUST, [0, 0.62], 14, [-52, -34, 52, 30], { at: [0, -22], opts: { palette: DUST, warm: pal.gold1, dust: pal.cream0, clod: pal.rust, seed: 4 } }],
	['goo', 'nature/acid-splash', GOO, [0.3, 0.78], 13, [-44, -48, 44, 14], { opts: { palette: GOO }, dim: 110 }],
	['lift', 'impacts/ricochet', FIRE, [0.03, 0.42], 11, [-40, -40, 62, 20], { opts: { palette: C('ink0', 'red1', 'rust', 'dusk2', 'gold1', 'yellow', 'white') } }],
	// the comic balloon when one round goes through a whole row
	...[['pow', 'POW!'], ['wham', 'WHAM!'], ['kaboom', 'KABOOM!']].map(([n, text], i) => [n, 'explosions/cartoon-pow', C('ink0', 'red0', 'red1', 'dusk2', 'gold1', 'yellow', 'white'), [0.02, 0.79], 20, [-78, -60, 78, 60], { opts: { text, seed: 5 + i, palette: C('ink0', 'red0', 'red1', 'dusk2', 'gold1', 'yellow', 'white') }, dim: 300 }]),
	// what the helicopter and the tank leave
	['land', 'impacts/heavy-landing', DUST, [0.01, 0.66], 14, [-66, -34, 66, 14], { opts: { palette: C('ink0', 'ink1', 'stone0', 'skin0', 'cream0', 'cream1', 'white'), stone: pal.stone0 }, dim: 140 }],
	['shell', 'explosions/small-explosion', [...FIRE, ...SMOKE.slice(0, 5)], [0.02, 1.1], 20, [-70, -96, 70, 16], { opts: { palette: FIRE, stone: pal.stone0, size: 0.72 }, dim: 130 }],
	// the sky
	['flare', 'projectiles/flare', [...C('red0', 'red1', 'pink1', 'dusk0', 'cream1', 'white'), ...SMOKE.slice(0, 5)], [0, 2.4], 40, [-30, -172, 30, 4], { opts: { palette: C('ink0', 'red0', 'red0', 'red1', 'red1', 'dusk0', 'cream1', 'white'), smoke: SMOKE }, dim: 120 }],
	['rocketGold', 'explosions/firework-burst', C('wood1', 'gold0', 'gold1', 'yellow', 'dusk2', 'red1', 'white'), [0.42, 1.55], 24, [-90, -84, 90, 100], { opts: { palette: C('wood0', 'gold0', 'gold0', 'gold1', 'gold1', 'yellow', 'white'), core: C('red0', 'red0', 'red1', 'dusk2', 'yellow', 'yellow', 'white') }, dim: 190 }],
	['rocketPink', 'explosions/firework-burst', C('pink0', 'pink1', 'dusk0', 'teal1', 'lime', 'cream1', 'white'), [0.42, 1.55], 24, [-90, -84, 90, 100], { opts: { palette: C('pink0', 'pink0', 'pink1', 'pink1', 'dusk0', 'cream1', 'white'), core: C('teal', 'teal', 'teal1', 'teal1', 'lime', 'cream1', 'white'), seed: 17 }, dim: 190 }],
	['blast', 'explosions/big-explosion', [...FIRE, ...SMOKE.slice(0, 5)], [0.02, 2.2], 24, [-96, -182, 96, 8], { opts: { palette: FIRE }, dim: 130 }],
	// what a paying symbol lets off (SymbolBlast): hearts out of the kit, soup, the radio's call, foam, cereal, a short circuit
	['hearts', 'status/charmed', C('ink0', 'red0', 'red1', 'pink1', 'dusk0', 'cream1', 'white'), [0.02, 1.12], 20, [-30, -78, 30, -18], { opts: { palette: C('ink0', 'red0', 'red0', 'red1', 'pink1', 'cream1', 'white'), seed: 3 }, dim: 190 }],
	['soup', 'nature/acid-splash', C('ink0', 'wood0', 'rust', 'dusk2', 'skin1', 'gold1', 'yellow', 'white'), [0.3, 0.86], 14, [-44, -48, 44, 14], { opts: { palette: C('ink0', 'wood0', 'rust', 'dusk2', 'dusk2', 'gold1', 'yellow', 'white'), seed: 11 }, dim: 120 }],
	['call', 'ui/exclamation', C('ink0', 'red0', 'red1', 'dusk2', 'gold1', 'yellow', 'white'), [0.03, 1.2], 22, [-24, -84, 24, -32], { opts: { palette: C('ink0', 'red0', 'red0', 'dusk2', 'gold1', 'yellow', 'yellow', 'white') }, dim: 190 }],
	['fizz', 'water/geyser', C('denim0', 'denim', 'denim1', 'steel2', 'cream1', 'white'), [1.14, 3.5], 22, [-46, -84, 46, 10], { light: 0.12, skip: [1.55, 2.6], opts: { palette: C('denim0', 'denim0', 'denim', 'denim1', 'cream1', 'cream1', 'white', 'white'), height: 52 }, dim: 170 }],
	['cereal', 'ui/confetti', C('wood1', 'wood2', 'skin1', 'cream0', 'cream1', 'gold1'), [0.1, 0.95], 18, [-50, -84, 50, 2], { at: [-67, -10], opts: { palette: C('wood2', 'skin1', 'cream0', 'cream1', 'gold1', 'skin1', 'cream1'), seed: 9 }, angle: -0.62, hide: 'right', dull: 118 }],
	['zap', 'lightning/zap-hit', C('ink0', 'blue0', 'teal1', 'denim1', 'yellow', 'white'), [0.02, 0.72], 18, [-68, -44, 46, 44], { opts: { palette: C('ink0', 'blue0', 'blue0', 'teal1', 'teal1', 'yellow', 'white', 'white') }, dim: 130 }],
	// the money home in the bar, and a stop of the count
	['ching', 'impacts/crit-hit', C('wood1', 'gold0', 'dusk2', 'gold1', 'yellow', 'white'), [0.0, 0.6], 15, [-60, -58, 76, 40], { at: [0, -26], opts: { palette: C('wood0', 'wood1', 'gold0', 'dusk2', 'gold1', 'gold1', 'yellow', 'white'), aim: -Math.PI / 2, height: 26 }, dim: 130 }],
	// the stage's own fire, for MEGA and MAX
	['pillar', 'fire/flame-pillar', [...FIRE, ...SMOKE.slice(0, 5)], [0.5, 2.62], 24, [-44, -176, 44, 8], { skip: [1.15, 1.8], opts: { palette: C('ink0', 'red0', 'red0', 'red1', 'rust', 'dusk2', 'gold1', 'yellow', 'white'), stone: pal.stone0, height: 120 }, dim: 140 }],
];

const rgbOf = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const bands = []; // { name, i, w, h, ax, ay, data }
const info = {};
for (const [name, id, colours, [from, to], count, [x0, y0, x1, y1], { at = [0, 0], opts = {}, dim = 105, dull = 0, angle = 0, hide, light = 0.6, skip } = {}] of LIST) {
	const mod = await load(id);
	const w = x1 - x0;
	const h = y1 - y0;
	const ramp = [...new Set(colours)].map(rgbOf);
	const fx = createFx(mod, { seed: 7, light, ...opts, angle: 0 });
	// a turned effect is rendered upright on a big frame and sampled turned about its point
	const big = angle ? 2 * Math.max(-x0, x1, -y0, y1) + 8 : 0;
	const frame = angle ? createFrame(2 * big, 2 * big, at[0] - big, at[1] - big) : createFrame(w, h, at[0] + x0, at[1] + y0);
	// `skip`: a stretch the effect runs through unseen
	const gap = skip ? skip[1] - skip[0] : 0;
	info[name] = { frames: count, seconds: +(to - from - gap).toFixed(2) };
	for (let i = 0; i < count; i++) {
		const due = from + ((to - from - gap) * i) / (count - 1);
		fx.update(Math.max(0, (skip && due > skip[0] ? due + gap : due) - fx.t));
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
		bands.push({ key: `zsFx_${name}${i}`, w: cw, h: ch, ax: (-x0 - l) / cw, ay: (-y0 - t) / ch, data });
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
const dir = new URL('../static/assets/sprites/zombieSiege/scene/', import.meta.url);
const file = (u) => decodeURIComponent(u.pathname).replace(/^\/([A-Za-z]:)/, '$1');
const png = file(new URL('fx.png', dir));
writeFileSync(png, PNG.sync.write(sheet));
execFileSync('python', ['-c', 'import sys,os;from PIL import Image;p=sys.argv[1];Image.open(p).save(p[:-3]+"webp",lossless=True,exact=True,quality=100,method=4);os.remove(p)', png], { env: { ...process.env, PYTHONUTF8: '1' } });
writeFileSync(new URL('fx.json', dir), JSON.stringify({ frames, meta: { image: 'fx.webp', format: 'RGBA8888', size: { w: W, h: H }, scale: '1' } }));
writeFileSync(
	new URL('../src/game/siegeFx.ts', import.meta.url),
	`/** Written by design/build_siege_fx.mjs: drawings and running time of each effect (textures zsFx_<name><n>, anchored on its point) */\nexport const SIEGE_FX = ${JSON.stringify(info, null, '\t').replace(/"(\w+)":/g, '$1:').replace(/\{\n\t\tframes: (\d+),\n\t\tseconds: ([\d.]+)\n\t\}/g, '{ frames: $1, seconds: $2 }')} as const;\nexport type SiegeFx = keyof typeof SIEGE_FX;\n`,
);
console.log(`${bands.length} drawings, ${W}x${H} (${((W * H * 4) / 1e6).toFixed(1)} MB decoded)`);
if (process.argv[2]) {
	// every 2nd drawing of each effect, in a row, twice the size
	const names = (process.argv[3] ?? '').split(',').filter(Boolean);
	const rows = Object.keys(info).filter((n) => !names.length || names.includes(n)).map((n) => bands.filter((f) => f.key.replace(/\d+$/, '') === `zsFx_${n}`).filter((_, i) => i % 2 === 0));
	const box = rows.map((r) => ({ l: Math.max(...r.map((f) => f.ax * f.w)), r: Math.max(...r.map((f) => (1 - f.ax) * f.w)), t: Math.max(...r.map((f) => f.ay * f.h)), b: Math.max(...r.map((f) => (1 - f.ay) * f.h)) }));
	const w = Math.ceil(Math.max(...rows.map((r, i) => r.length * (box[i].l + box[i].r + 4)))), h = Math.ceil(box.reduce((n, b) => n + b.t + b.b + 6, 0));
	const out = new PNG({ width: w, height: h });
	for (let i = 0; i < w * h; i++) out.data.set([70, 48, 92, 255], i * 4);
	let top = 0;
	rows.forEach((r, j) => {
		r.forEach((f, i) => {
			const x0 = Math.round(i * (box[j].l + box[j].r + 4) + box[j].l - f.ax * f.w), y0 = Math.round(top + box[j].t - f.ay * f.h);
			for (let y = 0; y < f.h; y++) for (let x = 0; x < f.w; x++) if (f.data[(y * f.w + x) * 4 + 3]) f.data.copy(out.data, ((y0 + y) * w + x0 + x) * 4, (y * f.w + x) * 4, (y * f.w + x) * 4 + 4);
		});
		top += box[j].t + box[j].b + 6;
	});
	writeFileSync(`${process.argv[2]}/fx_sheet.png`, PNG.sync.write(out));
}
