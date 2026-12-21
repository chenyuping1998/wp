/**
 * Hand-drawn frame acts: a symbol whose DRAWING changes, not just its transform.
 *
 * Everything in symbolIdleMotion.ts / symbolWinMotion.ts moves a symbol as one picture — it can lean,
 * hop and squash, but the oil can's lid cannot pop off and the helmet's goggles cannot snap down.
 * A frame act swaps the art through six extra drawings (2..7 of eight; 1 and 8 are the resting art
 * itself, so the act starts and ends on the picture the reel shows) on a fixed timing table.
 *
 * Used for one-shot beats only: the settled-board signature act, a win, a feature symbol's landing. Never
 * for a loop — redrawn frames differ by a hair in every line, and a slow loop shows that as boiling.
 *
 * Art and method: new-games/hairpin-heat/art/2026-11-23-symbol-frames/ (README.md, export_game_frames.py,
 * work/export_report.json); wp/.claude/skills/game-reskin/references/frame-animation.md.
 */

/**
 * How a frame's canvas sits on the flat symbol sprite (384 px square): its size as a multiple of the sprite's,
 * and the anchor that puts the sprite's centre where it belongs.
 *   WIDE  512 x 512: 64 px of room on every side (goggles, a wheel yanked, a flag whipped)
 *   BIG   640 x 640: 128 px on every side (H4's lid flies 117 px above the symbol square, H5's sparks 64 px below)
 */
export type FrameCanvas = { sx: number; sy: number; ax: number; ay: number };
const WIDE: FrameCanvas = { sx: 512 / 384, sy: 512 / 384, ax: 0.5, ay: 0.5 };
const BIG: FrameCanvas = { sx: 640 / 384, sy: 640 / 384, ax: 0.5, ay: 0.5 };

const FRAME_MS = 1000 / 60;

type Spec = {
	/** drawings 2..7 */
	keys: readonly string[];
	/** how many 60 fps frames each drawing is held: slow in, fast through, hold the peak */
	holds: readonly number[];
	/** the resting art without its loose parts, shown after the drawings while the parts settle (none here) */
	base?: string;
	/** ms the loose parts keep swinging after the last drawing */
	tailMs: number;
	/** index into `holds` of the peak drawing: the code-side pop starts when it comes up */
	peak: number;
	canvas: FrameCanvas;
};
const six = (prefix: string) => [2, 3, 4, 5, 6, 7].map((n) => `${prefix}f${n}`);

// Hairpin Heat (brief 1124F): eight symbols, six drawings each (symbolFrames/<code>_f2..f7.webp, registered in
// assetsBounty.ts as hh<code>f2..f7). One timing for all eight — the one in the preview Stone approved on 11-24:
// 38 frames at 60 fps = 633 ms, the peak drawing (5th of 8) up at 233 ms and held 200 ms.
const HOLDS = [5, 4, 5, 12, 6, 6] as const;
const C54: FrameCanvas = { sx: 54 / 42, sy: 54 / 42, ax: 0.5, ay: 0.5 };
const C70: FrameCanvas = { sx: 70 / 42, sy: 70 / 42, ax: 0.5, ay: 0.5 };
const idleKeys = (code: string) => Array.from({ length: 12 }, (_, i) => `hsIdle${code}f${i + 1}`);
const thirteen = (prefix: string) => Array.from({ length: 13 }, (_, i) => `${prefix}f${i + 2}`);
export const FRAME_ACTS: Record<string, Spec> = {
	// Hero Squad 12-11 (design/cels/build_hero_cels.py, keys only until the in-betweens): frames drawn on their own
	// pixel canvas around the 42 px symbol — H1 78 px (the crown flies off its cushion), L1 56 px; HERO 56 = its symbol
	// 12-11 in-betweens in: 15 drawings (2..14 drawn, 1 and 15 = the flat art), holds from the animation brief §6
	H1: { keys: thirteen('hhH1'), holds: [3, 3, 2, 2, 3, 3, 4, 14, 4, 3, 3, 3, 4], tailMs: 0, peak: 7, canvas: { sx: 78 / 42, sy: 78 / 42, ax: 0.5, ay: 0.5 } }, // gold crown: lifted off the cushion, turned, dropped back; peak = drawing 9, crown highest
	L1: { keys: thirteen('hsL1'), holds: [3, 2, 2, 2, 3, 3, 4, 10, 4, 3, 3, 3, 4], tailMs: 0, peak: 7, canvas: { sx: 56 / 42, sy: 56 / 42, ax: 0.5, ay: 0.5 } }, // fire rune: the carving lights from the bottom; peak = drawing 9, rune brightest
	// HERO lands edge-on and turns to face the player: 11 drawings (K1..K6 with in-betweens), 12 = the resting badge;
	// slow at the edge-on start, held as it faces front; peak = K5 (drawing 9), the shout
	HERO: { keys: Array.from({ length: 11 }, (_, i) => `hsHEROf${i + 1}`), holds: [2, 2, 2, 3, 3, 3, 3, 4, 8, 6, 6], tailMs: 0, peak: 8, canvas: { sx: 1, sy: 1, ax: 0.5, ay: 0.5 } },
	// 12-11 idles with motion (proposals cels/inbetween/<code>-idle-motion): 12 drawings on the resting art plus a
	// 6 px margin; drawing 1 = the flat art. Played by the settled board's idle window (SymbolSprite), never on a win.
	// Anticipation held, the move quick, the top held, the settle slow (動態節制: then 3-5 s of stillness)
	H1_idle: { keys: idleKeys('H1'), holds: [8, 5, 3, 3, 6, 3, 3, 4, 4, 6, 8, 8], tailMs: 0, peak: 4, canvas: { sx: 54 / 42, sy: 54 / 42, ax: 0.5, ay: 0.5 } }, // crown hops off the cushion, gems glint in turn
	L1_idle: { keys: idleKeys('L1'), holds: [8, 5, 3, 4, 5, 6, 4, 4, 4, 6, 8, 8], tailMs: 0, peak: 5, canvas: { sx: 54 / 42, sy: 54 / 42, ax: 0.5, ay: 0.5 } }, // stone crouches, lifts, the flame rune lights and fades
	// 12-11 second delivery: the badge win (15 drawings, f2..f14 on 64 px; the picked hero's, or the crest's in free
	// games: heroBadgeKey maps hsHEROwinf<n>), and the crest turning to its owner (11 drawings + the owner's badge)
	HERO_win: { keys: thirteen('hsHEROwin'), holds: [3, 2, 2, 3, 3, 3, 3, 12, 4, 3, 3, 3, 4], tailMs: 0, peak: 7, canvas: { sx: 64 / 56, sy: 64 / 56, ax: 0.5, ay: 0.5 } },
	HERO_flip: { keys: [...Array.from({ length: 11 }, (_, i) => `hsHEROflipf${i + 1}`), 'hhCarRest'], holds: [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 4], tailMs: 0, peak: 10, canvas: { sx: 1, sy: 1, ax: 0.5, ay: 0.5 } },
	HERO_idle: { keys: idleKeys('HERO'), holds: [8, 5, 4, 4, 5, 4, 4, 6, 6, 10, 8, 8], tailMs: 0, peak: 9, canvas: { sx: 68 / 56, sy: 68 / 56, ax: 0.5, ay: 0.5 } }, // badge bobs, plume swings, blink, smile
	// batch 3 idles (12-11, drawn on each symbol's resting art, 54 px canvas); the HERO badge idle above maps to
	// the picked hero's own drawings in SymbolArt (heroBadgeKey)
	H2_idle: { keys: idleKeys('H2'), holds: [8, 5, 3, 3, 5, 4, 4, 4, 4, 6, 8, 8], tailMs: 0, peak: 7, canvas: C54 }, // egg rocks, hops, a crack glints
	H3_idle: { keys: idleKeys('H3'), holds: [8, 5, 4, 4, 5, 8, 5, 4, 4, 6, 8, 8], tailMs: 0, peak: 5, canvas: C54 }, // mist swirls into a spiral, a glint in the glass
	H4_idle: { keys: idleKeys('H4'), holds: [8, 5, 3, 3, 5, 4, 4, 5, 4, 6, 8, 8], tailMs: 0, peak: 4, canvas: C54 }, // scroll rolls a little, the ribbon flicks
	H5_idle: { keys: idleKeys('H5'), holds: [8, 5, 4, 4, 5, 4, 4, 5, 4, 6, 8, 8], tailMs: 0, peak: 2, canvas: C54 }, // lantern sways on its ring, the flame leans
	S_idle: { keys: idleKeys('S'), holds: [8, 5, 4, 4, 5, 8, 5, 4, 4, 6, 8, 8], tailMs: 0, peak: 5, canvas: C54 }, // the orb swells, the arch runes light round
	L2_idle: { keys: idleKeys('L2'), holds: [8, 5, 3, 3, 5, 6, 4, 4, 4, 6, 8, 8], tailMs: 0, peak: 5, canvas: C54 }, // ice stone hops and tilts, the snowflake lights
	L3_idle: { keys: idleKeys('L3'), holds: [8, 5, 3, 3, 5, 6, 4, 4, 4, 6, 8, 8], tailMs: 0, peak: 4, canvas: C54 }, // leaf stone hops, the leaf lights
	L4_idle: { keys: idleKeys('L4'), holds: [8, 5, 3, 3, 5, 6, 4, 4, 4, 6, 8, 8], tailMs: 0, peak: 5, canvas: C54 }, // amber stone hops, the bolt lights
	// batch 3 (12-11): 15 drawings each, holds and peaks from the animation brief §6, on the 70 px pixel canvas
	H2: { keys: thirteen('hsH2'), holds: [3, 2, 2, 2, 2, 3, 3, 14, 4, 3, 3, 3, 4], tailMs: 0, peak: 7, canvas: C70 }, // dragon egg: rocks, cracks, the eye looks out and blinks (peak = drawing 9)
	H3: { keys: thirteen('hsH3'), holds: [3, 2, 2, 3, 3, 3, 3, 3, 12, 4, 3, 3, 4], tailMs: 0, peak: 8, canvas: C70 }, // crystal ball: the mist spirals, a flame rises in it (peak = drawing 10)
	H4: { keys: thirteen('hsH4'), holds: [3, 3, 2, 2, 3, 3, 4, 12, 4, 3, 3, 3, 4], tailMs: 0, peak: 7, canvas: C70 }, // treasure map: unrolls, the red X lights (peak = drawing 9)
	H5: { keys: thirteen('hsH5'), holds: [3, 2, 2, 2, 3, 3, 3, 12, 4, 3, 3, 3, 4], tailMs: 0, peak: 7, canvas: C70 }, // lantern: the door opens, the flame flares (peak = drawing 9)
	S: { keys: thirteen('hsS'), holds: [3, 3, 3, 3, 3, 4, 4, 12, 5, 4, 4, 4, 4], tailMs: 0, peak: 7, canvas: C70 }, // portal stone: runes light round the arch, the orb swells (peak = drawing 9)
	L2: { keys: thirteen('hsL2'), holds: [3, 2, 2, 2, 3, 3, 4, 10, 4, 3, 3, 3, 4], tailMs: 0, peak: 7, canvas: C70 }, // ice rune
	L3: { keys: thirteen('hsL3'), holds: [3, 2, 2, 2, 3, 3, 4, 10, 4, 3, 3, 3, 4], tailMs: 0, peak: 7, canvas: C70 }, // leaf rune
	L4: { keys: thirteen('hsL4'), holds: [3, 2, 2, 2, 3, 3, 4, 10, 4, 3, 3, 3, 4], tailMs: 0, peak: 7, canvas: C70 }, // lightning rune
};

// ── 12-18 KO Arcade batch 3 (design/cels/build_ko_batch3_cels.py): every symbol's own signature act (15 drawings on
// a 56 px canvas, 1 and 15 = the flat art, f2..f14 drawn) and idle (12 drawings on 58 px, drawn on the resting art).
// They replace Hero Squad's keys above; holds keep the brief's §6 shape (slow in, the peak held, slow settle).
const C56: FrameCanvas = { sx: 56 / 42, sy: 56 / 42, ax: 0.5, ay: 0.5 };
const C58: FrameCanvas = { sx: 58 / 42, sy: 58 / 42, ax: 0.5, ay: 0.5 };
const koAct = (code: string) => Array.from({ length: 13 }, (_, i) => `ko${code}f${i + 2}`);
const koIdle = (code: string) => Array.from({ length: 12 }, (_, i) => `koIdle${code}f${i + 1}`);
const KO_ACT: Record<string, { holds: number[]; peak: number; idle: number[]; idlePeak: number }> = {
	// belt springs up, the gem turns and flashes (peak = drawing 9, gem flash)
	H1: { holds: [3, 3, 2, 2, 3, 3, 4, 14, 4, 3, 3, 3, 4], peak: 7, idle: [8, 5, 3, 3, 6, 3, 3, 4, 4, 6, 8, 8], idlePeak: 4 },
	// trophy jumps, streamers burst from the cup (peak = drawing 7, the burst)
	H2: { holds: [3, 2, 2, 2, 3, 12, 4, 4, 3, 3, 3, 3, 4], peak: 5, idle: [8, 5, 3, 3, 6, 3, 3, 4, 4, 6, 8, 8], idlePeak: 4 },
	// gloves wind back and bump, impact strokes (peak = drawing 9, the bump)
	H3: { holds: [3, 3, 3, 2, 2, 2, 2, 12, 4, 3, 3, 3, 4], peak: 7, idle: [8, 5, 4, 4, 5, 4, 6, 4, 6, 4, 8, 8], idlePeak: 8 },
	// the poster corner peels up and slaps back (peak = drawing 7, peeled the most)
	H4: { holds: [3, 3, 3, 3, 3, 10, 4, 4, 3, 3, 3, 3, 4], peak: 5, idle: [8, 5, 4, 4, 5, 4, 4, 5, 4, 6, 8, 8], idlePeak: 2 },
	// ring-pull snaps, the fizz bursts out (peak = drawing 7)
	H5: { holds: [3, 2, 3, 2, 2, 12, 4, 4, 3, 3, 3, 3, 4], peak: 5, idle: [8, 5, 4, 4, 5, 6, 3, 4, 4, 6, 8, 8], idlePeak: 7 },
	// buttons: pressed down, spring back lit (peak = drawing 9, lit)
	L1: { holds: [3, 2, 2, 2, 3, 3, 3, 10, 4, 3, 3, 3, 4], peak: 7, idle: [8, 5, 5, 8, 5, 5, 6, 4, 4, 6, 8, 8], idlePeak: 3 },
	L2: { holds: [3, 2, 2, 2, 3, 3, 3, 10, 4, 3, 3, 3, 4], peak: 7, idle: [8, 5, 5, 8, 5, 5, 6, 4, 4, 6, 8, 8], idlePeak: 3 },
	L3: { holds: [3, 2, 2, 2, 3, 3, 3, 10, 4, 3, 3, 3, 4], peak: 7, idle: [8, 5, 5, 8, 5, 5, 6, 4, 4, 6, 8, 8], idlePeak: 3 },
	L4: { holds: [3, 2, 2, 2, 3, 3, 3, 10, 4, 3, 3, 3, 4], peak: 7, idle: [8, 5, 5, 8, 5, 5, 6, 4, 4, 6, 8, 8], idlePeak: 3 },
	// the bell is struck twice (peak = drawing 5, first strike)
	S: { holds: [3, 3, 8, 3, 3, 3, 3, 8, 4, 4, 4, 4, 4], peak: 2, idle: [8, 5, 4, 4, 6, 3, 3, 4, 4, 6, 8, 8], idlePeak: 4 },
};
for (const [code, a] of Object.entries(KO_ACT)) {
	FRAME_ACTS[code] = { keys: koAct(code), holds: a.holds, tailMs: 0, peak: a.peak, canvas: C56 };
	FRAME_ACTS[`${code}_idle`] = { keys: koIdle(code), holds: a.idle, tailMs: 0, peak: a.idlePeak, canvas: C58 };
}

const sum = (a: readonly number[], n = a.length) => a.slice(0, n).reduce((x, y) => x + y, 0);

const ORDINARY_SYMBOLS = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4'];
for (const name of ORDINARY_SYMBOLS) {
	const source = FRAME_ACTS[name];
	const fast = source.keys.map((_, i) => i).filter((i) => i % 2 === 0 || i === source.peak);
	FRAME_ACTS[`${name}_land`] = { ...source, holds: source.holds.map((hold) => Math.max(2, Math.round(hold * 0.55))) };
	FRAME_ACTS[`${name}_land_fast`] = {
		...source,
		keys: fast.map((i) => source.keys[i]),
		holds: fast.map((i) => i === source.peak ? 4 : 2),
		peak: fast.indexOf(source.peak),
	};
}

export const landingFrameAct = (name: string, turbo: boolean) => {
	const short = `${name}_land${turbo ? '_fast' : ''}`;
	return FRAME_ACTS[short] ? short : name;
};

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
	// no loose parts in this game (the engine keeps the slot: Bounty Blade's mask swung its tassels here)
	const parts: FrameActPart[] = [];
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
