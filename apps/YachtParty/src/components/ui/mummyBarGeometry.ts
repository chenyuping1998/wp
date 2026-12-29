/**
 * Bet bar v3 (MummyBar.svelte) geometry, shared with the board layout
 * (game/stageLayout.ts) so the board and the cast stand clear of the very
 * shapes the bar draws. Pickle Panic (2026-11-10): taken from Hypno Monkey's
 * copy (wp-hypno 71566881), which took it from Mummy Mayhem's bar unchanged
 * and added where the group stands (barGroup) and its pieces in screen px.
 */

// ── geometry (group units; the group's floor is the box floor) ─────────────
//
// WIDE is the reference measured. PORTRAIT is not a scaled copy of it: scaled
// to a phone's width the small round buttons came out ~17 CSS px across, far
// under a comfortable touch target, so on a tall box the console keeps the
// bottom row (menu, balance, bet, stepper) and the round controls get a row
// of their own above it, at sizes a thumb can hit.
//
// 2026-12-07 (Stone picked "re-lay out like Sumo Monkey now"): Hairpin Heat's v13 bar, the
// same v3 layout as this one, came back "Poor bet UI bar" (12-06). Sumo Monkey's bar passed
// 12-03, so the console is now cells: every figure in its own labelled plate (BALANCE, WIN
// always shown, BET), − and + either side of BET, larger round buttons. Only the console's
// INSIDE moved: the buy tile, the console, Spin and the tops of every piece are where they
// were, so game/stageLayout.ts puts the board and the cast exactly where it did.
// Measured against Hairpin v14 / Sumo: new-games/yacht-party/qa/2026-12-07-bar-relayout/.
// Portrait keeps two rows (the board sits right on top of them): the round controls
// (buy, −, Spin, +, autoplay, turbo) over the console (menu, BALANCE, WIN, BET).
const Y = (y1080: number) => y1080 - 1080; // design y (1080 box) -> group y
type Cell = { x: number; w: number };
export const WIDE = {
	W: 1528,
	BUY: { x: 0, y: Y(882), w: 174, h: 172, r: 22 },
	PANEL: { x: 200, y: Y(898), w: 1328, h: 142, r: 16 },
	MID: Y(969),
	MENU_X: 258,
	MENU_R: 42,
	// the readout plates: one row inside the console
	CELL_Y: Y(914),
	CELL_H: 110,
	BAL: { x: 312, w: 284 } as Cell,
	WIN: { x: 606, w: 208 } as Cell,
	BET: { x: 908, w: 196 } as Cell,
	// − and + either side of BET, on the console's middle line
	DEC: { x: 860, y: Y(969) },
	INC: { x: 1150, y: Y(969) },
	STEP_R: 42,
	LABEL: 30,
	VALUE: 46,
	SPIN: { x: 1314, y: Y(969), r: 96 },
	AUTO: { x: 1462, y: Y(926) },
	TURBO: { x: 1462, y: Y(1008) },
	SMALL_R: 40,
	AUTOPANEL: { x: 1040, y: Y(594) },
	MENU_X0: 200,
};
export const PORTRAIT = {
	W: 1040,
	BUY: { x: 20, y: -386, w: 156, h: 154, r: 20 },
	PANEL: { x: 0, y: -156, w: 1040, h: 132, r: 16 },
	MID: -90,
	MENU_X: 54,
	MENU_R: 46,
	CELL_Y: -150,
	CELL_H: 120,
	BAL: { x: 108, w: 312 } as Cell,
	WIN: { x: 430, w: 270 } as Cell,
	BET: { x: 710, w: 318 } as Cell,
	// − and + flank Spin in the round-controls row (as Sumo's portrait does)
	DEC: { x: 318, y: -309 },
	INC: { x: 722, y: -309 },
	STEP_R: 56,
	LABEL: 36,
	VALUE: 58,
	SPIN: { x: 520, y: -309, r: 122 },
	AUTO: { x: 852, y: -309 },
	TURBO: { x: 974, y: -309 },
	SMALL_R: 56,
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

/** The bar's pieces in screen px: buy tile, console, and Spin / Auto Spin / Turbo / − / +. */
export function barShapes(canvas: Size, box: Box) {
	const { G, s, gx, gy } = barGroup(canvas, box);
	const px = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
	const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
	const rect = (r: { x: number; y: number; w: number; h: number }): BarRect => ({ x0: px(r.x), y0: py(r.y), x1: px(r.x + r.w), y1: py(r.y + r.h) });
	const disc = (x: number, y: number, r: number): BarDisc => ({ x: px(x), y: py(y), r: r * s * box.scale });
	return {
		buy: rect(G.BUY),
		panel: rect(G.PANEL),
		discs: [
			disc(G.SPIN.x, G.SPIN.y, G.SPIN.r),
			disc(G.AUTO.x, G.AUTO.y, G.SMALL_R),
			disc(G.TURBO.x, G.TURBO.y, G.SMALL_R),
			disc(G.DEC.x, G.DEC.y, G.STEP_R),
			disc(G.INC.x, G.INC.y, G.STEP_R),
		],
	};
}
