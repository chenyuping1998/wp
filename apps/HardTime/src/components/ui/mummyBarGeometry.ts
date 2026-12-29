/**
 * Bet bar v3 (MummyBar.svelte) geometry, shared with the cast's placement
 * (game/castPlacement.ts) so the figure stands clear of the very shapes the
 * bar draws. Hard Time (2026-11-12): Pickle Panic's copy unchanged, which took
 * it from Hypno Monkey's (wp-hypno 71566881), which took it from Mummy
 * Mayhem's bar and added where the group stands (barGroup) and its pieces in
 * screen px.
 */

// ── geometry (group units; the group's floor is the box floor) ─────────────
//
// WIDE is the reference measured. PORTRAIT is not a scaled copy of it: scaled
// to a phone's width the small round buttons came out ~17 CSS px across, far
// under a comfortable touch target, so on a tall box the console keeps the
// bottom row (menu, balance, bet, stepper) and the round controls get a row
// of their own above it, at sizes a thumb can hit.
const Y = (y1080: number) => y1080 - 1080; // design y (1080 box) -> group y
export const WIDE = {
	W: 1528,
	BUY: { x: 0, y: Y(882), w: 174, h: 172, r: 22 },
	// change inmate (2026-12-23): over the buy tile, on its centre line
	INMATE: { x: 87, y: Y(798), w: 132 },
	PANEL: { x: 200, y: Y(898), w: 1328, h: 142, r: 16 },
	MID: Y(969),
	MENU_X: 264,
	BAL_X: 324,
	// 12-07 (Poor bet UI bar, house-rules D10): WIN always shows, its left edge at WIN_X from BAL_X unless BALANCE
	// runs past it; captions 30 / 36 (CAPTION); BET box 196 wide (was 934 / 164) for EINSATZ / APUESTA
	WIN_X: 300,
	CAPTION: 30,
	BETBOX: { x: 920, y: Y(914), w: 196, h: 110, r: 8 },
	CHEV_X: 1152,
	SPIN: { x: 1314, y: Y(969), r: 96 },
	AUTO: { x: 1462, y: Y(926) },
	TURBO: { x: 1462, y: Y(1008) },
	SMALL_R: 34,
	AUTOPANEL: { x: 1040, y: Y(554) }, // Hard Time: 40 up, the panel now carries its plate rim
	MENU_X0: 200,
};
export const PORTRAIT = {
	W: 1040,
	BUY: { x: 30, y: -386, w: 156, h: 154, r: 20 },
	// change inmate: in the controls row, between the buy tile and Spin
	INMATE: { x: 291, y: -309, w: 142 },
	PANEL: { x: 0, y: -156, w: 1040, h: 132, r: 16 },
	MID: -90,
	MENU_X: 62,
	BAL_X: 120,
	WIN_X: 290,
	CAPTION: 36,
	// 12-07: 36 px captions need a wider BET box (APUESTA / EINSATZ)
	BETBOX: { x: 612, y: -146, w: 204, h: 110, r: 8 },
	CHEV_X: 876,
	SPIN: { x: 520, y: -309, r: 122 },
	AUTO: { x: 800, y: -309 },
	TURBO: { x: 952, y: -309 },
	SMALL_R: 50,
	AUTOPANEL: { x: 276, y: -760 },
	MENU_X0: 0,
};

type Box = { width: number; height: number; scale: number };
type Size = { width: number; height: number };

/**
 * Where the bar's group stands in the standard box: centred, scaled down only
 * if the box is too narrow for it. Its floor is the SCREEN's bottom —
 * the box's floor plus the spare under a letterboxed box (16:10, phones) —
 * where the template used the box's floor and left a band of empty ground
 * under the console on any screen taller than the box.
 */
export function barGroup(canvas: Size, box: Box) {
	const portrait = box.height > box.width;
	const G = portrait ? PORTRAIT : WIDE;
	const s = Math.min(1, (box.width - 32) / G.W);
	const spareY = Math.max(0, (canvas.height / box.scale - box.height) / 2);
	return { portrait, G, s, gx: box.width / 2 - (G.W / 2) * s, gy: box.height + spareY - (portrait ? 16 : 0) };
}

export type BarRect = { x0: number; y0: number; x1: number; y1: number };
export type BarDisc = { x: number; y: number; r: number };

/** The bar's pieces in screen px: buy tile, console, and Spin / Auto Spin / Turbo. */
export function barShapes(canvas: Size, box: Box) {
	const { G, s, gx, gy } = barGroup(canvas, box);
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
