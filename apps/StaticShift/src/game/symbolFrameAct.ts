/**
 * Hand-drawn frame acts (house rule C1b, 2026-11-19): the symbol's DRAWING changes, not just its transform.
 *
 * Everything in symbolIdleMotion.ts / radioSymbolMotion.ts moves one picture: the DJ can nod and the head can
 * turn a little inside the mesh, but he cannot open his mouth and laugh. A frame act swaps the card's SUBJECT
 * layer (symbolLayers.ts `sub`) through six extra drawings, 2..7 of eight; 1 and 8 are the resting subject
 * itself, so the act starts and ends on the picture the reel shows. Ground, window mask and frame overlay
 * never change. Every drawing has exactly the resting layer's 512 px geometry
 * (design/圖騰逐格_20261119/export_game_frames.py, proof in work/export/export_report.json).
 *
 * Played one-shot only: the settled-board signature act, the start of a win on the symbol, and W / S / P
 * landing. Never as a loop: redrawn frames differ by a hair in every line, and a slow loop shows that as boiling.
 *
 * Method: wp/.claude/skills/game-reskin/references/frame-animation.md (圖騰也可以用); first shipped in
 * Bounty Blade (wp-bounty/apps/BountyBlade/src/game/symbolFrameAct.ts).
 */

const FRAME_MS = 1000 / 60;

type Spec = {
	/** asset keys of drawings 2..7 (assets.ts) */
	keys: readonly string[];
	/** how many 60 fps frames each drawing is held: slow in, fast through, hold the peak */
	holds: readonly number[];
	/** index into `holds` of the peak drawing: the code-side pop starts when it comes up */
	peak: number;
	/** size of that pop, as extra scale on the subject (it stays inside the card's window mask) */
	pop: number;
};

const HOLDS = [5, 4, 5, 12, 6, 6] as const;
// Winning is a separate performance from an idle glance. Keep all six drawings,
// with a readable character-specific accent and a full recovery to the reel art.
export const WIN_ACT_HOLDS: Record<string, readonly number[]> = {
 H1: [5, 4, 6, 17, 8, 8],
 H2: [8, 7, 7, 19, 7, 8],
 H3: [4, 3, 5, 18, 8, 10],
 H4: [9, 7, 8, 18, 9, 8],
 W: [5, 5, 6, 21, 8, 9],
 S: [7, 5, 6, 17, 9, 8],
 P: [5, 4, 5, 16, 7, 9],
 // the lows (2026-12-06): a win-only act, no idle drawings (their IDLE_SPECS stay code moves)
 L1: [5, 4, 5, 14, 7, 7],
 L2: [5, 4, 5, 14, 7, 7],
 L3: [5, 4, 5, 14, 7, 7],
 L4: [5, 4, 5, 14, 7, 7],
 L5: [5, 4, 5, 14, 7, 7],
};
const holdsOf = (name: string, win = false) => win ? WIN_ACT_HOLDS[name] : FRAME_ACTS[name]?.holds;
const six = (sym: string) => [2, 3, 4, 5, 6, 7].map((n) => `gb${sym}f${n}Sub`);
const act = (sym: string, pop: number): Spec => ({ keys: six(sym), holds: HOLDS, peak: 3, pop });

export const FRAME_ACTS: Record<string, Spec> = {
	H1: act('H1', 0.04), // the DJ: squints, throws his head back and laughs, settles
	H2: act('H2', 0.04), // the Selector: lowers her shades for a look over them, grins, pushes them back
	H3: act('H3', 0.04), // the Caller: shouts down the phone, mohawk flung back
	H4: act('H4', 0.04), // the Matriarch: peers over her glasses, "hmph"
	W: act('W', 0.05), // relay mast: the beacon flares, the dishes swing, the waves pulse out
	P: act('P', 0.05), // Signal Pack: the handle hops, the antenna and cable whip
	S: act('S', 0.05), // tape deck: hits PLAY, the deck bucks and the reels kick round
	// LOW cards (2026-12-06, Stone 「擷取前面新上線的那幾款的優點」: the approved Sumo Monkey and Tunnel Teller have
	// hand-drawn low wins). Played on a WIN only (design/圖騰逐格_20261206_小圖/process_lows.py).
	L1: act('L1', 0.04), // coffee mug: squashes, hops and sloshes, splashes at the peak, settles with a drip
	L2: act('L2', 0.04), // headphones: the cups pump wide on the beat, glow cream at the peak
	L3: act('L3', 0.04), // microphone: tipped by the "one, two", rings back upright
	L4: act('L4', 0.04), // cassette: jolts, the reels spin, it bucks up at the peak
	L5: act('L5', 0.04), // sneaker: stomps, the laces whip, kicks up at the peak
};

const sum = (a: readonly number[], n = a.length) => a.slice(0, n).reduce((x, y) => x + y, 0);

/** ms the whole act takes (0 for a symbol without one) */
export const frameActMs = (name: string, win = false) => (holdsOf(name, win) ? sum(holdsOf(name, win)!) * FRAME_MS : 0);
/** ms into the act at which the peak drawing comes up */
export const frameActPeakMs = (name: string, win = false) =>
	FRAME_ACTS[name] ? sum(holdsOf(name, win)!, FRAME_ACTS[name].peak) * FRAME_MS : 0;
/** exponential fall-off after the peak, 0 before it and outside the act: the shape of the code-side pop */
export const frameActHit = (name: string, ms: number, decayMs = 117) => {
	const since = ms - frameActPeakMs(name);
	return ms >= 0 && since >= 0 && ms < frameActMs(name) + 4 * decayMs ? Math.exp(-since / decayMs) : 0;
};
/** extra subject scale `ms` into the act */
export const frameActPop = (name: string, ms: number) => (FRAME_ACTS[name]?.pop ?? 0) * frameActHit(name, ms);

/** Asset key of the drawing to show `ms` into the act, or null for the resting subject (no act, before, after). */
export const frameActAt = (name: string, ms: number | undefined, win = false): string | null => {
	const spec = FRAME_ACTS[name];
	if (!spec || ms === undefined || !(ms >= 0)) return null;
	let f = Math.floor(ms / FRAME_MS + 1e-6);
	const holds = holdsOf(name, win)!;
	for (let i = 0; i < holds.length; i++) {
		if (f < holds[i]) return spec.keys[i];
		f -= holds[i];
	}
	return null;
};

// ── landing acts must finish (2026-11-20, ported from Pickle Panic) ──────────────────────────────────────────
// Logged on front v18 over one bonus: 22 of 63 Pack landing acts were ended by the collection, and 5 of 18 Wild
// landing acts by the win that followed (the win plays the act again from drawing 2) or by the next free spin.
// Symbol.svelte reports each landing act here as its symbol touches down; the next free spin's reveal, the win, the
// base-game collection and the next autoplay / Space-hold round wait `landActsRemainingMs()` first (at most one
// act). A round the player starts with a press never waits. The Pack plays no landing act in the free game: the
// collection is the beat there, every spin.
const LAND_SQUASH_MS = 230; // SymbolSprite's 165 ms squash, after which the act starts, plus a few frames
let busyUntil = 0;
export const noteLandAct = (name: string, now = performance.now()) => {
	if (FRAME_ACTS[name]) busyUntil = Math.max(busyUntil, now + LAND_SQUASH_MS + frameActMs(name));
};
/** ms until every landing act reported so far has shown its last drawing (0 when none is running) */
export const landActsRemainingMs = (now = performance.now()) => Math.max(0, Math.ceil(busyUntil - now));
