// The symbols' win, re-timed to three beats on the music (2026-12-12, user: make the symbol win animation smoother,
// more engaging and more fun).
//
//   node design/fang_win_beats.mjs          (build_fang_spine_wins.mjs runs it at the end)
//
// Before: one big hop with a wobble, keyed every ~.1 s with straight segments (the speed jumped at every key). Now the
// whole card (bone itemBase) does the Pragmatic three-beat win (wp/.claude/skills/slot-motion-recipes §1.2):
//   .15 s  a squat (anticipation): squashed, a little down, leaning back
//   .40 s  POP — the biggest hop, stretched on the way up, round at the top
//   .60 s  lands, squashes, the bottom stays on the floor
//   .80 s  second hop, smaller, leaning the other way
//   1.00   lands
//   1.20   third, smallest
//   1.40   a last tiny settle, 1.60 at rest
// The hops fall on the base game's eighth notes (.2 s), so a winning card bounces with the BGM. The curve is a
// monotone cubic through those poses, baked at 30 fps (smooth speed, no overshoot between poses). The parts' own
// gags (the coffin lid and its bat, the goblet's umbrella, the garlic's grin, the bat's wings, the moon's wings) are
// untouched and play on top. Low symbols move at 65%, W and S at 110%. Start and end are the rest pose, so the reel
// art (bake_static_from_rigs.py) still hands over invisibly.
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const runtime = path.join(root, 'static/assets/spines/fangWins');
const H = 256;
const FPS = 30;
const END = 1.6;
/** half the art's height: a squash is anchored at the card's foot */
const FOOT = 112;

const POSES = {
	y: [[0, 0], [0.15, -0.035], [0.4, 0.13], [0.6, -0.02], [0.8, 0.075], [1.0, -0.012], [1.2, 0.04], [1.4, -0.006], [END, 0]],
	sx: [[0, 1], [0.15, 1.07], [0.27, 0.96], [0.4, 1.1], [0.6, 1.08], [0.7, 0.98], [0.8, 1.06], [1.0, 1.05], [1.1, 0.99], [1.2, 1.03], [1.4, 1.01], [END, 1]],
	sy: [[0, 1], [0.15, 0.9], [0.27, 1.08], [0.4, 1.1], [0.6, 0.92], [0.7, 1.05], [0.8, 1.06], [1.0, 0.95], [1.1, 1.03], [1.2, 1.03], [1.4, 0.99], [END, 1]],
	r: [[0, 0], [0.15, 1.5], [0.4, -5], [0.6, -1], [0.8, 4], [1.0, 0.5], [1.2, -2.5], [1.4, 0.5], [END, 0]],
};

/** Fritsch–Carlson monotone cubic through the poses */
function monotone(points) {
	const n = points.length;
	const x = points.map((p) => p[0]), y = points.map((p) => p[1]);
	const d = [], m = new Array(n).fill(0);
	for (let i = 0; i < n - 1; i++) d.push((y[i + 1] - y[i]) / (x[i + 1] - x[i]));
	// harmonic mean of the neighbouring slopes; 0 at a turning point (that pose is a peak or a trough)
	for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (2 * d[i - 1] * d[i]) / (d[i - 1] + d[i]);
	return (t) => {
		if (t <= x[0]) return y[0];
		if (t >= x[n - 1]) return y[n - 1];
		let i = 0;
		while (t > x[i + 1]) i++;
		const h = x[i + 1] - x[i], s = (t - x[i]) / h;
		const h00 = 2 * s ** 3 - 3 * s ** 2 + 1, h10 = s ** 3 - 2 * s ** 2 + s, h01 = -2 * s ** 3 + 3 * s ** 2, h11 = s ** 3 - s ** 2;
		return h00 * y[i] + h10 * h * m[i] + h01 * y[i + 1] + h11 * h * m[i + 1];
	};
}

// 12-19: the letters play their own gags on glyphAct now (build_fang_spine_wins.mjs refineGlyph): a softer beat under
// them, none under the A, which the bat carries (the bat is not under itemBase)
const amp = (id) => (id === 'l1' ? 0 : id.startsWith('l') ? 0.35 : id === 'w' || id === 's' ? 1.1 : 1);
const r3 = (v) => Math.round(v * 1000) / 1000;

for (const id of fs.readdirSync(runtime)) {
	const file = path.join(runtime, id, `${id}.json`);
	if (!fs.existsSync(file)) continue;
	const json = JSON.parse(fs.readFileSync(file, 'utf8'));
	const win = json.animations?.win;
	if (!win) continue;
	const a = amp(id);
	const f = Object.fromEntries(Object.entries(POSES).map(([k, pts]) => [k, monotone(pts.map(([t, v]) => [t, k === 'sx' || k === 'sy' ? 1 + (v - 1) * a : v * a]))]));
	const keys = { translatex: [], translatey: [], scalex: [], scaley: [], rotate: [] };
	for (let i = 0; i <= Math.round(END * FPS); i++) {
		const t = r3(i / FPS);
		const sy = f.sy(t);
		keys.translatex.push({ time: t, value: 0 });
		// the foot stays down while the card squashes
		keys.translatey.push({ time: t, value: r3(f.y(t) * H + (sy - 1) * FOOT) });
		keys.scalex.push({ time: t, value: r3(f.sx(t)) });
		keys.scaley.push({ time: t, value: r3(sy) });
		keys.rotate.push({ time: t, value: r3(f.r(t)) });
	}
	win.bones ??= {};
	win.bones.itemBase = keys;
	fs.writeFileSync(file, JSON.stringify(json));
	console.log(`${id}: itemBase three-beat win (amplitude ${a})`);
}
