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

// Round 2 (12-12, design/cels/round2_symbols.py, LOOTKNIGHT_第二輪動態生圖單.md): every symbol has a drawn act of
// 15 drawings (1 and 15 the resting art, 2..14 = hh<code>a01..a13: keys on a02, a04 .. a12, one in-between each) and a
// drawn idle of 12 (1 and 12 the resting art, 2..11 = hh<code>i01..i10). All on the BIG canvas (70 px on the 42 px
// symbol). The act plays on a win and on the feature symbols' landing; the idle plays in the settled board's idle
// window (symbolIdleMotion.ts), small moves (1-3 art px) with the unmoving pixels taken from the resting art.
const nth = (prefix: string, n: number) => Array.from({ length: n }, (_, i) => `${prefix}${String(i + 1).padStart(2, '0')}`);
// the wind-up eases in, the in-betweens pass quickly, the peak (a08, the 5th key) holds; then the settle
const ACT_HOLDS = [3, 5, 2, 5, 2, 4, 2, 12, 3, 5, 2, 5, 3] as const;
// the idle builds up, holds around its middle (i05-i06), settles
export const featuredSymbolWin = (code: string) => code === 'H1' || code === 'H3' || code === 'H5' || /^L[1-4]$/.test(code);
const PREMIUM_HOLDS = [2, 3, 2, 3, 2, 3, 3, 13, 4, 3, 3, 3, 2] as const;
const IDLE_HOLDS = [6, 6, 6, 8, 10, 10, 8, 6, 6, 6] as const;
const CODES = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'S', 'KILL', 'VS'] as const;
export const FRAME_ACTS: Record<string, Spec> = Object.fromEntries(
	CODES.map((code) => [code, { keys: nth(`hh${code}a`, 13), holds: featuredSymbolWin(code) ? PREMIUM_HOLDS : ACT_HOLDS, tailMs: 0, peak: 7, canvas: BIG }]),
);
export const IDLE_ACTS: Record<string, Spec> = Object.fromEntries(
	CODES.map((code) => [code, { keys: nth(`hh${code}i`, 10), holds: IDLE_HOLDS, tailMs: 0, peak: 4, canvas: BIG }]),
);
// Use the authored pose change at touchdown. Turbo skips transition drawings
// while explicitly retaining the signature pose and return to rest.
const STOP_HOLDS = [2, 3, 5, 3, 2] as const;
const STOP_CODES = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'W', 'CAR'];
const STOP_ACTS: Record<string, Spec> = {};
const FAST_STOP_ACTS: Record<string, Spec> = {};
for (const code of STOP_CODES) {
	// 12-18 (使用者：高獎圖很少連線、很難看到演出；停輪沒得分也要演，但要跟得分做出區別＝小動作／大動作):
	// the touchdown plays the FIRST HALF of the big act and back — the sword half drawn out of its stone, the book
	// half open, the flask's cork lifting — then returns to rest; the full act (to its peak and the payoff) stays the
	// win's (SymbolWinAnim). The drawn idles were tried first and move 1-3 px: nobody could see them.
	const big = FRAME_ACTS[code];
	if (big) {
		// 12-19 (「停輪的獎圖動態再大一點慢一點，書本翻頁、藥水塞子打開都要看得清楚」): all the way to the drawing
		// before the win's payoff (the book lies open, the cork is up, the sword is out), ~12 fps on the way, held
		// half a second, then back; SymbolArt grows the drawing a little towards that pose. The win still goes on
		// to the payoff drawing (the glyph, the coin burst) and its own flash.
		const top = Math.max(2, big.peak - 1);
		const up = Array.from({ length: top + 1 }, (_, i) => i);
		const path = [...up, ...up.slice(0, -1).reverse()];
		STOP_ACTS[code] = {
			...big,
			keys: path.map((i) => big.keys[i]),
			holds: path.map((i, n) => (n === top ? 30 : n < top ? (n === 0 ? 4 : 5) : 4)),
			peak: top,
		};
		const fast = path.filter((i, n) => n % 2 === 0 || n === top);
		FAST_STOP_ACTS[code] = { ...big, keys: fast.map((i) => big.keys[i]), holds: fast.map((i, n) => (fast[n] === top && n === fast.indexOf(top) ? 14 : 3)), peak: fast.indexOf(top) };
		continue;
	}
	const source = FRAME_ACTS[code];
	if (source) {
		const indices = source.keys.map((_, index) => index).filter((index) => index % 2 === 0 || index === source.peak);
		STOP_ACTS[code] = { ...source, holds: source.holds.map((hold) => Math.max(2, Math.round(hold * 0.55))) };
		FAST_STOP_ACTS[code] = {
			...source,
			keys: indices.map((index) => source.keys[index]),
			holds: indices.map((index) => index === source.peak ? 5 : 2),
			peak: indices.indexOf(source.peak),
		};
	} else {
		STOP_ACTS[code] = {
			keys: nth(`hh${code}l`, 5), holds: STOP_HOLDS, tailMs: 0, peak: 2,
			canvas: code === 'CAR' ? { sx: 70 / 56, sy: 70 / 56, ax: 0.5, ay: 0.5 } : BIG,
		};
	}
}
export type ActKind = 'act' | 'idle' | 'stop' | 'stopFast';
const specOf = (name: string, kind: ActKind = 'act') =>
	(kind === 'stopFast' ? FAST_STOP_ACTS : kind === 'stop' ? STOP_ACTS : kind === 'idle' ? IDLE_ACTS : FRAME_ACTS)[name];

export const hasStopAct = (name: string) => Boolean(STOP_ACTS[name]);
export const stopActKind = (name: string, turbo: boolean) => turbo && FAST_STOP_ACTS[name] ? 'stopFast' : 'stop';
export const stopActSpeed = (turbo: boolean) => turbo ? 1.4 : 1;

const sum = (a: readonly number[], n = a.length) => a.slice(0, n).reduce((x, y) => x + y, 0);

/** ms the drawings themselves take */
export const frameActDrawMs = (name: string, kind: ActKind = 'act') => {
	const spec = specOf(name, kind);
	return spec ? sum(spec.holds) * FRAME_MS : 0;
};
/** ms of the whole act, loose parts included */
export const frameActMs = (name: string, kind: ActKind = 'act') =>
	specOf(name, kind) ? frameActDrawMs(name, kind) + specOf(name, kind).tailMs : 0;
/** ms into the act at which the peak drawing comes up */
export const frameActPeakMs = (name: string, kind: ActKind = 'act') => {
	const spec = specOf(name, kind);
	return spec ? sum(spec.holds, spec.peak) * FRAME_MS : 0;
};
/** exponential fall-off after the peak, 0 before it: the shape of the code-side pop */
export const frameActHit = (name: string, ms: number, decayMs = 117, kind: ActKind = 'act') => {
	const since = ms - frameActPeakMs(name, kind);
	return ms >= 0 && since >= 0 ? Math.exp(-since / decayMs) : 0;
};

export type FrameActPart = { key: string; x: number; y: number; w: number; h: number; ax: number; ay: number; rotation: number };
export type FrameActState = { key: string; parts: FrameActPart[]; canvas: FrameCanvas };

/**
 * What to draw `ms` into a symbol's frame act, or null when the flat art should be drawn
 * (no act for this symbol, before it, after it).
 */
export const frameActAt = (name: string, ms: number, kind: ActKind = 'act'): FrameActState | null => {
	const spec = specOf(name, kind);
	if (!spec || !(ms >= 0)) return null;
	const total = frameActMs(name, kind);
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

const activeStopActs = new Set<Promise<void>>();
export const beginStopAct = () => {
	let complete!: () => void;
	const done = new Promise<void>((resolve) => { complete = resolve; });
	activeStopActs.add(done);
	return () => {
		activeStopActs.delete(done);
		complete();
	};
};
export const waitForStopActs = async () => {
	if (!activeStopActs.size || document.hidden) return;
	await new Promise<void>((resolve) => {
		const resume = () => {
			document.removeEventListener('visibilitychange', onVisibility);
			resolve();
		};
		const onVisibility = () => {
			if (document.hidden) resume();
		};
		document.addEventListener('visibilitychange', onVisibility);
		void Promise.all(activeStopActs).then(resume);
	});
};

// ── landing acts must finish under autoplay / Space-hold (2026-11-20, from Pickle Panic) ──────────────────────
// Logged on front v14 with Space held: the next round starts the moment the last one ends and its reels blur at
// once (no wind-up), which drops a landing act (SymbolSprite) after 0.1-0.4 s: 3 Scatters, 2 Wilds and a FIRE in
// three rounds. SymbolSprite reports each landing act here; actor.ts onNewGameStart waits `landActsRemainingMs()`
// (at most one act) when the round was not started by a press. Free spins needed nothing: over a whole logged
// bonus every Scatter, FIRE and Wild landing act played to its last drawing.
let busyUntil = 0;
/** 12-19 only these landings hold up what comes next; the H/L landing moves (now ~1.3 s) play on under it */
const BLOCKING_LANDINGS = new Set(['S', 'VS', 'KILL', 'W', 'CAR']);
export const noteLandAct = (name: string, now = performance.now(), kind: ActKind = 'act') => {
	if (specOf(name, kind) && BLOCKING_LANDINGS.has(name)) busyUntil = Math.max(busyUntil, now + frameActMs(name, kind));
};
/** ms until every landing act reported so far has shown its last drawing (0 when none is running) */
export const landActsRemainingMs = (now = performance.now()) => Math.max(0, Math.ceil(busyUntil - now));
