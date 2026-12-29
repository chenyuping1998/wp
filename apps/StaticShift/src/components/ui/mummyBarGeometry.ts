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
const Y = (y1080: number) => y1080 - 1080; // design y (1080 box) -> group y
type Cell = { x: number; w: number };
// 2026-12-09 (Stone: 「照相撲猴重排」, the layout Sumo Monkey passed review with 12-03): one console across the whole
// group under the board, every figure on its own labelled plate - BALANCE, WIN (always there), the game's message line,
// BET - with − and + either side of BET; the buy tile left the bar and hangs beside the board as a sign (ui/BuySign.svelte)
// on a wide screen. The console is the bet box's dark slate in its bolted mustard frame, the plates the cream enamel
// sign (both 12-06 hand-drawn parts). Upright the buy tile stays in the round-controls row, − and + flank Spin, and
// the console holds menu, BALANCE, WIN, BET (as Starboard Sweetheart's 12-07 portrait).
export const WIDE = {
	W: 1600,
	BUY: null as null | { x: number; y: number; w: number; h: number; r: number },
	PANEL: { x: 0, y: Y(898), w: 1600, h: 142, r: 16 },
	MID: Y(969),
	MENU_X: 64,
	MENU_R: 40,
	CELL_Y: Y(912),
	CELL_H: 114,
	BAL: { x: 116, w: 276 } as Cell,
	WIN: { x: 402, w: 214 } as Cell,
	MSG: { x: 626, w: 288 } as Cell | null,
	BET: { x: 1004, w: 204 } as Cell,
	DEC: { x: 959, y: Y(969) },
	INC: { x: 1253, y: Y(969) },
	STEP_R: 36,
	LABEL: 30,
	VALUE: 40,
	SPIN: { x: 1402, y: Y(969), r: 96 },
	AUTO: { x: 1550, y: Y(926) },
	TURBO: { x: 1550, y: Y(1008) },
	SMALL_R: 34,
	AUTOPANEL: { x: 1100, y: Y(594) },
	MENU_X0: 0,
};
export const PORTRAIT = {
	W: 1040,
	BUY: { x: 20, y: -386, w: 156, h: 154, r: 20 } as null | { x: number; y: number; w: number; h: number; r: number },
	PANEL: { x: 0, y: -156, w: 1040, h: 132, r: 16 },
	MID: -90,
	MENU_X: 54,
	MENU_R: 44,
	CELL_Y: -149,
	CELL_H: 118,
	BAL: { x: 104, w: 322 } as Cell,
	WIN: { x: 434, w: 262 } as Cell,
	MSG: null as Cell | null,
	BET: { x: 704, w: 326 } as Cell,
	DEC: { x: 318, y: -309 },
	INC: { x: 722, y: -309 },
	STEP_R: 52,
	LABEL: 36,
	VALUE: 50,
	SPIN: { x: 520, y: -309, r: 122 },
	AUTO: { x: 852, y: -309 },
	TURBO: { x: 974, y: -309 },
	SMALL_R: 52,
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

/** The bar's pieces in screen px: buy tile (upright only), console, and Spin / Auto Spin / Turbo / − / +. */
export function barShapes(canvas: Size, box: Box) {
	const { G, s, gx, gy } = barGroup(canvas, box);
	const px = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
	const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
	const rect = (r: { x: number; y: number; w: number; h: number }): BarRect => ({ x0: px(r.x), y0: py(r.y), x1: px(r.x + r.w), y1: py(r.y + r.h) });
	const disc = (x: number, y: number, r: number): BarDisc => ({ x: px(x), y: py(y), r: r * s * box.scale });
	return {
		// a wide screen's buy sign hangs beside the board (ui/BuySign.svelte), not on the bar
		buy: G.BUY ? rect(G.BUY) : null,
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
