/**
 * The MG <-> FG transition's geometry (1126J; drawn by components/TransitionAnimation.svelte, checked by
 * design/check_transition_cover.mjs). Pure numbers, no imports, so the node check runs this very file.
 *
 * The chequered flag (fx/transition_flag.jpg) is a cloth: a grid mesh whose two free edges flutter —
 * the leading (left) edge snaps in ahead of the sweep, the trailing (right) edge waves on the way out —
 * with a ripple running along the cloth. Ink edges trace both free edges; drawn smoke puffs
 * (fx/smoke_00..11) are pushed ahead of the leading edge on the way in and left behind the trailing
 * edge on the way out.
 *
 * Timing is the placeholder's, unchanged (TRANSITION_MS, each part divided by the turbo scale):
 *   0 .. in               the wash rises, the cloth sweeps in from the right
 *   in                    full cover -> `onblack` (the caller swaps the scene here; the wash is opaque)
 *   in .. in+hold         held, the cloth flutters in place, still covering every pixel
 *   in+hold               `onclear` (stateGame.sceneCovered -> false: the intro card's clock starts)
 *   in+hold .. total      the cloth sweeps on out to the left, the wash clears; `oncomplete` at total
 * The easing, the lean and the wash are the placeholder's formulas. The cloth is larger (COVER_SCALE
 * 1.12 -> 1.24) and sweeps a little further, so the fluttering edges stay off screen through the hold
 * and at both ends.
 */

/** the placeholder's three parts, ms at normal speed (TransitionAnimation divides by featureTimeScale) */
export const TRANSITION_MS = { in: 400, hold: 400, out: 400 } as const;

export type FlagTiming = { inMs: number; holdMs: number; outMs: number };

/** the flag image's size (fx/transition_flag.jpg) */
export const FLAG_IMAGE = { width: 1920, height: 1080 } as const;
/** the cloth over a cover-fit of the screen (the placeholder used 1.12; the flutter needs the margin) */
export const COVER_SCALE = 1.24;
/** the lean (rad): the placeholder's −0.03 at rest, +0.04 per unit of the sweep */
const LEAN = { base: -0.03, travel: 0.04, holdWobble: 0.004 } as const;
/** free-edge flutter: amplitude (share of the cloth's height) and how far in it reaches (share of its width) */
export const EDGE = { amp: 0.045, reach: 0.2 } as const;
/** the ripple along the cloth (share of its height), and the stretch it makes (share of its width) */
const RIPPLE = { amp: 0.012, stretch: 0.008 } as const;
/** mesh resolution: rows fine enough for the edge waves (about ten segments per wave), columns for the reach */
export const CLOTH_GRID = { cols: 24, rows: 36 } as const;

const clamp01 = (n: number) => Math.max(0, Math.min(1, n));
const ease = (t: number) => t * t * (3 - 2 * t);
const TAU = Math.PI * 2;

export type FlagFrame = {
	phase: 'in' | 'hold' | 'out';
	/** 0..1 inside the current phase (raw, not eased) */
	k: number;
	/** wave clock, s */
	t: number;
	/** the cloth's centre, lean and size, screen px */
	cx: number;
	cy: number;
	rotation: number;
	width: number;
	height: number;
	/** the ink wash under it */
	wash: number;
};

/** Where the cloth is at `elapsed` ms on a `screenW` x `screenH` canvas. */
export const flagFrame = (elapsed: number, screenW: number, screenH: number, timing: FlagTiming): FlagFrame => {
	const { inMs, holdMs, outMs } = timing;
	const inRaw = clamp01(elapsed / inMs);
	const outRaw = clamp01((elapsed - inMs - holdMs) / outMs);
	const phase = elapsed < inMs ? 'in' : elapsed < inMs + holdMs ? 'hold' : 'out';
	const cover = Math.max(screenW / FLAG_IMAGE.width, screenH / FLAG_IMAGE.height) * COVER_SCALE;
	const width = FLAG_IMAGE.width * cover;
	const height = FLAG_IMAGE.height * cover;
	// +1 = off the right edge, 0 = centred, -1 = off the left edge (eased like the placeholder)
	const pos = elapsed < inMs + holdMs ? 1 - ease(inRaw) : -ease(outRaw);
	const holdWave = phase === 'hold' ? Math.sin(((elapsed - inMs) / holdMs) * TAU) : 0;
	// the sweep reaches far enough that the fluttering edge is off screen at both ends
	const travel = width + screenW * 0.12 + EDGE.amp * height + RIPPLE.stretch * width;
	return {
		phase,
		k: phase === 'in' ? inRaw : phase === 'hold' ? clamp01((elapsed - inMs) / holdMs) : outRaw,
		t: elapsed / 1000,
		cx: screenW / 2 + pos * travel,
		cy: screenH / 2 + holdWave * screenH * 0.006,
		rotation: LEAN.base + LEAN.travel * pos + LEAN.holdWobble * holdWave,
		width,
		height,
		wash: elapsed < inMs ? ease(inRaw) : 1 - ease(outRaw),
	};
};

/** The cloth's offset (px, cloth-local, before the lean) at (u, v) ∈ [0, 1]², u left -> right, v top -> bottom. */
export const clothOffset = (u: number, v: number, t: number, width: number, height: number): [number, number] => {
	const lead = Math.max(0, 1 - u / EDGE.reach) ** 2;
	const trail = Math.max(0, 1 - (1 - u) / EDGE.reach) ** 2;
	// two waves per edge, different lengths and speeds, so the edge never reads as one clean sine
	const leadWave = 0.6 * Math.sin(TAU * 1.35 * v + 11 * t) + 0.4 * Math.sin(TAU * (2.9 * v + 0.17) - 17 * t);
	const trailWave = 0.6 * Math.sin(TAU * (1.1 * v + 0.4) + 9 * t) + 0.4 * Math.sin(TAU * 3.3 * v - 15 * t);
	const ripple = Math.sin(TAU * (2.2 * u - 1.6 * t + 0.35 * v));
	const stretch = Math.sin(TAU * (1.7 * u - 1.3 * t + 1.1 * v));
	return [
		EDGE.amp * height * (lead * leadWave + trail * trailWave) + RIPPLE.stretch * width * stretch,
		RIPPLE.amp * height * ripple * (0.35 + 0.65 * Math.max(lead, trail)),
	];
};

/** Screen position of the cloth's point (u, v) in `frame`. */
export const clothPoint = (frame: FlagFrame, u: number, v: number): [number, number] => {
	const [dx, dy] = clothOffset(u, v, frame.t, frame.width, frame.height);
	const x = (u - 0.5) * frame.width + dx;
	const y = (v - 0.5) * frame.height + dy;
	const c = Math.cos(frame.rotation);
	const s = Math.sin(frame.rotation);
	return [frame.cx + x * c - y * s, frame.cy + x * s + y * c];
};

/** The grid's uvs and triangles (row-major, like pixi's PlaneGeometry). */
export const clothGrid = (cols = CLOTH_GRID.cols, rows = CLOTH_GRID.rows) => {
	const vx = cols + 1;
	const vy = rows + 1;
	const uvs = new Float32Array(vx * vy * 2);
	for (let i = 0; i < vx * vy; i++) {
		uvs[i * 2] = (i % vx) / cols;
		uvs[i * 2 + 1] = Math.floor(i / vx) / rows;
	}
	const indices = new Uint32Array(cols * rows * 6);
	let n = 0;
	for (let y = 0; y < rows; y++)
		for (let x = 0; x < cols; x++) {
			const a = y * vx + x;
			const b = a + 1;
			const c = a + vx;
			const d = c + 1;
			indices.set([a, b, c, b, d, c], n);
			n += 6;
		}
	return { uvs, indices, vx, vy };
};

/** Fill `out` (2 per vertex, the grid's order) with the cloth's screen positions in `frame`. */
export const clothPositions = (frame: FlagFrame, out: Float32Array, cols = CLOTH_GRID.cols, rows = CLOTH_GRID.rows) => {
	const vx = cols + 1;
	for (let i = 0; i < out.length / 2; i++) {
		const [x, y] = clothPoint(frame, (i % vx) / cols, Math.floor(i / vx) / rows);
		out[i * 2] = x;
		out[i * 2 + 1] = y;
	}
	return out;
};

/** One free edge as a polyline on the mesh's own row samples (so the ink lies exactly on the cloth's edge). */
export const clothEdge = (frame: FlagFrame, side: 'lead' | 'trail', rows = CLOTH_GRID.rows) =>
	Array.from({ length: rows + 1 }, (_, r) => clothPoint(frame, side === 'lead' ? 0 : 1, r / rows));

/** the ink line along the free edges, share of the screen height (at least 2 px) */
export const EDGE_INK = 0.006;

/** smoke: rows along the edge (v), and the drawn puff's height as a share of the cloth's */
const PUFF_V = [0.12, 0.31, 0.5, 0.68, 0.87] as const;
export const PUFF_COUNT = PUFF_V.length;
const PUFF_HEIGHT = 0.15;
/** the drawn sequence fx/smoke_00..11 */
export const SMOKE_FRAMES = 12;
/** smoke_00's height (px): the sequence grows by itself, every frame is drawn at the same scale */
export const SMOKE_BASE_HEIGHT = 154;

/**
 * One drawn puff. `alpha` is the same for every puff of a frame: the component fades the smoke layer as
 * one picture (AlphaFilter), so the puffs' ink outlines never show through each other while they fade.
 * `flip` mirrors alternate puffs so a row is not five copies of one drawing.
 */
export type Puff = { x: number; y: number; scale: number; frame: number; alpha: number; rotation: number; flip: boolean };

/**
 * The puffs in `frame`: in -> pushed ahead of the leading edge, billowing (frames 0..8) and dispersing
 * (faded out over PUFF_IN_FADE of the sweep in: on wide screens the edge is still on screen just before
 * the swap, and they vanish at the hold); hold -> none (the cloth fills the screen); out -> left behind the
 * trailing edge, thinning (frames 5..11) and fading to nothing by the end, so nothing pops when the
 * transition unmounts.
 */
const PUFF_IN_FADE = [0.55, 0.9] as const;
export const puffs = (frame: FlagFrame): Puff[] => {
	if (frame.phase === 'hold') return [];
	const lead = frame.phase === 'in';
	const scale = (PUFF_HEIGHT * frame.height) / SMOKE_BASE_HEIGHT;
	const reach = SMOKE_BASE_HEIGHT * scale;
	return PUFF_V.map((v, i) => {
		const [ex, ey] = clothPoint(frame, lead ? 0 : 1, v);
		// ahead of (left of) the leading edge, behind (right of) the trailing one; alternate rows sit a little
		// further out so the row of puffs is not a straight line
		const out = reach * (0.32 + 0.14 * (i % 2)) * (lead ? -1 : 1);
		const step = lead ? Math.floor(frame.k * 8.99) : 5 + Math.floor(frame.k * 6.99);
		return {
			x: ex + out * Math.cos(frame.rotation),
			y: ey + out * Math.sin(frame.rotation),
			scale: scale * (0.9 + 0.08 * ((i * 7) % 3)),
			frame: Math.min(SMOKE_FRAMES - 1, step + (i % 3 === 1 ? 1 : 0)),
			alpha: lead ? 1 - ease(clamp01((frame.k - PUFF_IN_FADE[0]) / (PUFF_IN_FADE[1] - PUFF_IN_FADE[0]))) : 1 - ease(frame.k),
			rotation: 0.12 * Math.sin(i * 2.1 + frame.t * 3),
			flip: i % 2 === 1,
		};
	});
};
