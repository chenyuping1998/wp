/**
 * The tap dancer's acts (static/assets/spines/sushiApprentice), 2026-12-26.
 *
 * His sleeves are black and his cuffs are drawn apart, so his arms may go further than the bandleader's; how far is
 * what check_cast_flow.mjs allows the mesh to stretch (the back arm about 24 degrees at the shoulder, the rest from the
 * elbow and the wrist). The older clips used a third of that and swung the whole arm as
 * one. Here every act is a score of poses on the free game's beat: he winds up the other way, hits the pose ON the
 * beat, goes past it and settles, and the parts follow one another down the arm (upper arm, forearm, hand; then coat
 * tails and tail). MascotBeatLock keeps the beat of these clips on the band's.
 *
 * Writes clips only; bones and skins stay. Idempotent. After build_jazz_performance.mjs or add_bow_clip.mjs, run again.
 * Look: node design/build_dancer_acts.mjs && SPINE=sushiApprentice ANIM=cheer TIMES=0,.2,... node design/render_bow.mjs out.png
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const file = path.join(root, 'static/assets/spines/sushiApprentice/monkey.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const BEAT = 0.375;

/** part: [bone, channel, how long after the upper arm it follows (s), how far past the pose it goes] */
const PARTS = {
	aL: ['armL', 'rotate', 0, 0.1], fL: ['armL_fore', 'rotate', 0.045, 0.2], hL: ['armL_hand', 'rotate', 0.085, 0.32],
	aR: ['armR', 'rotate', 0.01, 0.1], fR: ['armR_fore', 'rotate', 0.055, 0.2], hR: ['armR_hand', 'rotate', 0.095, 0.32],
	to: ['torso', 'rotate', -0.02, 0.1], he: ['head', 'rotate', 0.05, 0.22],
	kL: ['legL', 'rotate', 0, 0.05], cL: ['legL_calf', 'rotate', 0.02, 0.08], tL: ['legL_foot', 'rotate', 0.04, 0.1],
	kR: ['legR', 'rotate', 0, 0.05], cR: ['legR_calf', 'rotate', 0.02, 0.08], tR: ['legR_foot', 'rotate', 0.04, 0.1],
	x: ['root', 'x', 0, 0.06], sq: ['root', 'sq', 0, 0.3],
};
const rest = Object.fromEntries(Object.keys(PARTS).map((k) => [k, 0]));
const P = {
	rest: {},
	// gathered, the other way from where he is going
	wind: { aL: 9, fL: 26, hL: 10, aR: -9, fR: -17, hR: -14, to: -4, he: 6, sq: 0.06 },
	up: { aL: -40, fL: -27, hL: -25, aR: 22, fR: 26, hR: 28, to: 3, he: -8, sq: -0.03 },
	wide: { aL: -34, fL: 6, hL: -14, aR: 21, fR: 18, hR: 16, to: 4, he: -5 },
	// the open hand held out to the board
	point: { aL: -30, fL: -12, hL: 8, aR: 8, fR: 26, hR: 8, to: 6, he: -4 },
	pointLow: { aL: -20, fL: 6, hL: -8, aR: 6, fR: 20, hR: 4, to: 3, he: 3, sq: 0.025 },
	// a hand up to the brim
	tip: { aL: -42, fL: -27, hL: -26, aR: 12, fR: 20, hR: 8, to: -4, he: 7 },
	// one side, the other side: a tap step under each
	left: { aL: -36, fL: -20, hL: -12, aR: 6, fR: 28, hR: 12, to: 6, he: -7, kR: 8, cR: -11, tR: 11, x: -16 },
	right: { aL: 4, fL: -30, hL: -8, aR: 20, fR: 30, hR: 16, to: -6, he: 7, kL: -10, cL: 14, tL: -11, x: 16 },
	kick: { aL: -38, fL: -28, hL: -18, aR: 21, fR: 28, hR: 24, to: -5, he: 5, kL: -13, cL: 16, tL: -13 },
	// fists under the chin while the reels tease
	hush: { aL: -12, fL: -34, hL: -14, aR: -5, fR: 28, hR: 14, to: -3, he: 4, sq: 0.03 },
	hushLow: { aL: -9, fL: -38, hL: -20, aR: -3, fR: 32, hR: 22, to: -5, he: 8, sq: 0.055 },
};
/** act: [length in beats, steps [beat, pose, travel in beats], hops [take-off, landing, height], face from clip] */
const ACTS = {
	nod: [4, [[1, 'tip', 0.55], [2, 'tip', 0.3], [3, 'rest', 0.7]], [], 'nod'],
	cheer: [8, [[0.45, 'wind', 0.4], [1, 'up', 0.45], [1.75, 'wind', 0.4], [2, 'wind', 0.1], [3, 'up', 0.6], [4, 'wide', 0.6], [5, 'up', 0.45], [6, 'wide', 0.45], [7.4, 'rest', 0.9]], [[0.7, 1.7, 74], [2.6, 3.7, 92]], 'cheer'],
	jazzFinale: [8, [[0.5, 'wind', 0.4], [1, 'left', 0.4], [2, 'right', 0.5], [3, 'left', 0.5], [3.6, 'wind', 0.4], [4, 'kick', 0.4], [5, 'up', 0.6], [6, 'wide', 0.5], [7.4, 'rest', 0.9]], [[3.75, 4.75, 84]], 'cheer'],
	tada: [5, [[0.5, 'wind', 0.4], [1, 'up', 0.45], [2, 'wide', 0.5], [3, 'up', 0.45], [4.4, 'rest', 0.9]], [[0.72, 1.7, 66]], 'cheer'],
	// a loop of one bar: it starts and ends in the point
	conduct: [4, [[0, 'point', 0], [0.5, 'pointLow', 0.4], [1, 'point', 0.4], [1.5, 'pointLow', 0.4], [2, 'point', 0.4], [2.5, 'pointLow', 0.4], [3, 'point', 0.4], [3.5, 'pointLow', 0.4], [4, 'point', 0.4]], [], 'nod', 'point'],
	jazzListen: [8, [[0.7, 'hush', 0.6], ...[1, 2, 3, 4, 5, 6].flatMap((b) => [[b + 0.5, 'hushLow', 0.4], [b + 1, 'hush', 0.4]]), [7.9, 'rest', 0.8]], [], 'alert'],
};
// the groove is locked to the beat by its own table (MascotBeatLock GROOVE_BEAT 0.58, strokes a quarter beat in)
const GROOVE = [4.35, [[0.25, 'left', 0.25], [1.25, 'right', 0.6], [2.25, 'left', 0.6], [3.25, 'right', 0.6], [4.2, 'rest', 0.7]], [], 'nod'];

const ease = (q) => (q < 0.35 ? -0.07 * Math.sin((Math.PI * q) / 0.7) : -0.07 + 1.07 * ((q - 0.35) / 0.65) ** 1.7);
const settle = (x) => (x > 0.8 ? 0 : Math.exp(-x / 0.12) * Math.sin((2 * Math.PI * x) / 0.34));
const value = (steps, first, key, lag, past, beat, t) => {
	const at = (t - lag) / beat;
	let from = P[first][key] ?? 0, before = from, since = Infinity;
	for (const [when, pose, travel] of steps) {
		const to = P[pose][key] ?? 0;
		if (at >= when) { before = from; from = to; since = (at - when) * beat; continue; }
		if (at > when - travel) from += (to - from) * ease((at - when + travel) / travel);
		else if (since < Infinity) from += past * (from - before) * settle(since);
		return from;
	}
	return since < Infinity ? from + past * (from - before) * settle(since) : from;
};
const FPS = 30;
const MIX = 0.12;
const TAIL = 8; // degrees: their own physics swing them on top of this
const write = (name, [beats, steps, hops, face, first = 'rest'], beat) => {
	const old = data.animations[face], length = beats * beat, loops = first !== 'rest';
	const clip = { slots: structuredClone(old.slots ?? {}), bones: {} };
	// a hop throws the tail about by its physics alone, further than its mesh can bend: there the keyed drag does most of it
	if (old.physics || hops.length) clip.physics = Object.fromEntries(['tail', 'coatL', 'coatR'].map((n) => [n + '_phys', { mix: [{ time: 0, value: hops.length ? MIX : 1 }] }]));
	const N = Math.round(length * FPS);
	const sample = (fn) => Array.from({ length: N + 1 }, (_, i) => {
		const t = (i / N) * length;
		// an act ends as it began, whatever is still swinging
		const out = loops ? 1 : Math.min(1, (length - t) / 0.12);
		return [+t.toFixed(4), fn(t) * out];
	});
	const lift = (t) => { for (const [a, b, h] of hops) { const u = (t / beat - a) / (b - a); if (u > 0 && u < 1) return h * 4 * u * (1 - u); } return 0; };
	for (const [key, [bone, channel, lag, past]] of Object.entries(PARTS)) {
		if (channel === 'sq') continue;
		const keys = sample((t) => value(steps, first, key, loops ? 0 : lag, loops ? 0 : past, beat, t));
		if (!keys.some(([, v]) => Math.abs(v) > 0.05)) continue;
		if (channel === 'rotate') (clip.bones[bone] ??= {}).rotate = keys.map(([time, v]) => ({ time, value: +v.toFixed(3) }));
		else {
			const y = sample(lift);
			(clip.bones.root ??= {}).translate = keys.map(([time, v], i) => ({ time, x: +v.toFixed(2), y: +y[i][1].toFixed(2) }));
		}
	}
	if (!clip.bones.root?.translate && hops.length) (clip.bones.root ??= {}).translate = sample(lift).map(([time, y]) => ({ time, x: 0, y: +y.toFixed(2) }));
	const sq = sample((t) => value(steps, first, 'sq', 0, loops ? 0 : 0.3, beat, t) + hops.reduce((s, [, b]) => { const x = t - b * beat; return s + (x > 0 && x < 0.5 ? 0.07 * Math.exp(-x / 0.1) * Math.cos((2 * Math.PI * x) / 0.3) : 0); }, 0));
	(clip.bones.root ??= {}).scale = sq.map(([time, v]) => ({ time, x: +(1 + v * 0.7).toFixed(4), y: +(1 - v).toFixed(4) }));
	// coat tails and tail are dragged by the body: they answer its turn and its lift, late
	const drag = (t) => { const f = (u) => value(steps, first, 'to', 0, 0, beat, u) * 1.6 + value(steps, first, 'x', 0, 0, beat, u) * 0.5 - lift(u) * 0.12; const a = Math.max(0, t - 0.1), b = Math.max(0, t - 0.2); return (f(b) - f(a)) * 1.5 + f(a) * 0.35; };
	for (const [bone, k] of [['coatL', 0.8], ['coatR', -0.7], ['tail', 1]]) clip.bones[bone] = { rotate: sample((t) => Math.max(-TAIL, Math.min(TAIL, k * drag(t)))).map(([time, v]) => ({ time, value: +v.toFixed(3) })) };
	data.animations[name] = clip;
	return `${name} ${length.toFixed(2)}s`;
};
void rest;
const done = Object.entries(ACTS).map(([name, act]) => write(name, act, BEAT));
done.push(write('jazzGroove', GROOVE, 0.58));
fs.writeFileSync(file, JSON.stringify(data) + '\n');
console.log('tap dancer: ' + done.join(' / '));
