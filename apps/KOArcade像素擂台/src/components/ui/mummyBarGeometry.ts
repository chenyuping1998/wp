/**
 * Bet bar v3 (MummyBar.svelte) geometry for Wild Alchemy — the template's
 * tables (Mummy Mayhem → Hypno Monkey → Dragon Tide, 2026-11-09/11) plus a fit
 * this game needs and the siblings did not: the board keeps its size here
 * (uiTheme.barHeight still sizes it, game/stateGame.svelte.ts boardLayout), and
 * at 16:9 its housing reaches down to 87.5% of the screen, so the bar is fitted
 * into what the board and the side figure leave free instead of the board being
 * shrunk to make room for the bar.
 */

// ── geometry (group units; the group's floor is the screen floor) ──────────
//
// WIDE is the reference measured (1920x1080 box), with one change: the console
// stands 32 off the floor, not 40 — at 16:9 every unit of height under the
// housing is bar size. 8 is all it can give: the Spin roundel overhangs the
// console's foot by 25, so at 32 its edge is 7 above the screen's floor (at 24
// it touched it). Everything else keeps the template's proportions.
//
// PORTRAIT is not a scaled copy of WIDE: scaled to a phone's width the small
// round buttons came out ~17 CSS px across, so on a tall box the console keeps
// the bottom row (menu, balance, bet, stepper) and the round controls get a row
// of their own above it, at sizes a thumb can hit.
const FLOOR_LIFT = 8; // WIDE: the template's 40-unit floor gap, minus this
const Y = (y1080: number) => y1080 - 1080 + FLOOR_LIFT; // design y (1080 box) -> group y
// Bounty Blade (Stone 2026-11-15, "the bar is too short, the buttons run past it"): this
// game's console is a drawn plate (hud/bar_plate.png) with bolted end caps ~54 units wide
// at this height. On the sibling's flat console the menu glyph and the auto / turbo buttons
// stood on the plate's last 54 units, i.e. on the caps here. So everything right of the buy
// tile moves 30 right and the plate grows to 1414: every control stands on the indigo field,
// clear of both caps, like the siblings' v3 bars (Pickle Panic, Wild Alchemy).
export const WIDE = {
	W: 1614,
	BUY: { x: 0, y: Y(882), w: 174, h: 172, r: 22 },
	PANEL: { x: 200, y: Y(898), w: 1414, h: 142, r: 16 },
	MID: Y(969),
	// Hairpin Heat (1123C): the plate's round caps are 146 px of 263 (~79 units here) with a bolt ~43
	// units in; the menu glyph moved 16 right so it clears the bolt
	MENU_X: 263,
	HERO: { x: 392, y: Y(969), w: 154, h: 106 },
	BAL_X: 490,
	BETBOX: { x: 964, y: Y(914), w: 164, h: 110, r: 8 },
	CHEV_X: 1182,
	SPIN: { x: 1344, y: Y(969), r: 96 },
	AUTO: { x: 1492, y: Y(926) },
	TURBO: { x: 1492, y: Y(1008) },
	SMALL_R: 34,
	SMALL_H: 78,
	AUTOPANEL: { x: 1070, y: Y(594) },
	MENU_X0: 200,
};
export const PORTRAIT = {
	W: 1040,
	BUY: { x: 30, y: -386, w: 156, h: 154, r: 20 },
	PANEL: { x: 0, y: -156, w: 1040, h: 132, r: 16 },
	MID: -90,
	MENU_X: 98, // clear of the plate's left cap and its bolt (~40 units in at this height; 1123C)
	HERO: { x: 291, y: -309, w: 166, h: 126 },
	BAL_X: 154,
	BETBOX: { x: 636, y: -146, w: 164, h: 110, r: 8 },
	CHEV_X: 860,
	SPIN: { x: 520, y: -309, r: 122 },
	AUTO: { x: 800, y: -309 },
	TURBO: { x: 952, y: -309 },
	SMALL_R: 61,
	SMALL_H: 128,
	AUTOPANEL: { x: 276, y: -760 },
	MENU_X0: 0,
};
export type BarGeometry = typeof WIDE;
// A portrait REPLAY keeps the replay's six rows (mode, base bet, cost multiplier,
// real cost, payout multiplier, total win; Engine [174]) on the console in two
// rows of three. On the 132-high console they were cut by its gold rims (self-
// check 2026-11-17: "$100.00" and "Total Win" half hidden at 425/390/320), so the
// console grows 80 up and the replay roundel and turbo rise with it. Buy, bet box
// and autoplay are not drawn in a replay.
export const PORTRAIT_REPLAY: BarGeometry = {
	...PORTRAIT,
	PANEL: { ...PORTRAIT.PANEL, y: PORTRAIT.PANEL.y - 80, h: PORTRAIT.PANEL.h + 80 },
	MID: PORTRAIT.MID - 40,
	SPIN: { ...PORTRAIT.SPIN, y: PORTRAIT.SPIN.y - 80 },
	AUTO: { ...PORTRAIT.AUTO, y: PORTRAIT.AUTO.y - 80 },
	TURBO: { ...PORTRAIT.TURBO, y: PORTRAIT.TURBO.y - 80 },
};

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
 * CastAlchemy read `barBoost`). The readouts' type grows by TINY_TEXT too.
 */
export const TINY_H = 360;
export const TINY_TEXT = 1.35;
const wideMax = (boxWidth: number) => (boxWidth - 32) / WIDE.W;
export const isTinyLandscape = (canvas: Size) => canvas.width >= canvas.height && canvas.height < TINY_H;
/** How much taller than its `uiTheme.barHeight` the bar stands on this canvas. */
export const barBoost = (canvas: Size, boxWidth = 1920) =>
	isTinyLandscape(canvas) ? Math.max(1, wideMax(boxWidth)) : 1;

/** Never fitted below this, whatever the screen: past it the controls stop being usable. */
const S_MIN = 0.5;

/**
 * How far (group units) the warm hover halo reaches past the buy tile and the
 * Spin roundel (MummyBar drawHaloRect / drawHaloDisc). Counted in the fit, so a
 * hovered control does not glow onto the housing either.
 */
export const HALO = 10;

/** The bar's pieces as group-unit boxes: buy tile, console, and the three round controls. */
const pieces = (G: BarGeometry) => [
	{ x0: G.BUY.x - HALO, x1: G.BUY.x + G.BUY.w + HALO, top: G.BUY.y - HALO },
	{ x0: G.PANEL.x, x1: G.PANEL.x + G.PANEL.w, top: G.PANEL.y },
	{ x0: G.SPIN.x - G.SPIN.r, x1: G.SPIN.x + G.SPIN.r, top: G.SPIN.y - G.SPIN.r },
	{ x0: G.HERO.x - G.HERO.w / 2, x1: G.HERO.x + G.HERO.w / 2, top: G.HERO.y - G.HERO.h / 2 },
	{ x0: G.AUTO.x - G.SMALL_R, x1: G.AUTO.x + G.SMALL_R, top: G.AUTO.y - G.SMALL_H / 2 },
	{ x0: G.TURBO.x - G.SMALL_R, x1: G.TURBO.x + G.SMALL_R, top: G.TURBO.y - G.SMALL_H / 2 },
];

/**
 * Where the bar's group stands in the standard box: centred; its floor is the
 * SCREEN's bottom — the box's floor plus the spare under a letterboxed box
 * (16:10, phones) — not the box's (house rule D2 item 6: v3 floated in mid-air
 * on 16:10 and phones). Scaled down only as far as it must be: to fit the box's
 * width, and (Wild Alchemy) until no piece reaches into a keep-out zone — the
 * board's housing and the side figure's feet.
 */
export function barGroup(canvas: Size, box: Box, keepOut: BarKeepOut[] = [], replaySummary = false) {
	const portrait = box.height > box.width;
	const G: BarGeometry = portrait ? (replaySummary ? PORTRAIT_REPLAY : PORTRAIT) : WIDE;
	const spareY = Math.max(0, (canvas.height / box.scale - box.height) / 2);
	const gy = box.height + spareY - (portrait ? 16 : 0);
	// Landscape (Stone 2026-11-17, "the bar should line up with the board, it sits a
	// little right"): the board is centred on the screen, so the PLATE is centred
	// there too and the buy tile hangs off its left. Centring the whole group (buy
	// tile + plate) put the plate 100 units right of the board. The group only
	// moves back in as far as it must to keep 12 px off a screen edge.
	const edge = 12 / box.scale;
	const halfVisible = canvas.width / box.scale / 2;
	const place = (s: number) => {
		let gx = box.width / 2 - (G.W / 2) * s;
		if (!portrait) {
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
		return pieces(G).every((p) =>
			keepOut.every((z) => px(p.x1) <= z.x0 || px(p.x0) >= z.x1 || py(p.top) >= z.floor),
		);
	};
	let s = Math.min(portrait ? 1 : barBoost(canvas, box.width), (box.width - 32) / G.W);
	while (s > S_MIN && !clear(s)) s = Math.max(S_MIN, s - 0.005);
	return { portrait, G, s, gx: place(s).gx, gy };
}

export type BarRect = { x0: number; y0: number; x1: number; y1: number };
export type BarDisc = { x: number; y: number; r: number };

/** The bar's pieces in screen px: buy tile, console, and Spin / Auto Spin / Turbo. */
export function barShapes(canvas: Size, box: Box, keepOut: BarKeepOut[] = []) {
	const { G, s, gx, gy } = barGroup(canvas, box, keepOut);
	const px = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
	const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
	const rect = (r: { x: number; y: number; w: number; h: number }): BarRect => ({ x0: px(r.x), y0: py(r.y), x1: px(r.x + r.w), y1: py(r.y + r.h) });
	const disc = (x: number, y: number, r: number): BarDisc => ({ x: px(x), y: py(y), r: r * s * box.scale });
	return {
		buy: rect(G.BUY),
		panel: rect(G.PANEL),
		discs: [disc(G.SPIN.x, G.SPIN.y, G.SPIN.r), disc(G.AUTO.x, G.AUTO.y, G.SMALL_R), disc(G.TURBO.x, G.TURBO.y, G.SMALL_R)],
	};
}

/**
 * The autoplay panel's round counts, in the order the panel lays them out
 * (MummyBar filters them against state-shared's AUTO_SPINS_TEXT_OPTION_MAP).
 * The rules page's controls guide reads its "from … up to …" range from here.
 */
export const AUTO_ROUNDS = ['∞', '10', '25', '50', '100', '250', '500', '1000'] as const;
