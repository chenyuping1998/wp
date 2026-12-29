/**
 * Bet bar (MummyBar.svelte) geometry. 1206 re-layout (third rejection, "Poor bet UI bar"; Stone 12-06: lay it
 * out like Sumo Monkey's approved bar): every figure on its own readout plate (BALANCE / WIN / BET, caption over
 * amount, centred), − and + as round buttons either side of BET, Spin, Auto Spin and Turbo side by side, and
 * a BUY BONUS button that says so. Brief: design/FRONTEND_BRIEF_1206_BAR.md.
 *
 * Group units; the group's floor (y 0) is the screen's floor (barGroup), y runs up as negative numbers.
 * The board keeps its size (uiTheme.barHeight still sizes it, game/stateGame.svelte.ts landscapeFit), so the
 * bar is FITTED into what the board's housing and the side figure leave free (keep-out zones).
 *
 * Sizes are set against the brief's acceptance table, measured as INK height (cap / digit height, Saira's
 * capitals and figures are 0.70 of the font size) in canvas px:
 *
 *   size        px per unit     caption ≥  amount ≥  round button ≥
 *   1920x1080   1.0   (s 1)      16         30         64
 *   1000x452    ~0.41 (s 0.99)    8         13         30      <- binds landscape: caption 31, amount 50, round 84
 *   390x844     0.361 (s 1)       9         15         40      <- portrait: caption 37, amount 60, round 120
 *
 * 1000x452 is HEIGHT-bound: the tallest piece standing under the housing (Spin) meets the housing's floor.
 * So the group is kept flat: Spin overhangs the console by 11 units only (the template's roundel overhung by
 * 25 and drew a 10-unit hover halo past that; the lit drawing replaces the halo now), the console stands 20
 * off the floor (was 32). That flatness is what lets everything else be drawn ~15 % larger at the same
 * footprint (1000x452 s 0.82 -> 0.99 measured; 1920x1080 0.95 -> 1).
 *
 * 12-29 (seventh rejection, "Poor bet UI bar"; Stone: "move the buy bonus button up"): the BUY BONUS sign left the
 * bar. It stands in the scene, larger: beside the board under the logo (landscape), right of the driver over the
 * control row (portrait). buySignBox below places it in canvas px; it is no part of the bar's fit.
 *
 * PORTRAIT is not a scaled copy of WIDE (scaled to a phone's width the round buttons came out ~17 CSS px):
 * top to bottom menu and WIN, the control row (auto, −, Spin, +, turbo), BALANCE and BET side by side —
 * Sumo Monkey's portrait. Its top stays at or under the old bar's top (-431: the Spin roundel), because the
 * side figure stands on it in portrait (Cast.svelte reads barFootprint.top) and must not shrink.
 */
import { hudSlices, type HudSlices, type SliceEntry } from '../../game/hudSlices.svelte';

// ── the art's own numbers (hud_1206/slices.json via game/hudSlices.svelte.ts; the main thread swaps PNG +
// JSON together, so every figure below that depends on the art is a function of the loaded numbers) ──
export type { HudSlices, Inset, SliceEntry } from '../../game/hudSlices.svelte';
const texH = (e: { size?: [number, number] }, fallback: number) => e.size?.[1] ?? fallback;

/**
 * Texture -> group scale of the readout plates (and the replay rows' plate). The 12-06 plate has a deep
 * frame round a small flat field (field insets in slices.json): drawn at the proportion its own texture
 * height gives a 110-unit plate, the field kept ~20 units of height. So the frame is drawn at a fixed depth instead — the field's top inset is PLATE_FIELD_TOP units — and the plate's
 * stretchable middle takes the rest. Every plate of the bar uses this one scale, so all frames match.
 */
const PLATE_FIELD_TOP = 18;
export const plateK = (S: HudSlices) => PLATE_FIELD_TOP / Math.max(1, S.readout_plate.field?.t ?? S.readout_plate.t);
/** a box's text field (group units) on a nine-sliced plate drawn at `k` */
export const fieldOf = (r: Rect, e: SliceEntry, k: number): Rect => {
	const f = e.field ?? { l: e.l, r: e.r, t: e.t, b: e.b };
	return { x: r.x + f.l * k, y: r.y + f.t * k, w: r.w - (f.l + f.r) * k, h: r.h - (f.t + f.b) * k };
};

export type Rect = { x: number; y: number; w: number; h: number };
export type Disc = { x: number; y: number; r: number };
/** base game / free games (no buy, no stake buttons) / replay (no betting controls, the six replay rows) */
export type BarMode = 'base' | 'fg' | 'replay';
export type BarGeometry = {
	portrait: boolean;
	mode: BarMode;
	/** the group's width */
	W: number;
	/** the console strip under the controls (landscape only; portrait's plates and buttons stand free, as Sumo's) */
	PANEL: Rect | null;
	/** the control row's centre line */
	MID: number;
	MENU: Disc;
	AUTO: Disc;
	TURBO: Disc;
	MINUS: Disc;
	PLUS: Disc;
	SPIN: Disc;
	BAL: Rect;
	WIN: Rect;
	BET: Rect;
	/** the replay rows' plate (Engine [174]) */
	SUM: Rect;
	/** the menu panel's left edge */
	MENU_X0: number;
	/** the highest point of what this mode draws */
	TOP: number;
};

const disc = (x: number, y: number, r: number): Disc => ({ x, y, r });

// ── landscape (1920x1080 box) ───────────────────────────────────────────────
/** the console's foot above the floor (template 40, Bounty 32) */
const W_FLOOR = 20;
export const W_CONSOLE_H = 142;
/** the console is drawn at its texture's own proportion (its end caps are checker blocks: stretched they lose their squares) */
export const consoleK = (S: HudSlices) => W_CONSOLE_H / texH(S.bar_console, 218);
const W_PLATE_H = 110;
/** round buttons (menu, −, +, auto, turbo), diameter */
const W_ROUND = 84;
const W_SPIN_R = 82;
/** the console's ends: its end caps (the checker blocks of the 12-06 art) stay clear of controls */
const endL = (S: HudSlices) => S.bar_console.l * consoleK(S) + 6;
const endR = (S: HudSlices) => S.bar_console.r * consoleK(S) + 6;
const W_CONSOLE_X = 0;
/**
 * The width the buy sign used to add left of the console (until 12-29). Only the pop-out S fit still counts it
 * (wideMax): without it the bar there would grow and take the difference from the board.
 */
const W_OLD_SIGN = 182;

function wideLayout(mode: BarMode, S: HudSlices): BarGeometry {
	const y0 = -W_FLOOR - W_CONSOLE_H;
	const MID = y0 + W_CONSOLE_H / 2;
	const plateY = MID - W_PLATE_H / 2;
	const r = W_ROUND / 2;
	let x = W_CONSOLE_X + endL(S);
	const round = (gapAfter: number) => {
		const d = disc(x + r, MID, r);
		x += W_ROUND + gapAfter;
		return d;
	};
	const plate = (w: number, gapAfter: number) => {
		const p = { x, y: plateY, w, h: W_PLATE_H };
		x += w + gapAfter;
		return p;
	};
	const MENU = round(14);
	// BALANCE is the longest figure a player sees at rest ($1,000.00): it gets the widest plate
	const BAL = plate(284, 10);
	const WIN = plate(208, 16);
	const MINUS = round(8);
	let BET = plate(196, 8);
	const PLUS = round(14);
	const SPIN = disc(x + W_SPIN_R, MID, W_SPIN_R);
	x += W_SPIN_R * 2 + 14;
	const AUTO = round(10);
	let TURBO = round(0);
	x += endR(S);
	const PANEL = { x: W_CONSOLE_X, y: y0, w: x - W_CONSOLE_X, h: W_CONSOLE_H };
	const W = PANEL.x + PANEL.w;
	// the stake buttons and BET read as one unit: without the buttons (free games) BET takes their room
	if (mode === 'fg') BET = { ...BET, x: MINUS.x - r, w: PLUS.x + r - (MINUS.x - r) };
	// replay: the rows take BALANCE .. +, the replay roundel stands where Spin does, turbo moves in beside it
	if (mode === 'replay') TURBO = { ...AUTO };
	const SUM = { x: BAL.x, y: plateY, w: PLUS.x + r - BAL.x, h: W_PLATE_H };
	const TOP = Math.min(PANEL.y, SPIN.y - SPIN.r);
	return { portrait: false, mode, W, PANEL, MID, MENU, AUTO, TURBO, MINUS, PLUS, SPIN, BAL, WIN, BET, SUM, MENU_X0: W_CONSOLE_X, TOP };
}

// ── portrait (1080x1920 box) ─────────────────────────────────────────────────
const P_W = 1040;
/** tall enough that a comma's tail (Saira ~0.11 em under the baseline) clears the field's bottom edge */
const P_PLATE_H = 120;
const P_ROUND = 120;
const P_SPIN_R = 84;
/** between rows, and between the control row's buttons */
const P_GAP = 10;
/** 12-29: five buttons share the row now (menu stands beside WIN, the sign left the bar): was 14 for seven */
const P_GAP_X = 34;
const P_WIN_W = 460;
/** the replay rows' plate: two rows of three */
const P_SUM_H = 200;

function portraitLayout(mode: BarMode): BarGeometry {
	const cx = P_W / 2;
	const r = P_ROUND / 2;
	const bottomH = mode === 'replay' ? P_SUM_H : P_PLATE_H;
	const MID = -bottomH - P_GAP - P_SPIN_R;
	// the control row's slots, k = 1..3 out from Spin on either side
	const off = (k: number) => P_SPIN_R + P_GAP_X + r + (k - 1) * (P_ROUND + P_GAP_X);
	const left = (k: number) => disc(cx - off(k), MID, r);
	const right = (k: number) => disc(cx + off(k), MID, r);
	const SPIN = disc(cx, MID, P_SPIN_R);
	let AUTO = left(2);
	const MINUS = left(1);
	const PLUS = right(1);
	let TURBO = right(2);
	if (mode !== 'base') {
		// no stake buttons: the rest close up round Spin (nothing left standing on its own)
		AUTO = left(1);
		TURBO = right(1);
	}
	const half = (P_W - 16) / 2;
	const BAL = { x: 0, y: -P_PLATE_H, w: half, h: P_PLATE_H };
	const BET = { x: P_W - half, y: -P_PLATE_H, w: half, h: P_PLATE_H };
	const WIN = { x: cx - P_WIN_W / 2, y: MID - P_SPIN_R - P_GAP - P_PLATE_H, w: P_WIN_W, h: P_PLATE_H };
	const SUM = { x: 0, y: -P_SUM_H, w: P_W, h: P_SUM_H };
	// the menu stands left of WIN, over Auto Spin's column; a replay has no WIN plate: beside the replay roundel
	const MENU = mode === 'replay' ? left(1) : disc(left(2).x, WIN.y + P_PLATE_H / 2, r);
	const TOP = mode === 'replay' ? SPIN.y - SPIN.r : WIN.y;
	// MENU (the menu button's x - its radius) is where the menu panel opens
	return { portrait: true, mode, W: P_W, PANEL: null, MID, MENU, AUTO, TURBO, MINUS, PLUS, SPIN, BAL, WIN, BET, SUM, MENU_X0: 0, TOP };
}

export const barLayout = (portrait: boolean, mode: BarMode, S: HudSlices): BarGeometry =>
	portrait ? portraitLayout(mode) : wideLayout(mode, S);

type Box = { width: number; height: number; scale: number };
type Size = { width: number; height: number };

/**
 * What the bar must stay clear of, in canvas px (game/cornerLogo.housingRect and
 * Cast.svelte's side band). Any bar piece that stands in a zone's x-range must
 * keep its top below that zone's floor.
 */
export type BarKeepOut = { x0: number; x1: number; floor: number };

/**
 * Very short landscape windows (pop-out S is 400x225): at the ordinary size the
 * bar's captions came out ~5 px (Engine [195], self-check 2026-11-12). Under
 * TINY_H CSS px the bar is allowed up to the width the box gives it, and the
 * board and the side figure stand that much higher (stateGame landscapeFit,
 * Cast read `barBoost`). The readouts' type grows by TINY_TEXT too, as far as its plate lets it.
 */
export const TINY_H = 360;
export const TINY_TEXT = 1.35;
const wideMax = (boxWidth: number, S: HudSlices) => (boxWidth - 32) / (wideLayout('base', S).W + W_OLD_SIGN);
export const isTinyLandscape = (canvas: Size) => canvas.width >= canvas.height && canvas.height < TINY_H;
/**
 * How much taller than its `uiTheme.barHeight` the bar stands on this canvas. Reads the loaded slices
 * (reactive: stateGame's board fit re-runs when they arrive); before they are in there is no bar yet, 1.
 */
export const barBoost = (canvas: Size, boxWidth = 1920, S: HudSlices | null = hudSlices.data) =>
	isTinyLandscape(canvas) && S ? Math.max(1, wideMax(boxWidth, S)) : 1;

/** Never fitted below this, whatever the screen: past it the controls stop being usable. */
const S_MIN = 0.5;

/** The bar's pieces as group-unit boxes (x range and top), for the keep-out fit. */
const pieces = (G: BarGeometry) => {
	const out: { x0: number; x1: number; top: number }[] = [];
	const rect = (p: Rect) => out.push({ x0: p.x, x1: p.x + p.w, top: p.y });
	const round = (d: Disc) => out.push({ x0: d.x - d.r, x1: d.x + d.r, top: d.y - d.r });
	if (G.PANEL) rect(G.PANEL);
	round(G.SPIN);
	round(G.MENU);
	round(G.AUTO);
	round(G.TURBO);
	if (G.mode === 'base') {
		round(G.MINUS);
		round(G.PLUS);
	}
	if (G.mode === 'replay') rect(G.SUM);
	else {
		rect(G.BAL);
		rect(G.WIN);
		rect(G.BET);
	}
	return out;
};

/**
 * Where the bar's group stands in the standard box: centred; its floor is the
 * SCREEN's bottom — the box's floor plus the spare under a letterboxed box
 * (16:10, phones) — not the box's (house rule D2 item 6: v3 floated in mid-air
 * on 16:10 and phones). Scaled down only as far as it must be: to fit the box's
 * width, and until no piece reaches into a keep-out zone — the board's housing
 * and the side figure's feet. Landscape fits the BASE layout in every mode, so the
 * bar keeps one size through the free games and replays.
 */
export function barGroup(canvas: Size, box: Box, keepOut: BarKeepOut[], mode: BarMode, S: HudSlices) {
	const portrait = box.height > box.width;
	const G = barLayout(portrait, mode, S);
	const F = portrait ? G : wideLayout('base', S);
	const spareY = Math.max(0, (canvas.height / box.scale - box.height) / 2);
	const gy = box.height + spareY - (portrait ? 16 : 0);
	// Landscape (Stone 2026-11-17, "the bar should line up with the board, it sits a
	// little right"): the board is centred on the screen, so the CONSOLE is centred
	// there too. The group only moves back in as far as it must to keep 12 px off a
	// screen edge.
	const edge = 12 / box.scale;
	const halfVisible = canvas.width / box.scale / 2;
	const place = (s: number) => {
		let gx = box.width / 2 - (G.W / 2) * s;
		if (!portrait && G.PANEL) {
			const want = box.width / 2 - (G.PANEL.x + G.PANEL.w / 2) * s;
			const lo = box.width / 2 - halfVisible + edge;
			const hi = box.width / 2 + halfVisible - edge - G.W * s;
			gx = lo <= hi ? Math.min(hi, Math.max(lo, want)) : gx;
		}
		const px = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
		const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
		return { gx, px, py };
	};
	const clear = (s: number) => {
		const { px, py } = place(s);
		return pieces(F).every((p) =>
			keepOut.every((z) => px(p.x1) <= z.x0 || px(p.x0) >= z.x1 || py(p.top) >= z.floor),
		);
	};
	let s = Math.min(portrait ? 1 : barBoost(canvas, box.width, S), (box.width - 32) / G.W);
	while (s > S_MIN && !clear(s)) s = Math.max(S_MIN, s - 0.005);
	return { portrait, G, s, gx: place(s).gx, gy };
}

/** What buySignBox stands the sign between, canvas px. */
export type BuySignRoom = {
	portrait: boolean;
	canvas: Size;
	housing: { left: number; bottom: number };
	/** the corner logo's (or the clock line's) lower edge */
	logoBottom: number;
	/** the console's top edge (landscape) */
	barTop: number;
	/** the WIN plate and the bar's right edge (portrait) */
	win: { right: number; top: number; bottom: number };
	barRight: number;
};
/** share of the band left of the board the sign takes, its height cap (share of the screen), its smallest width */
const SIGN_BAND = 0.64;
const SIGN_MAX_H = 0.4;
const SIGN_MIN_W = 64;
/**
 * Where the BUY BONUS sign stands, canvas px (12-29).
 *   landscape  centred in the band left of the board, midway between the logo and the console;
 *   portrait   the column right of WIN, its foot level with WIN's top so it stands beside the driver; where a short
 *              phone leaves less room over WIN it slides down beside the plate, never lower than the plate's foot.
 * Shrunk only by what does not fit; never over the board, the logo or the bar.
 */
export function buySignBox(room: BuySignRoom, S: HudSlices): Rect {
	const [tw, th] = S.buy_btn.size ?? [642, 839];
	const aspect = tw / th;
	const { canvas, housing } = room;
	const gap = Math.max(4, Math.min(canvas.width, canvas.height) * 0.012);
	if (room.portrait) {
		const x0 = room.win.right + gap;
		const top = housing.bottom + gap;
		const h = Math.max(1, Math.min((room.barRight - x0) / aspect, room.win.bottom - top));
		const w = h * aspect;
		const foot = Math.min(room.win.bottom, Math.max(room.win.top, top + h));
		return { x: (x0 + room.barRight) / 2 - w / 2, y: foot - h, w, h };
	}
	const top = room.logoBottom + gap;
	const bottom = room.barTop - gap;
	const wide = Math.min(housing.left - 2 * gap, Math.max(housing.left * SIGN_BAND, SIGN_MIN_W));
	const h = Math.max(1, Math.min(wide / aspect, canvas.height * SIGN_MAX_H, bottom - top));
	const w = h * aspect;
	return { x: housing.left / 2 - w / 2, y: (top + bottom) / 2 - h / 2, w, h };
}

/**
 * The autoplay panel's round counts, in the order the panel lays them out
 * (MummyBar filters them against state-shared's AUTO_SPINS_TEXT_OPTION_MAP).
 * The rules page's controls guide reads its "from … up to …" range from here.
 */
export const AUTO_ROUNDS = ['∞', '10', '25', '50', '100', '250', '500', '1000'] as const;
