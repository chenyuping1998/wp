/**
 * Bet bar (MummyBar.svelte) geometry, the studio's painted-kit bar (house-rules D10):
 *
 *   landscape  console: BUY BONUS plate · menu · BALANCE · WIN · − · BET · + · Spin · Auto Spin · Turbo
 *   portrait   menu · WIN · BUY BONUS plate / auto · − · Spin · + · turbo / BALANCE · BET
 *
 * Every figure stands on its own readout plate (caption over amount); WIN is always there. Free spins: no buy
 * plate, no − / + (landscape: BET takes their room and the console's left end, where the plate stood, is not
 * drawn; portrait: auto and turbo close up round Spin). Replay: the replay card's rows take the plates' place
 * (Engine [174]).
 *
 * Two things to know:
 *   · the buy plate is WIDE (~2.5:1), not an upright tag.
 *     Standing on the floor left of the console it pushed the console off the board's centre (a console of some 1,500
 *     leaves about 200 units either side of 1920; the plate needs ~290), so it stands at the console's left end, on its
 *     strip, centred on the control row. In portrait it takes the WIN row's right side and the menu its left, so the
 *     control row stays symmetric round Spin.
 *   · the board keeps its size here (game/pageLayout.ts, the lead
 *     off its own line in game/castPlacement.ts), so the bar gives way to it: barGroup fits the group under the
 *     frame, the lead and the lake (keep-out zones), and on a pop-out S window (barBoost) it stands larger.
 *     Landscape's tallest piece over the board (Spin, 171) stays under barHeight 180 - 8, so at the standard sizes
 *     nothing has to shrink.
 *
 * Group units; the group's floor (y 0) is the screen's floor (barGroup), y runs up as negative numbers. The kit's
 * art numbers (texture sizes, nine-slice margins, the buy plate's width) come from game/barKit.ts.
 *
 * Sizes, checked against house-rules D10 (cap height = font size x px per unit x 0.70):
 *   size        px per unit       caption (>=)      amount (>=)    round button
 *   1920x1080   1.0               34 -> 23.8 (19)   44 -> 30.8     80 px
 *   1000x452    0.4185            34 -> 10.0 (8)    44 -> 12.9     33.5 px
 *   667x375     0.347             34 -> 8.3  (8)    44 -> 10.7     27.8 px
 *   390x844     0.361 (portrait)  42 -> 10.6 (8.5)  54 -> 13.6     43.3 px
 *   320x568     0.296 (portrait)  42 -> 8.7  (8.5)  54 -> 11.2     35.5 px
 */
import { BAR_KIT, type KitSprite, type KitPlate } from '../../game/barKit';

export type Rect = { x: number; y: number; w: number; h: number };
export type Disc = { x: number; y: number; r: number };
/** base game / free games (no buy, no stake buttons) / replay (no betting controls, the replay rows) */
export type BarMode = 'base' | 'fg' | 'replay';
export type BarGeometry = {
	portrait: boolean;
	mode: BarMode;
	/** the group's width */
	W: number;
	/** the console strip under the controls (landscape only; portrait's plates and buttons stand free) */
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
/** the buy plate's drawn size (its opaque shape) at the kit's width for this orientation */
export const signSize = (wide: boolean) => {
	const e = BAR_KIT.buy;
	const w = wide ? e.width.wide : e.width.tall;
	return { w, h: (w * opaqueH(e)) / Math.max(1, opaqueW(e)) };
};

const disc = (x: number, y: number, r: number): Disc => ({ x, y, r });

// ── landscape (1920x1080 box) ─────────────────────────────────────────────────────────────────────────────
/** the console's foot above the floor */
const W_FLOOR = 20;
const W_CONSOLE_H = 142;
/** the console is drawn at its texture's own proportion: its rounded end caps never stretch */
export const consoleK = () => W_CONSOLE_H / Math.max(1, opaqueH(BAR_KIT.console));
const W_PLATE_H = 110;
/** round buttons (menu, −, +, auto, turbo), diameter; Spin's radius */
const W_ROUND = 80;
const W_SPIN_R = 80;
/** the console's end caps stay clear of controls */
const endL = () => (BAR_KIT.console.slice.l - BAR_KIT.console.pad.l) * consoleK() + 4;
const endR = () => (BAR_KIT.console.slice.r - BAR_KIT.console.pad.r) * consoleK() + 4;
/** between the buy plate and the menu button */
const W_BUY_GAP = 12;
/** the replay rows' plate: as tall as Spin (the base footprint's top), so its six rows read as large as they can */
const W_SUM_H = W_SPIN_R * 2 - 6;

function wideLayout(mode: BarMode, replaySpin: boolean, tiny = false): BarGeometry {
	const sign = signSize(true);
	const y0 = -W_FLOOR - W_CONSOLE_H;
	const MID = y0 + W_CONSOLE_H / 2;
	const plateY = MID - W_PLATE_H / 2;
	const r = W_ROUND / 2;
	let x = endL();
	// the buy plate at the console's left end, centred on the control row
	const BUY = { x, y: MID - sign.h / 2, w: sign.w, h: sign.h };
	x += sign.w + W_BUY_GAP;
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
	let MENU = round(12);
	// BALANCE is the longest figure a player sees at rest ($1,000.00): the widest plate
	const BAL = plate(286, 10);
	// WIN and BET hold three digits before the point ($250.00) without re-sharing the widths
	const WIN = plate(230, 14);
	const MINUS = round(8);
	let BET = plate(230, 8);
	const PLUS = round(12);
	let SPIN = disc(x + W_SPIN_R, MID, W_SPIN_R);
	x += W_SPIN_R * 2 + 12;
	const AUTO = round(10);
	let TURBO = round(0);
	x += endR();
	const W = x;
	// without the buy plate (free games, replay) the console starts at the menu button: nothing else moves
	const wholeConsole = mode !== 'fg';
	const PANEL = wholeConsole ? { x: 0, y: y0, w: W, h: W_CONSOLE_H } : { x: MENU.x - r - endL(), y: y0, w: W - (MENU.x - r - endL()), h: W_CONSOLE_H };
	// the stake buttons and BET read as one unit: without the buttons (free games) BET takes their room
	if (mode === 'fg') BET = { ...BET, x: MINUS.x - r, w: PLUS.x + r - (MINUS.x - r) };
	let sumX = BAL.x;
	let sumEnd = SPIN.x + SPIN.r;
	if (mode === 'replay') {
		// the rows take the whole console between the menu and the replay button, so each of them fits on one line at a size that can be read
		MENU = disc(endL() + r, MID, r);
		TURBO = disc(W - endR() - r, MID, r);
		SPIN = disc(TURBO.x - r - 10 - W_SPIN_R, MID, W_SPIN_R);
		sumX = MENU.x + r + 12;
		sumEnd = replaySpin ? SPIN.x - SPIN.r - 10 : TURBO.x - r - 12;
	}
	// three rows of two: taller than a readout plate, its top level with Spin's
	const SUM = { x: sumX, y: MID - W_SPIN_R, w: sumEnd - sumX, h: W_SUM_H };
	const TOP = Math.min(PANEL.y, SPIN.y - SPIN.r);
	return {
		portrait: false,
		mode,
		W,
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
		MENU_X0: MENU.x - r,
		TOP,
		// pop-out S draws a unit at a quarter of a pixel: captions at 30 had capitals under 5 px there (Engine [195], 12-24)
		CAPTION: tiny ? 39 : 34,
		AMOUNT: tiny ? 46 : 44,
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
const P_WIN_W = 440;
/** the replay rows' plate: six rows. The page leaves the bar 440 (game/pageLayout.ts), and a vine hangs down to there: the replay button is no larger than its neighbours, and the rows have the rest */
const P_SUM_H = 286;
/** the smallest phones (320 x 568): the vine ends higher there, and the rows need it to be read */
const P_SUM_H_SMALL = 322;

function portraitLayout(mode: BarMode, replaySpin: boolean, small: boolean): BarGeometry {
	const cx = P_W / 2;
	const r = P_ROUND / 2;
	const sumH = small ? P_SUM_H_SMALL : P_SUM_H;
	const bottomH = mode === 'replay' ? sumH : P_PLATE_H;
	const spinR = mode === 'replay' ? r : P_SPIN_R;
	const MID = -bottomH - P_GAP - spinR;
	// the control row's slots, k = 1..2 out from Spin on either side
	const off = (k: number) => spinR + P_GAP_X + r + (k - 1) * (P_ROUND + P_GAP_X);
	const left = (k: number) => disc(cx - off(k), MID, r);
	const right = (k: number) => disc(cx + off(k), MID, r);
	const SPIN = disc(cx, MID, spinR);
	// the WIN row: WIN centred, the menu in the column left of it, the buy plate in the column right of it
	const WIN = { x: cx - P_WIN_W / 2, y: MID - spinR - P_GAP - P_PLATE_H, w: P_WIN_W, h: P_PLATE_H };
	const rowMid = WIN.y + P_PLATE_H / 2;
	const side = (P_W - P_WIN_W) / 4;
	let MENU = disc(side, rowMid, r);
	let AUTO = left(2);
	const MINUS = left(1);
	const PLUS = right(1);
	let TURBO = right(2);
	const sign = signSize(false);
	const BUY = { x: P_W - side - sign.w / 2, y: rowMid - sign.h / 2, w: sign.w, h: sign.h };
	if (mode === 'fg') {
		// no buy, no stake buttons: auto and turbo close up round Spin
		AUTO = left(1);
		TURBO = right(1);
	} else if (mode === 'replay') {
		// only menu, the replay button and turbo (the WIN row is not drawn): close up round it; without a replay
		// button (the replay card starts each run) menu and turbo stand side by side in the middle
		MENU = replaySpin ? left(1) : disc(cx - r - P_GAP_X / 2, MID, r);
		TURBO = replaySpin ? right(1) : disc(cx + r + P_GAP_X / 2, MID, r);
	}
	const half = (P_W - 16) / 2;
	const BAL = { x: 0, y: -P_PLATE_H, w: half, h: P_PLATE_H };
	const BET = { x: P_W - half, y: -P_PLATE_H, w: half, h: P_PLATE_H };
	const SUM = { x: 0, y: -sumH, w: P_W, h: sumH };
	const TOP = mode === 'replay' ? SPIN.y - SPIN.r : WIN.y;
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
		CAPTION: 42,
		AMOUNT: 54,
	};
}

/** `replaySpin`: a replay with a replay-again button in Spin's place (stateReplay.enabled); else the rows take it */
export const barLayout = (portrait: boolean, mode: BarMode, replaySpin = false, tiny = false): BarGeometry =>
	portrait ? portraitLayout(mode, replaySpin, tiny) : wideLayout(mode, replaySpin, tiny);

type Box = { width: number; height: number; scale: number };
type Size = { width: number; height: number };

/**
 * What the bar must stay clear of, in canvas px (the board's frame, the lead, the lake: from
 * MummyBar). Any bar piece that stands in a zone's x-range must keep its top below that zone's floor.
 */
export type BarKeepOut = { x0: number; x1: number; floor: number };
/** ... on this page: the frame, the wall over it and the lead; `scale`, px to a unit of the box */
export const keepOutOf = ({ frame, lake, lead }: Record<'frame' | 'lake', Rect4> & { lead: Rect4 | null }, scale: number): BarKeepOut[] => {
	const gap = 8 * scale;
	return [frame, lake, ...(lead ? [lead] : [])].map((rect) => ({ x0: rect.x - gap, x1: rect.x + rect.width + gap, floor: rect.y + rect.height + (rect === frame ? gap : 0) }));
};
type Rect4 = { x: number; y: number; width: number; height: number };

/**
 * Very short landscape windows (pop-out S is 400x225): at the ordinary size the bar's captions came out ~5 px
 * (Engine [195], self-check 2026-11-12). Under TINY_H CSS px the bar is allowed up to the width the box gives it,
 * and the board and the margins stand that much higher (game/pageLayout.ts is given `barBoost`).
 */
export const TINY_H = 360;
const BASE_W = wideLayout('base', false).W;
const wideMax = (boxWidth: number) => (boxWidth - 32) / BASE_W;
export const isTinyLandscape = (canvas: Size) => canvas.width >= canvas.height && canvas.height < TINY_H;
/** 320 x 568 and its like: narrow, and not one of the long phones, whose vine hangs lower */
const isSmallUpright = (canvas: Size) => canvas.width < 340 && canvas.height > canvas.width && canvas.height < canvas.width * 1.85;
/** a window too small for the ordinary bar's type: `barLayout`'s `tiny` */
export const isTiny = (canvas: Size) => isTinyLandscape(canvas) || isSmallUpright(canvas);
/** How much taller than its `uiTheme.barHeight` the bar stands on this canvas. */
export const barBoost = (canvas: Size, boxWidth = 1920) =>
	isTinyLandscape(canvas) ? Math.max(1, wideMax(boxWidth)) : 1;

/** Never fitted below this, whatever the screen: past it the controls stop being usable. */
const S_MIN = 0.5;

/** Every piece the BASE layout draws, as group-unit boxes (x range and top), for the keep-out fit. */
const barPieces = (G: BarGeometry) => {
	const rect = (q: Rect) => ({ x0: q.x, x1: q.x + q.w, top: q.y });
	const round = (d: Disc) => ({ x0: d.x - d.r, x1: d.x + d.r, top: d.y - d.r });
	return [
		...(G.PANEL ? [rect(G.PANEL)] : [rect(G.BAL), rect(G.BET), rect(G.WIN)]),
		rect(G.BUY),
		...[G.SPIN, G.MENU, G.AUTO, G.TURBO, G.MINUS, G.PLUS].map(round),
	];
};

/**
 * Where the bar's group stands in the standard box. Its floor is the SCREEN's bottom — the box's floor plus the
 * spare under a letterboxed box (16:10, phones) — not the box's (house-rules D2 item 6).
 *
 * Landscape: the board is centred on the screen, so the console is centred there too: the bar lines up with the board; the group only moves back in as far as it must to keep 12 px off a
 * screen edge. It is placed by the BASE layout in every mode, so it never moves when the free games or a replay
 * start. Scaled down only as far as it must be: to fit the box's width, and until no piece reaches into a keep-out
 * zone (the board's frame, the lead, the lake); on a pop-out S window up to barBoost.
 */
export function barGroup(canvas: Size, box: Box, mode: BarMode = 'base', replaySpin = false, keepOut: BarKeepOut[] = []) {
	const portrait = box.height > box.width;
	const G = barLayout(portrait, mode, replaySpin, isTiny(canvas));
	const F = portrait ? barLayout(true, 'base', replaySpin) : wideLayout('base', replaySpin);
	const spareY = Math.max(0, (canvas.height / box.scale - box.height) / 2);
	const gy = box.height + spareY - (portrait ? 16 : 0);
	const place = (s: number) => {
		let gx = box.width / 2 - (F.W / 2) * s;
		if (!portrait && F.PANEL) {
			const want = box.width / 2 - (F.PANEL.x + F.PANEL.w / 2) * s;
			const edge = 12 / box.scale;
			const halfVisible = canvas.width / box.scale / 2;
			const lo = box.width / 2 - halfVisible + edge;
			const hi = box.width / 2 + halfVisible - edge - F.W * s;
			if (lo <= hi) gx = Math.min(hi, Math.max(lo, want));
		}
		const px = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
		const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
		return { gx, px, py };
	};
	const clear = (s: number) => {
		const { px, py } = place(s);
		return barPieces(F).every((p) => keepOut.every((z) => px(p.x1) <= z.x0 || px(p.x0) >= z.x1 || py(p.top) >= z.floor));
	};
	let s = Math.min(portrait ? 1 : barBoost(canvas, box.width), (box.width - 32) / F.W);
	while (s > S_MIN && !clear(s)) s = Math.max(S_MIN, s - 0.005);
	return { portrait, G, s, gx: place(s).gx, gy };
}

/** Every piece of the bar as it stands on this page, canvas px: what moves behind the board keeps clear of them (game/sceneLayout.ts) */
export const barOn = (canvas: Size, page: Parameters<typeof keepOutOf>[0], mode: BarMode): Rect4[] => {
	const { width, height } = canvas;
	const box = width / height > 1.3 ? { width: 1920, height: 1080 } : width >= height ? { width: 1920, height: 1920 } : { width: 1080, height: 1920 };
	const scale = Math.min(width / box.width, height / box.height);
	const { G, s, gx, gy } = barGroup(canvas, { ...box, scale }, mode, false, keepOutOf(page, scale));
	const px = (x: number) => width / 2 + (gx + x * s - box.width / 2) * scale;
	const py = (y: number) => height / 2 + (gy + y * s - box.height / 2) * scale;
	const at = ({ x, y, w, h }: Rect): Rect4 => ({ x: px(x), y: py(y), width: w * s * scale, height: h * s * scale });
	const round = ({ x, y, r }: Disc) => at({ x: x - r, y: y - r, w: r * 2, h: r * 2 });
	return [...(G.PANEL ? [at(G.PANEL)] : [at(G.BAL), at(G.BET), at(G.WIN)]), ...(mode === 'base' ? [at(G.BUY), round(G.MINUS), round(G.PLUS)] : []), ...[G.SPIN, G.MENU, G.AUTO, G.TURBO].map(round)];
};

/** Where WIN is on the page, canvas px: the middle of its figure, and the upper edge of the bar there. In a replay the rows of its summary
 *  have the plate's place. `G`: the group's geometry as it is drawn, its plates shared out anew for a long amount */
export const winSpot = (canvas: Size, box: Box, { G, s, gx, gy }: { G: BarGeometry; s: number; gx: number; gy: number }) => {
	const { x, y, w, h } = G.mode === 'replay' ? G.SUM : G.WIN;
	const px = (at: number) => canvas.width / 2 + (gx + at * s - box.width / 2) * box.scale;
	const py = (at: number) => canvas.height / 2 + (gy + at * s - box.height / 2) * box.scale;
	return { x: px(x + w / 2), y: py(y + h * 0.62), top: py(G.mode === 'replay' ? G.TOP : Math.min(y, G.PANEL?.y ?? y)) };
};

/** The left end of the bar a feature has on a wide page (no BUY plate), canvas px: what stands beside it (game/sceneLayout.ts)
 *  keeps clear of the largest it can be. */
export const featureBarLeft = (canvas: Size, box: Box) => {
	const { G, s, gx } = barGroup(canvas, box, 'fg');
	return canvas.width / 2 + (gx + (G.PANEL?.x ?? 0) * s - box.width / 2) * box.scale;
};

/**
 * The autoplay panel's round counts, in the order the panel lays them out (MummyBar filters them against
 * state-shared's AUTO_SPINS_TEXT_OPTION_MAP). The rules page's controls guide reads its range from here.
 */
export const AUTO_ROUNDS = ['∞', '10', '25', '50', '100', '250', '500', '1000'] as const;
