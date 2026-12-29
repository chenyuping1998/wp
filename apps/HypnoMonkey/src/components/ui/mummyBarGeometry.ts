/**
 * Bet bar (MummyBar.svelte) geometry, shared with the board layout (game/stageLayout.ts) and the background's
 * props row, so both stand clear of the very shapes the bar draws.
 *
 * 2026-12-09 relayout (Stone picked 「照相撲猴版型重排＋馬戲團手繪零件」; the v3 console was rejected three times
 * as "Poor bet UI bar" on Hairpin Heat and Tunnel Teller, Sumo Monkey's full-width console passed 12-03, Hairpin
 * v14 ported it). The arrangement is Hairpin v14's:
 *
 *   landscape  BUY BONUS sign | console: menu · BALANCE · WIN · − · BET · + · Spin · Auto Spin · Turbo
 *   portrait   WIN / menu · auto · − · Spin · + · turbo · BUY BONUS sign / BALANCE · BET
 *
 * Every figure stands on its own readout plate (caption over amount); WIN is always there. Free spins: no buy
 * sign, no − / + (landscape: BET takes their room; portrait: the rest close up round Spin). Replay: the replay
 * card's rows take the plates' place (Engine [174]).
 *
 * Unlike Hairpin (whose board keeps its size and fits the bar round it), Hypno's BOARD yields to the bar:
 * stageLayout.ts sizes the board and moves the cast against barShapes(). So barShapes() always reports the BASE
 * layout — free spins and replays never resize the board.
 *
 * Group units; the group's floor (y 0) is the screen's floor (barGroup), y runs up as negative numbers. The kit's
 * art numbers (texture sizes, nine-slice margins, the buy sign's width) come from game/barKit.ts.
 *
 * Sizes, checked against house-rules D10 (cap height = font size x px per unit x 0.70):
 *   size        px per unit       caption (>=)      amount (>=)    round button
 *   1920x1080   1.0               30 -> 21.0 (19)   44 -> 30.8     80 px
 *   1000x452    0.4185            30 -> 8.8  (8)    44 -> 12.9     33.5 px
 *   390x844     0.361 (portrait)  36 -> 9.1  (8.5)  54 -> 13.6     43.3 px
 */
import { BAR_KIT, type KitSprite, type KitPlate } from '../../game/barKit';
import { propsRight } from '../../game/propsRow';

export type Rect = { x: number; y: number; w: number; h: number };
export type Disc = { x: number; y: number; r: number };
/** base game / free games (no buy, no stake buttons) / replay (no betting controls, the replay rows) */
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
	BUY: Rect;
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
	/** caption / amount font sizes on the plates */
	CAPTION: number;
	AMOUNT: number;
};

// ── the kit's own proportions ─────────────────────────────────────────────────────────────────────────────
const opaqueW = (e: KitSprite) => e.size[0] - e.pad.l - e.pad.r;
const opaqueH = (e: KitSprite) => e.size[1] - e.pad.t - e.pad.b;
/** texture -> bar-unit scale of a plate drawn `h` tall: vertically at its own proportion, so its frame never stretches */
export const plateK = (e: KitPlate, h: number) => h / Math.max(1, opaqueH(e));
/** a plate's text field (bar units), the plate drawn at `k` */
export const fieldOf = (r: Rect, e: KitPlate, k: number): Rect => {
	const l = (e.field.l - e.pad.l) * k;
	const rr = (e.field.r - e.pad.r) * k;
	const t = (e.field.t - e.pad.t) * k;
	const b = (e.field.b - e.pad.b) * k;
	return { x: r.x + l, y: r.y + t, w: r.w - l - rr, h: r.h - t - b };
};
/** the buy sign's drawn size (its opaque shape) at the kit's width for this orientation */
export const signSize = (wide: boolean) => {
	const e = BAR_KIT.buy;
	const w = wide ? e.width.wide : e.width.tall;
	return { w, h: (w * opaqueH(e)) / Math.max(1, opaqueW(e)) };
};

const disc = (x: number, y: number, r: number): Disc => ({ x, y, r });

// ── landscape (1920x1080 box) ─────────────────────────────────────────────────────────────────────────────
/** the console's foot above the floor (Hairpin 20; the old v3 console stood 40 up) */
const W_FLOOR = 20;
const W_CONSOLE_H = 142;
/** the console is drawn at its texture's own proportion: its scrolled end caps never stretch */
export const consoleK = () => W_CONSOLE_H / Math.max(1, opaqueH(BAR_KIT.console));
const W_PLATE_H = 110;
/** round buttons (menu, −, +, auto, turbo), diameter; Spin's radius */
const W_ROUND = 80;
const W_SPIN_R = 80;
/** the console's end caps stay clear of controls */
const endL = () => (BAR_KIT.console.slice.l - BAR_KIT.console.pad.l) * consoleK() + 4;
const endR = () => (BAR_KIT.console.slice.r - BAR_KIT.console.pad.r) * consoleK() + 4;
/** the buy sign stands on the floor's line (8 up), left of the console */
const W_BUY_FLOOR = -8;
const W_BUY_GAP = 10;
/** the replay rows' plate: as tall as Spin (the base footprint's top), so its six rows read as large as they can */
const W_SUM_H = W_SPIN_R * 2 - 6;

function wideLayout(mode: BarMode, replaySpin: boolean): BarGeometry {
	const sign = signSize(true);
	const CONSOLE_X = sign.w + W_BUY_GAP;
	const y0 = -W_FLOOR - W_CONSOLE_H;
	const MID = y0 + W_CONSOLE_H / 2;
	const plateY = MID - W_PLATE_H / 2;
	const r = W_ROUND / 2;
	let x = CONSOLE_X + endL();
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
	const MENU = round(12);
	// BALANCE is the longest figure a player sees at rest ($1,000.00): the widest plate
	const BAL = plate(272, 10);
	const WIN = plate(200, 14);
	const MINUS = round(8);
	let BET = plate(190, 8);
	const PLUS = round(12);
	const SPIN = disc(x + W_SPIN_R, MID, W_SPIN_R);
	x += W_SPIN_R * 2 + 12;
	const AUTO = round(10);
	let TURBO = round(0);
	x += endR();
	const PANEL = { x: CONSOLE_X, y: y0, w: x - CONSOLE_X, h: W_CONSOLE_H };
	// the stake buttons and BET read as one unit: without the buttons (free games) BET takes their room
	if (mode === 'fg') BET = { ...BET, x: MINUS.x - r, w: PLUS.x + r - (MINUS.x - r) };
	// replay: the rows take BALANCE .. + (.. Spin too when there is no replay button), turbo moves into Auto's slot
	if (mode === 'replay') TURBO = { ...AUTO };
	const sumEnd = replaySpin ? PLUS.x + r : SPIN.x + SPIN.r;
	// two rows of three (Hypno's replay grid since 12-04): taller than a readout plate, its top level with Spin's
	const SUM = { x: BAL.x, y: MID - W_SPIN_R, w: sumEnd - BAL.x, h: W_SUM_H };
	const BUY = { x: 0, y: W_BUY_FLOOR - sign.h, w: sign.w, h: sign.h };
	const TOP = Math.min(PANEL.y, SPIN.y - SPIN.r, mode === 'base' ? BUY.y : 0);
	return {
		portrait: false,
		mode,
		W: PANEL.x + PANEL.w,
		PANEL,
		MID,
		BUY,
		MENU,
		AUTO,
		TURBO,
		MINUS,
		PLUS,
		SPIN,
		BAL,
		WIN,
		BET,
		SUM,
		MENU_X0: CONSOLE_X,
		TOP,
		CAPTION: 30,
		AMOUNT: 44,
	};
}

// ── portrait (1080x1920 box) ──────────────────────────────────────────────────────────────────────────────
const P_W = 1040;
const P_PLATE_H = 120;
const P_ROUND = 120;
const P_SPIN_R = 84;
/** between rows, and between the control row's buttons */
const P_GAP = 10;
const P_GAP_X = 14;
const P_WIN_W = 460;
/** the replay rows' plate: two rows of three */
const P_SUM_H = 200;

function portraitLayout(mode: BarMode, replaySpin: boolean): BarGeometry {
	const cx = P_W / 2;
	const r = P_ROUND / 2;
	const bottomH = mode === 'replay' ? P_SUM_H : P_PLATE_H;
	const MID = -bottomH - P_GAP - P_SPIN_R;
	// the control row's slots, k = 1..3 out from Spin on either side
	const off = (k: number) => P_SPIN_R + P_GAP_X + r + (k - 1) * (P_ROUND + P_GAP_X);
	const left = (k: number) => disc(cx - off(k), MID, r);
	const right = (k: number) => disc(cx + off(k), MID, r);
	const SPIN = disc(cx, MID, P_SPIN_R);
	let MENU = left(3);
	let AUTO = left(2);
	const MINUS = left(1);
	const PLUS = right(1);
	let TURBO = right(2);
	// buy: the row's last slot, standing on BET's row (8 clear of it); a taller sign rises into the column right
	// of WIN, where nothing stands
	const sign = signSize(false);
	const buyCx = Math.min(P_W - sign.w / 2 - 4, cx + off(2) + r + P_GAP_X + sign.w / 2);
	const BUY = { x: buyCx - sign.w / 2, y: -P_PLATE_H - 8 - sign.h, w: sign.w, h: sign.h };
	if (mode === 'fg') {
		// no buy, no stake buttons: the rest close up round Spin (nothing left standing on its own)
		MENU = left(2);
		AUTO = left(1);
		TURBO = right(1);
	} else if (mode === 'replay') {
		// only menu, the replay button and turbo: close up round it; without a replay button (the replay card
		// starts each run) menu and turbo stand side by side in the middle
		MENU = replaySpin ? left(1) : disc(cx - r - P_GAP_X / 2, MID, r);
		TURBO = replaySpin ? right(1) : disc(cx + r + P_GAP_X / 2, MID, r);
	}
	const half = (P_W - 16) / 2;
	const BAL = { x: 0, y: -P_PLATE_H, w: half, h: P_PLATE_H };
	const BET = { x: P_W - half, y: -P_PLATE_H, w: half, h: P_PLATE_H };
	const WIN = { x: cx - P_WIN_W / 2, y: MID - P_SPIN_R - P_GAP - P_PLATE_H, w: P_WIN_W, h: P_PLATE_H };
	const SUM = { x: 0, y: -P_SUM_H, w: P_W, h: P_SUM_H };
	const TOP = mode === 'replay' ? SPIN.y - SPIN.r : Math.min(WIN.y, mode === 'base' ? BUY.y : 0);
	return {
		portrait: true,
		mode,
		W: P_W,
		PANEL: null,
		MID,
		BUY,
		MENU,
		AUTO,
		TURBO,
		MINUS,
		PLUS,
		SPIN,
		BAL,
		WIN,
		BET,
		SUM,
		MENU_X0: 0,
		TOP,
		CAPTION: 36,
		AMOUNT: 54,
	};
}

/** `replaySpin`: a replay with a replay-again button in Spin's place (stateReplay.enabled); else the rows take it */
export const barLayout = (portrait: boolean, mode: BarMode, replaySpin = false): BarGeometry =>
	portrait ? portraitLayout(mode, replaySpin) : wideLayout(mode, replaySpin);

type Box = { width: number; height: number; scale: number };
type Size = { width: number; height: number };

/**
 * Where the bar's group stands in the standard box. Its floor is the SCREEN's bottom — the box's floor plus the
 * spare under a letterboxed box (16:10, phones) — not the box's (house-rules D2 item 6). Scaled down only if the
 * box is too narrow for it.
 *
 * Landscape: the board is centred on the screen, so the CONSOLE is centred there too and the buy sign stands off
 * its left (Hairpin v14; Stone 11-17 on Bounty Blade: "the bar should line up with the board, it sits a little
 * right"). The group only moves back in as far as it must to keep 12 px off a screen edge. It is placed by the
 * BASE layout in every mode, so it never moves when the free games or a replay start.
 */
export function barGroup(canvas: Size, box: Box, mode: BarMode = 'base', replaySpin = false) {
	const portrait = box.height > box.width;
	const G = barLayout(portrait, mode, replaySpin);
	const F = portrait ? G : wideLayout('base', replaySpin);
	const s = Math.min(1, (box.width - 32) / F.W);
	const spareY = Math.max(0, (canvas.height / box.scale - box.height) / 2);
	const gy = box.height + spareY - (portrait ? 16 : 0);
	let gx = box.width / 2 - (F.W / 2) * s;
	if (!portrait && F.PANEL) {
		const want = box.width / 2 - (F.PANEL.x + F.PANEL.w / 2) * s;
		const edge = 12 / box.scale;
		const halfVisible = canvas.width / box.scale / 2;
		const lo = box.width / 2 - halfVisible + edge;
		const hi = box.width / 2 + halfVisible - edge - F.W * s;
		if (lo <= hi) gx = Math.min(hi, Math.max(lo, want));
	}
	return { portrait, G, s, gx, gy };
}

export type BarRect = { x0: number; y0: number; x1: number; y1: number };
export type BarDisc = { x: number; y: number; r: number };

/**
 * The bar's pieces in screen px, from the BASE layout (the board is sized once for every mode): the buy sign,
 * the console (landscape) or the free-standing plates (portrait), and every round control.
 */
export function barShapes(canvas: Size, box: Box) {
	const { G, s, gx, gy } = barGroup(canvas, box, 'base');
	const px = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
	const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
	const rect = (r: Rect): BarRect => ({ x0: px(r.x), y0: py(r.y), x1: px(r.x + r.w), y1: py(r.y + r.h) });
	const round = (d: Disc): BarDisc => ({ x: px(d.x), y: py(d.y), r: d.r * s * box.scale });
	const plates = G.PANEL ? [G.PANEL] : [G.WIN, G.BAL, G.BET];
	return {
		buy: rect(G.BUY),
		rects: [rect(G.BUY), ...plates.map(rect)],
		discs: [G.SPIN, G.MENU, G.AUTO, G.TURBO, G.MINUS, G.PLUS].map(round),
	};
}

/**
 * Where the background's props row (spiral sign, balloons) stands, screen px: from near the screen's left edge,
 * on the top of whatever bar piece stands under the row — landscape: the buy sign (and the console's left end);
 * portrait: the menu and Auto Spin buttons at the control row's left. Starting at the screen edge rather than
 * at the sign keeps the row out from under the board's lower-left corner on 4:3 and squarer screens. From the
 * base layout, so the props do not move when the sign hides for free spins.
 *
 * `figureHeight` (screen px) sizes the row as Background.svelte draws it (game/propsRow.ts); without it the row
 * is taken as 300 bar units wide.
 */
export function propsAnchor(canvas: Size, box: Box, figureHeight?: number) {
	const shapes = barShapes(canvas, box);
	const left = 20 * box.scale;
	const right = figureHeight ? propsRight(left, figureHeight) : left + 300 * box.scale;
	let top = Infinity;
	for (const r of shapes.rects) if (r.x1 > left && r.x0 < right) top = Math.min(top, r.y0);
	for (const d of shapes.discs) if (d.x + d.r > left && d.x - d.r < right) top = Math.min(top, d.y - d.r);
	if (!Number.isFinite(top)) top = shapes.buy.y0;
	return { left, ground: top - 10 * box.scale };
}

/**
 * The autoplay panel's round counts, in the order the panel lays them out (MummyBar filters them against
 * state-shared's AUTO_SPINS_TEXT_OPTION_MAP). The rules page's controls guide reads its range from here.
 */
export const AUTO_ROUNDS = ['∞', '10', '25', '50', '100', '250', '500', '1000'] as const;
