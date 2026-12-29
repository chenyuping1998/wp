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
 */
export type FrameCanvas = { sx: number; sy: number; ax: number; ay: number };
const WIDE: FrameCanvas = { sx: 512 / 384, sy: 512 / 384, ax: 0.5, ay: 0.5 };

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

// 12-11 core redraw: all twelve acts redrawn on the new symbols (art 2026-12-11-core-batch, tools/acts.py,
// letter_acts.py, export_frames.py), every one inside the WIDE 512 canvas.
// Hairpin Heat (brief 1124F): eight symbols, six drawings each (symbolFrames/<code>_f2..f7.webp, registered in
// assetsBounty.ts as hh<code>f2..f7). One timing for all eight — the one in the preview Stone approved on 11-24:
// 38 frames at 60 fps = 633 ms, the peak drawing (5th of 8) up at 233 ms and held 200 ms.
const HOLDS = [5, 4, 5, 12, 6, 6] as const;
const act = (code: string, canvas: FrameCanvas): Spec => ({ keys: six(`hh${code}`), holds: HOLDS, tailMs: 0, peak: 3, canvas });
export const FRAME_ACTS: Record<string, Spec> = {
	H1: act('H1', WIDE), // leather helmet: the goggles snap down, the ear flaps fling out
	H2: act('H2', WIDE), // steering wheel: yanked left, then slammed right
	H3: act('H3', WIDE), // stopwatch: the crown is pressed, the case jumps, the hand sweeps round (30 px below the square)
	H4: act('H4', WIDE), // jerry can (12-11): it tips, the cap swings off on its chain, fuel splashes from the spout
	H5: act('H5', WIDE), // spark plug (12-11): it kicks up and a big jagged spark fires from its tip
	S: act('S', WIDE), // trophy: lifted high (43 px above the square) and rocked side to side
	VS: act('VS', WIDE), // WHEEL TO WHEEL badge: the red car and the blue car lunge forward in turn
	KILL: act('KILL', WIDE), // EXTRA LAP chequered flag: whipped hard to the right
};

/**
 * 12-03 review ("The line and symbol win animations lack polish"): the four low letters, the commonest win (a K
 * three-of-a-kind about every 3 spins), had no move of their own. Each gets a drawn WIN act (A bounces on its
 * springs, K leans back and lunges, Q rolls and whips its tail, J hops and swings its hook; art
 * new-games/hairpin-heat/art/2026-12-03-review-fix). Win only: idle and landing stay code motion (the lows recede).
 */
// 12-14 (house-rules C7, Stone「小圖騰可以不用那麼動那麼醒目」): bare letters, no pit board
// (art new-games/hairpin-heat/art/2026-12-14-board-simplify, tools/bare_letters.py). Drawing 4 — the letter flung
// out past its board at its biggest — is dropped: drawing 3 is held in its slot, so the timing table is unchanged.
const lowAct = (code: string): Spec => ({ ...act(code, WIDE), keys: [2, 3, 3, 5, 6, 7].map((n) => `hh${code}f${n}`) });
export const WIN_ONLY_ACTS: Record<string, Spec> = {
	L1: lowAct('L1'),
	L2: lowAct('L2'),
	L3: lowAct('L3'),
	L4: lowAct('L4'),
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

/**
 * What to draw `ms` into a symbol's frame act, or null when the flat art should be drawn
 * (no act for this symbol, before it, after it).
 */
export const frameActAt = (name: string, ms: number, win = false): FrameActState | null => {
	const spec = FRAME_ACTS[name] ?? (win ? WIN_ONLY_ACTS[name] : undefined);
	if (!spec || !(ms >= 0)) return null;
	const total = sum(spec.holds) * FRAME_MS + spec.tailMs;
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
