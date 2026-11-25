/**
 * Hold tables for the cast moves drawn frame by frame (2026-11-19 review: "character animations could be
 * improved"). Frames at 60 fps each drawing is held, the last one included. The table is chosen by how
 * many KEY + first-level in-between drawings the atlas has (game/sumoFramesMeta.json `order`), so the
 * keys-only version and the 15-drawing version play without code changes (game-reskin
 * references/frame-animation.md §6).
 *
 * Round 4 (Stone 11-19 after front v25, 「好像有點卡」): at 15 drawings the moves changed drawing only every
 * 67-167 ms (about 10 a second) next to a 60 fps skeleton and background, and read as jumpy. One more
 * in-between (`q_<a>__<b>`) goes between every two neighbours; it takes the second half of the slot of the
 * drawing before it, so the total length and the cue (stomp / release) stay exactly where they were, and a
 * long hold keeps most of its time (the q gets 3 frames).
 */
export const SUMO_FRAME_FPS = 60;

const TABLES: Record<string, Record<number, number[]>> = {
	// keys: rest, sink, shift, knee up, leg high, STOMP (cue), hold, rest
	// (15: the stomp drawing, the shout, holds 8 frames so it reads; review 2026-11-19 round 2)
	shiko: {
		8: [6, 10, 10, 9, 16, 4, 22, 10],
		15: [4, 4, 5, 5, 5, 5, 5, 5, 9, 3, 8, 10, 9, 5, 6],
	},
	// keys: rest, scoop, cup, wind-up, THROW (cue), follow-through, settle, rest
	salt: {
		8: [6, 9, 9, 10, 4, 12, 14, 10],
		15: [4, 4, 5, 5, 5, 5, 6, 3, 2, 2, 7, 6, 8, 5, 6],
		// FG salt has no follow-through drawing (its throwing arm changed hands)
		7: [6, 9, 9, 10, 4, 16, 12],
		13: [4, 4, 5, 5, 5, 5, 6, 3, 2, 3, 10, 5, 8],
	},
};

/** frames each drawing of `order` is held; q_ drawings split the slot of the drawing before them */
export function holdsFor(move: 'shiko' | 'salt', order: string[]): number[] {
	const base = order.filter((n) => !n.startsWith('q_'));
	const table = TABLES[move][base.length] ?? base.map(() => 6);
	const out: number[] = [];
	let b = -1;
	for (const name of order) {
		if (!name.startsWith('q_') || out.length === 0) {
			b++;
			out.push(table[b] ?? 6);
			continue;
		}
		const prev = out.length - 1;
		const h = out[prev];
		const q = h >= 8 ? 3 : Math.max(1, Math.round(h / 2));
		out[prev] = Math.max(1, h - q);
		out.push(q);
	}
	return out;
}

/** a moving hold: a drawing held 6 frames or more swells a touch and settles back, about the pinned foot,
 * so a held pose never looks frozen next to the 60 fps scene (scale x, scale y) */
export function holdBreath(framesIn: number, hold: number): [number, number] {
	if (hold < 6) return [1, 1];
	const u = Math.min(1, Math.max(0, framesIn / hold));
	const s = Math.sin(Math.PI * u);
	return [1 - 0.004 * s, 1 + 0.009 * s];
}

/** A drawn reaction played as a track of drawings (round 4: the cheer and the win pump replace the skeleton's
 * celebrate and jab). Built from the atlas' segments (`<from>-<to>`: every drawing from one key to the next,
 * both ends included, in-betweens cut in or not). Every cycle starts and ends on `r`, the rig's own rest
 * render, so leaving the move (back to the skeleton) never jumps. */
export type FrameTrack = { names: string[]; holds: number[]; cycleStarts: number[] };
type Segments = Record<string, string[]>;

function push(t: FrameTrack, seg: string[] | undefined, step: number, endHold: number, reverse = false) {
	if (!seg || seg.length < 2) return;
	const path = (reverse ? [...seg].reverse() : seg).slice(1);
	path.forEach((n, k) => {
		t.names.push(n);
		t.holds.push(k === path.length - 1 ? endHold : step);
	});
}

/** big-win cheer: A = crouch, both gloves up roaring (held), back down; B = belly drum, four beats; A, B, A, B ... */
export function cheerTrack(seg: Segments, cycles = 14): FrameTrack {
	const t: FrameTrack = { names: ['r'], holds: [4], cycleStarts: [0] };
	for (let c = 0; c < cycles; c++) {
		if (c > 0) t.cycleStarts.push(t.names.length - 1);
		if (c % 2 === 0) {
			push(t, seg['r-c1'], 3, 6);
			push(t, seg['c1-c2'], 2, 26);
			push(t, seg['c1-c2'], 3, 4, true);
			push(t, seg['r-c1'], 3, 5, true);
		} else {
			push(t, seg['r-c3'], 3, 5);
			for (let beat = 0; beat < 4; beat++) push(t, seg['c3-c4'], 3, 5, beat % 2 === 1);
			push(t, seg['r-c3'], 3, 5, true);
		}
	}
	return t;
}

/** 2x-15x win: wind-up, one glove punched up (held), back to rest */
export function pumpTrack(seg: Segments): FrameTrack {
	const t: FrameTrack = { names: ['r'], holds: [2], cycleStarts: [0] };
	push(t, seg['r-r1'], 3, 5);
	push(t, seg['r1-r2'], 2, 16);
	push(t, seg['r1-r2'], 3, 3, true);
	push(t, seg['r-r1'], 3, 3, true);
	return t;
}

/**
 * LEAN-IN (review 2026-11-23, Stone 「逐格影片角色再順暢一點（可以用程式修）」). Some swaps are big steps: the crouch
 * lands in one drawing, the shiko sink is held 2 frames. Two drawings are never blended (a double exposure,
 * frame-animation.md), so instead the drawing on screen squashes about the ground line toward the next
 * drawing's head height and shears (feet fixed) toward its upper body over the last LEAN_FRAMES of its hold.
 * The table (design/sumo_frames/lean_table.py → sumoFramesMeta `lean`) holds, per swap `a>b`, the scale y and
 * the head shift / head height at the end of the hold, already clamped inside the move's bounds; pairs not in
 * it (the stomp landing, a release path's shortcuts) swap hard as before.
 */
export type LeanTable = Record<string, number[]>;
export const LEAN_FRAMES = 4;

/** [scale y about the foot line, shear] for drawing `a` on its way to `b`, `framesIn` frames into a hold of `hold` */
export function leanAt(lean: LeanTable | undefined, a: string, b: string | undefined, framesIn: number, hold: number): [number, number] {
	if (!lean || !b) return [1, 0];
	const v = lean[`${a}>${b}`];
	if (!v) return [1, 0];
	const start = Math.max(0, hold - LEAN_FRAMES);
	const u = hold > start ? Math.min(1, Math.max(0, (framesIn - start) / (hold - start))) : 0;
	return [1 + (v[0] - 1) * u, v[1] * u];
}

/** a 2-frame hold before a big step has no room to lean: it takes one frame from the next drawing (total and
 * cue unchanged when both sit on the same side of the cue; at most one frame off when they straddle it) */
export function retime(names: string[], holds: number[], lean: LeanTable | undefined): number[] {
	const out = [...holds];
	if (!lean) return out;
	for (let i = 0; i < names.length - 1; i++) {
		const v = lean[`${names[i]}>${names[i + 1]}`];
		// 11-24: only when there is a lean to show — a pair whose lean came out flat (the pump's rest -> first
		// in-between) gained nothing and left the next drawing 2 frames, two big swaps 33 ms apart
		const leans = v && (Math.abs(v[0] - 1) > 1e-3 || Math.abs(v[1]) > 1e-3);
		if (v && v[2] && leans && out[i] < 3 && out[i + 1] >= 3) {
			out[i] += 1;
			out[i + 1] -= 1;
		}
	}
	return out;
}

/**
 * WARP (2026-11-24, Stone 「一格一格想辦法用程式修到沒破綻」): over the last frames of a drawing's hold it is pushed along
 * the warp mesh toward the next drawing (sumoFrameWarp), and over the first frames of the next one that drawing is
 * pulled back from the previous along the reverse mesh, so the figure keeps moving at 60 fps between drawings and the
 * swap lands where both stand halfway. One drawing on screen at a time — never a blend of two. A long hold keeps its
 * middle still (only WARP_EDGE frames at each end move). `amount` is the share of the mesh to apply (0..1).
 */
export const WARP_EDGE = 3;
export function warpAt(framesIn: number, hold: number, prevHold: number | undefined, nextHold: number | undefined): { toward: -1 | 0 | 1; amount: number } {
	if (framesIn < 0) return { toward: 0, amount: 0 };
	if (prevHold !== undefined) {
		const ma = Math.min(WARP_EDGE, prevHold / 2), mb = Math.min(WARP_EDGE, hold / 2);
		if (mb > 0 && framesIn < mb) return { toward: -1, amount: 1 - (ma + framesIn) / (ma + mb) };
	}
	if (nextHold !== undefined) {
		const ma = Math.min(WARP_EDGE, hold / 2), mb = Math.min(WARP_EDGE, nextHold / 2);
		if (ma > 0 && framesIn > hold - ma) return { toward: 1, amount: Math.min(1, (framesIn - (hold - ma)) / (ma + mb)) };
	}
	return { toward: 0, amount: 0 };
}
