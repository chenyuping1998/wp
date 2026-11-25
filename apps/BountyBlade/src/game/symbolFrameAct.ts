/**
 * Hand-drawn frame acts: a symbol whose DRAWING changes, not just its transform.
 *
 * Everything in symbolIdleMotion.ts / symbolWinMotion.ts moves a symbol as one picture — it can lean,
 * hop and squash, but the oni mask cannot open its mouth and the bounty poster's paper cannot lift.
 * A frame act swaps the art through six extra drawings (2..7 of eight; 1 and 8 are the resting art
 * itself, so the act starts and ends on the picture the reel shows) on a fixed timing table.
 *
 * Used for one-shot beats only: the settled-board signature act, a win, the scatter's landing. Never
 * for a loop — redrawn frames differ by a hair in every line, and a slow loop shows that as boiling.
 *
 * Art and method: new-games/bounty-blade/art/2026-11-19-symbol-frames/ (README.md);
 * wp/.claude/skills/game-reskin/references/frame-animation.md.
 */
import { H1_TASSELS } from './symbolFrameData.ts'; // .ts: the node gates load this file directly

/**
 * How a frame's canvas sits on the flat symbol sprite (384 px square): its size as a multiple of the sprite's,
 * and the anchor that puts the sprite's centre where it belongs.
 *   TALL  384 x 448: the symbol canvas plus 64 px below it (the oni mask's jaw drops)
 *   WIDE  512 x 512: 64 px of room on every side (a hat lifts, rice balls hop, a blade swings)
 */
export type FrameCanvas = { sx: number; sy: number; ax: number; ay: number };
const TALL: FrameCanvas = { sx: 1, sy: 448 / 384, ax: 0.5, ay: 192 / 448 };
const WIDE: FrameCanvas = { sx: 512 / 384, sy: 512 / 384, ax: 0.5, ay: 0.5 };

const FRAME_MS = 1000 / 60;
const TAU = Math.PI * 2;

type Spec = {
	/** drawings 2..7 */
	keys: readonly string[];
	/** how many 60 fps frames each drawing is held: slow in, fast through, hold the peak */
	holds: readonly number[];
	/** the resting art without its loose parts, shown after the drawings while the parts settle */
	base?: string;
	/** ms the loose parts keep swinging after the last drawing */
	tailMs: number;
	/** index into `holds` of the peak drawing: the code-side pop starts when it comes up */
	peak: number;
	canvas: FrameCanvas;
};
const six = (prefix: string) => [2, 3, 4, 5, 6, 7].map((n) => `${prefix}f${n}`);

export const FRAME_ACTS: Record<string, Spec> = {
	// oni mask: clenches, roars, settles. Its two tassels are separate sprites swung by code.
	H1: {
		keys: ['bbH1f2', 'bbH1f3', 'bbH1f4', 'bbH1f5', 'bbH1f6', 'bbH1f7'],
		holds: [7, 3, 3, 16, 6, 5],
		base: 'bbH1Base',
		tailMs: 1030,
		peak: 3,
		canvas: TALL,
	},
	// bounty poster: a gust lifts the sheet off the starburst, it billows and snaps back
	S: {
		keys: ['bbSf2', 'bbSf3', 'bbSf4', 'bbSf5', 'bbSf6', 'bbSf7'],
		holds: [5, 5, 9, 6, 7, 7],
		tailMs: 0,
		peak: 2,
		canvas: TALL,
	},
	// ── round 2 (2026-11-19): the other premiums and feature symbols. The peak is always drawing 5. ──
	// straw hat: tipped up from the front, shows its inside, drops back
	H2: { keys: six('bbH2'), holds: [5, 4, 4, 12, 6, 6], tailMs: 0, peak: 3, canvas: WIDE },
	// sake flask: tips by itself, pours into the cup, stands back up
	H3: { keys: six('bbH3'), holds: [5, 5, 6, 14, 7, 7], tailMs: 0, peak: 3, canvas: WIDE },
	// rice balls: hop one after the other and wobble back
	H4: { keys: six('bbH4'), holds: [5, 4, 5, 8, 5, 6], tailMs: 0, peak: 3, canvas: WIDE },
	// koban: the bundle fans open and snaps shut
	H5: { keys: six('bbH5'), holds: [5, 4, 5, 12, 6, 5], tailMs: 0, peak: 3, canvas: WIDE },
	// VOLLEY: she snaps her three kunai up into a fan beside her face
	FIRE: { keys: six('bbFIRE'), holds: [5, 4, 4, 14, 7, 6], tailMs: 0, peak: 3, canvas: WIDE },
	// DUEL: the two men thrust their faces at each other across the bolt
	VS: { keys: six('bbVS'), holds: [6, 4, 4, 14, 7, 6], tailMs: 0, peak: 3, canvas: WIDE },
	// SLASH: one rising cut along the crescent, back to guard (slow wind-up, fast cut)
	KILL: { keys: six('bbKILL'), holds: [8, 5, 3, 10, 6, 7], tailMs: 0, peak: 3, canvas: WIDE },
	// ── round 3: WILD. The whole sign is struck and swings (rope bows, splinters, the kunai's cloth tail whips). The
	// drawings were made with a blank panel; the lettering was laid back on each one at the plaque's own tilt
	// (new-games/bounty-blade/art/2026-11-19-symbol-frames/round3-wild/process.py). The peak is drawing 4, the far swing.
	W: { keys: six('bbW'), holds: [5, 3, 9, 6, 7, 7], tailMs: 0, peak: 2, canvas: WIDE },
};

const sum = (a: readonly number[], n = a.length) => a.slice(0, n).reduce((x, y) => x + y, 0);

/** ms the drawings themselves take */
export const frameActDrawMs = (name: string) => (FRAME_ACTS[name] ? sum(FRAME_ACTS[name].holds) * FRAME_MS : 0);
/** ms of the whole act, loose parts included */
export const frameActMs = (name: string) => (FRAME_ACTS[name] ? frameActDrawMs(name) + FRAME_ACTS[name].tailMs : 0);
/** ms into the act at which the peak drawing comes up */
export const frameActPeakMs = (name: string) =>
	FRAME_ACTS[name] ? sum(FRAME_ACTS[name].holds, FRAME_ACTS[name].peak) * FRAME_MS : 0;
/** exponential fall-off after the peak, 0 before it: the shape of the code-side pop */
export const frameActHit = (name: string, ms: number, decayMs = 117) => {
	const since = ms - frameActPeakMs(name);
	return ms >= 0 && since >= 0 ? Math.exp(-since / decayMs) : 0;
};

export type FrameActPart = { key: string; x: number; y: number; w: number; h: number; ax: number; ay: number; rotation: number };
export type FrameActState = { key: string; parts: FrameActPart[]; canvas: FrameCanvas };

// The tassels hang from the ear holes and are thrown outward when the jaw drops: a damped pendulum,
// eased to exactly zero at the end of the act so the swap back to the flat art cannot be seen.
const TASSEL = { amplitude: (30 * Math.PI) / 180, decay: 2.4, hz: 1.45, easeOutMs: 260 };
const tasselSwing = (ms: number, startMs: number, totalMs: number) => {
	const tau = (ms - startMs) / 1000;
	if (tau <= 0) return 0;
	const settle = Math.min(1, Math.max(0, (totalMs - ms) / TASSEL.easeOutMs));
	return TASSEL.amplitude * Math.exp(-TASSEL.decay * tau) * Math.sin(TAU * TASSEL.hz * tau) * settle;
};

/**
 * What to draw `ms` into a symbol's frame act, or null when the flat art should be drawn
 * (no act for this symbol, before it, after it).
 */
export const frameActAt = (name: string, ms: number): FrameActState | null => {
	const spec = FRAME_ACTS[name];
	if (!spec || !(ms >= 0)) return null;
	const total = frameActMs(name);
	if (ms >= total) return null;
	let f = Math.floor(ms / FRAME_MS + 1e-6);
	let key: string | undefined;
	for (let i = 0; i < spec.holds.length; i++) {
		if (f < spec.holds[i]) {
			key = spec.keys[i];
			break;
		}
		f -= spec.holds[i];
	}
	key ??= spec.base;
	if (!key) return null;
	const parts: FrameActPart[] = [];
	if (name === 'H1') {
		// outward = the left tassel turns clockwise, the right one counter-clockwise
		const swing = tasselSwing(ms, sum(spec.holds, spec.peak - 1) * FRAME_MS, total);
		parts.push({ key: 'bbH1TasselL', ...H1_TASSELS.L, rotation: swing });
		parts.push({ key: 'bbH1TasselR', ...H1_TASSELS.R, rotation: -swing });
	}
	return { key, parts, canvas: spec.canvas };
};

// ── landing acts must finish under autoplay / Space-hold (2026-11-20, from Pickle Panic) ──────────────────────
// Logged on front v14 with Space held: the next round starts the moment the last one ends and its reels blur at
// once (no wind-up), which drops a landing act (SymbolSprite) after 0.1-0.4 s: 3 Scatters, 2 Wilds and a FIRE in
// three rounds. SymbolSprite reports each landing act here; actor.ts onNewGameStart waits `landActsRemainingMs()`
// (at most one act) when the round was not started by a press. Free spins needed nothing: over a whole logged
// bonus every Scatter, FIRE and Wild landing act played to its last drawing.
let busyUntil = 0;
export const noteLandAct = (name: string, now = performance.now()) => {
	if (FRAME_ACTS[name]) busyUntil = Math.max(busyUntil, now + frameActMs(name));
};
/** ms until every landing act reported so far has shown its last drawing (0 when none is running) */
export const landActsRemainingMs = (now = performance.now()) => Math.max(0, Math.ceil(busyUntil - now));
