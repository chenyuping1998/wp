/**
 * The drawn symbol acts (2026-12-05, "爵士那一款的背景跟獎圖也使用逐格做動態加強"): eight drawings, the shipped art at
 * both ends and six new ones between (design/逐格_20261205: build_order.py → process_symbols.py →
 * export_symbol_frames.py, which writes symbolFrames.json and the atlases in static/assets/sprites/symbolFrames/).
 *
 * PLAYED AT THE SCREEN'S FULL RATE (2026-12-26, 「獎圖動態更強」). Eight drawings in 0.8 s are ten pictures a second, and
 * they stepped. The JSON now carries, for each neighbouring pair, a mesh of where the paint of one stands in the other
 * (inbetween.py): between two drawings the first is pushed toward the second, and from half way on the second is pushed
 * back toward the first. The two stand in the same place there, so nothing is blended and the ink stays crisp.
 *
 * So an act is no longer a hold table but a CURVE through the drawings (`at`: 0 and 7 are the still, 1..6 the cels, a
 * fraction is between two), plus what the whole symbol does on its card: it swells, bounces, leans and squashes about its
 * foot. Four acts share the drawings:
 *
 *  - land    the stop: arrives squashed, rebounds through its drawings, over before the board is read;
 *  - idle    the idle director's pick: the same act, unhurried;
 *  - win     EVERY note of the symbol's phrase (game/jazzBand.ts) is a hit on screen: wind-up, then a hit drawing on each
 *            beat, and the symbol bounces between them. It used to show the first one only;
 *  - catch   the Bandleader while the records fly into his hat (components/BanditCollect.svelte): a hit per record.
 */
import data from './symbolFrames.json';

export type PointFrame = { x: number; y: number; rot: number; sx: number; sy: number };
type Move = { f: number[]; b: number[] };
type Entry = { x: number; y: number; w: number; h: number; foot: number; badge?: PointFrame[]; moves: Move[] };
export const SYMBOL_FRAMES = data as unknown as { space: number; cols: number; grid: number; symbols: Record<string, Entry> };

export const frameActKey = (name: string) => `symFrame${name}`;
export const hasFrameAct = (assets: Record<string, unknown> | undefined, name: string) =>
	name in SYMBOL_FRAMES.symbols && !!assets?.[frameActKey(name)];

// ─── curves ─────────────────────────────────────────────────────────────────
type Ease = (u: number) => number;
const soft: Ease = (u) => u * u * (3 - 2 * u);
/** gathers speed and arrives at full tilt: for hits */
const into: Ease = (u) => u ** 2.2;
/** leaves at once, arrives gently */
const out: Ease = (u) => 1 - (1 - u) ** 2.4;
type Key = readonly [ms: number, value: number, ease?: Ease];

const curve = (keys: readonly Key[]) => (t: number) => {
	if (t <= keys[0][0]) return keys[0][1];
	for (let i = 1; i < keys.length; i++) {
		const [ms, value, ease = soft] = keys[i];
		if (t > ms) continue;
		const [from, start] = keys[i - 1];
		return ms <= from ? value : start + (value - start) * ease((t - from) / (ms - from));
	}
	return keys[keys.length - 1][1];
};
/** what a hit leaves behind: full at the hit, swinging out within a third of a second */
const ring = (x: number, period = 215, life = 92) => (x < 0 || x > 600 ? 0 : Math.exp(-x / life) * Math.cos((2 * Math.PI * x) / period));

/** where an act stands at one moment (lengths in display px, about the symbol's foot) */
export type ActPose = { at: number; lift: number; x: number; sx: number; sy: number; rock: number; air: number };
export type Act = { ms: number; pose: (ms: number) => ActPose };

// ─── the landing and the idle ───────────────────────────────────────────────
const HEAVY = ['W', 'S'];

const land = (name: string): Act => {
	const heavy = HEAVY.includes(name);
	const ms = heavy ? 560 : 430;
	const at = curve(heavy
		? [[0, 0], [90, 1, out], [210, 3], [330, 4], [430, 6], [560, 7]]
		: [[0, 0], [80, 1, out], [180, 3], [290, 5], [430, 7]]);
	const lift = curve([[0, 0], [90, 0], [190, heavy ? 13 : 7, out], [300, 0, into], [ms, 0]]);
	const deep = heavy ? 0.24 : 0.19;
	return {
		ms,
		pose: (t) => {
			// the record's printed value rides it (SackBadge) and cannot be squashed: its drawings do the bouncing
			const squash = name === 'P' ? 0 : deep * ring(t - 30, 240, 80) * Math.min(1, t / 30 + 0.35) + 0.07 * ring(t - 300, 190, 60);
			const up = name === 'P' ? 0 : lift(t);
			return { at: at(t), lift: up, x: 0, sx: 1 + 0.72 * squash, sy: 1 - squash, rock: 0, air: Math.min(1, up / 12) };
		},
	};
};

const idle = (name: string): Act => {
	const at = curve([[0, 0], [150, 1], [310, 2], [450, 4, into], [700, 4], [840, 5], [980, 6], [1180, 7]]);
	return {
		ms: 1180,
		pose: (t) => {
			const squash = name === 'P' ? 0 : 0.05 * ring(t - 450);
			return { at: at(t), lift: 0, x: 0, sx: 1 + 0.7 * squash, sy: 1 - squash, rock: 0, air: 0 };
		},
	};
};

// ─── the win: one hit per note ──────────────────────────────────────────────
type Style = {
	/** how much bigger the symbol stands while it plays */
	swell: number;
	/** the squash a hit leaves */
	kick: number;
	/** the burst a hit gives the whole symbol (the horn's blast) */
	burst: number;
	/** highest bounce between two hits, px */
	hop: number;
	/** lean on hit i, degrees */
	lean: (i: number) => number;
	/** the drawing on hit i, and the one it passes on the way to the next */
	hit: (i: number) => number;
	dip: (i: number) => number;
	/** from the last hit home: [ms after it, drawing] */
	home: readonly (readonly [number, number])[];
};
const side = (deg: number) => (i: number) => (i % 2 ? deg : -deg);
const STYLE: Record<string, Style> = {
	// the horn rears back to breathe and throws itself into each blast
	H1: { swell: 0.2, kick: 0, burst: 0.13, hop: 0, lean: () => 7, hit: () => 4, dip: () => 2,
		home: [[190, 3.7], [330, 5], [440, 6], [560, 7]] },
	// the bass walks: neck and body swing the other way on every note
	H2: { swell: 0.24, kick: 0.11, burst: 0, hop: 12, lean: side(8), hit: (i) => (i % 2 ? 3 : 4), dip: () => 2.1,
		home: [[150, 4], [260, 5], [360, 6], [480, 7]] },
	// the sticks: flat out on the beats, up between
	H3: { swell: 0.22, kick: 0.17, burst: 0, hop: 9, lean: side(3), hit: (i) => (i === 5 ? 6 : i % 3 === 0 ? 3 : 5), dip: () => 4,
		home: [[150, 6], [330, 7]] },
	// the banjo's neck whips left on the down-strum and right on the up
	H4: { swell: 0.22, kick: 0.1, burst: 0, hop: 12, lean: side(9), hit: (i) => (i % 2 ? 3 : 4), dip: () => 3.5,
		home: [[130, 4], [250, 5], [350, 6], [470, 7]] },
	// the Bandleader: his hat goes up on the first beat, higher on the second, then he winks
	W: { swell: 0.27, kick: 0.13, burst: 0, hop: 20, lean: side(6), hit: (i) => (i === 0 ? 3 : 4), dip: () => 3,
		home: [[260, 4], [380, 5], [480, 6], [720, 6], [830, 7]] },
	// the mic croons: over to one side, then far over to the other
	S: { swell: 0.27, kick: 0.09, burst: 0.04, hop: 8, lean: side(7), hit: (i) => (i === 0 ? 3 : 4), dip: () => 2.4,
		home: [[260, 4], [390, 5], [500, 6], [620, 7]] },
};

const playing = (name: string, hits: readonly number[], style: Style, catching = false): Act => {
	const first = hits[0], last = hits[hits.length - 1];
	const wind = Math.max(0, first - 290);
	const w = (u: number) => wind + (first - wind) * u;
	const at: Key[] = [[0, 0], [wind, 0], [w(0.45), 1], [w(0.8), name === 'W' || name === 'H3' ? 1 : 2]];
	const lean: Key[] = [[0, 0], [wind, 0], [w(0.75), -0.8 * style.lean(0)]];
	hits.forEach((hit, i) => {
		// on the hit, not after it: the drawing arrives at full tilt
		at.push([hit, style.hit(i), into]);
		lean.push([hit, style.lean(i), into]);
		const next = hits[i + 1];
		if (next === undefined) return;
		const gap = next - hit;
		if (gap > 90) at.push([hit + gap * 0.52, style.dip(i), out]);
		if (gap > 400) { at.push([next - 70, style.dip(i)]); lean.push([next - 90, -0.7 * style.lean(i + 1)]); }
	});
	const homeward = catching ? [[200, 4], [330, 5], [430, 6], [760, 6], [880, 7]] as const : style.home;
	for (const [after, drawing] of homeward) at.push([last + after, drawing]);
	const end = last + homeward[homeward.length - 1][0];
	lean.push([last + 170, style.lean(hits.length - 1) * 0.5], [end - 60, 0], [end, 0]);
	const up = 1 + style.swell;
	// it answers its light at once (a small pop), gathers itself, and stands up on the first note
	const notice: Key[] = wind > 160 ? [[0, 1], [70, 1.07, out], [160, 1], [wind, 1]] : [[0, 1]];
	const swell = curve([...notice, [w(0.7), 0.93], [first, up, into], [last + 160, 1 + style.swell * 0.82], [end, 1]]);
	const atCurve = curve(at), leanCurve = curve(lean);
	return {
		ms: end,
		pose: (t) => {
			let squash = 0, burst = 0, lift = 0;
			for (let i = 0; i < hits.length; i++) {
				const since = t - hits[i];
				if (since < 0) break;
				// a run of quick notes must not add up to a pancake
				const share = i + 1 < hits.length && hits[i + 1] - hits[i] < 120 ? 0.5 : 1;
				squash = squash * 0.35 + style.kick * share * ring(since);
				burst = burst * 0.35 + style.burst * share * ring(since, 260, 120);
				const next = hits[i + 1];
				if (next !== undefined && t < next) {
					const u = since / (next - hits[i]);
					lift = Math.min(style.hop, (next - hits[i]) ** 2 * 1.75e-4) * 4 * u * (1 - u);
				}
			}
			// off the last note: one more, lower
			const tail = (t - last) / 300;
			if (tail > 0 && tail < 1 && style.hop) lift = style.hop * 0.8 * 4 * tail * (1 - tail);
			const s = swell(t) + burst;
			return { at: atCurve(t), lift, x: 0, sx: s * (1 + 0.8 * squash), sy: s * (1 - squash), rock: leanCurve(t), air: Math.min(1, Math.max(0, (s - 1) / style.swell) * 0.6 + lift / 24) };
		},
	};
};

/** the act of `name` in one of its four modes; `hits` (win, catch) in the act's own ms */
export const frameAct = (name: string, mode: 'land' | 'idle' | 'win' | 'catch', hits: readonly number[] = []): Act => {
	if (mode === 'land') return land(name);
	const style = STYLE[name];
	if (mode === 'idle' || !style || !hits.length) return idle(name);
	return playing(name, hits, mode === 'catch' ? { ...style, swell: 0.2, hop: 13 } : style, mode === 'catch');
};

// ─── the record's label ─────────────────────────────────────────────────────
const REST: PointFrame = { x: 128, y: 128, rot: 0, sx: 1, sy: 1 };
const badgeOf = (list: PointFrame[] | undefined, d: number) => (list && d >= 1 && d <= 6 ? list[d - 1] : REST);
/** where the record's label is at `at` (SackBadge's 256 canvas), so its value rides it */
export const badgeAt = (name: string, at: number): PointFrame => {
	const list = SYMBOL_FRAMES.symbols[name]?.badge;
	if (!list) return REST;
	const i = Math.max(0, Math.min(6, Math.floor(at))), u = Math.max(0, Math.min(1, at - i));
	const a = badgeOf(list, i), b = badgeOf(list, i + 1);
	const mix = (p: number, q: number) => p + (q - p) * u;
	return { x: mix(a.x, b.x), y: mix(a.y, b.y), rot: 0, sx: mix(a.sx, b.sx), sy: mix(a.sy, b.sy) };
};
