/**
 * The painted UI kit (new-games/yacht-party/art/2026-12-06-batch-b, installed by design/install_batch_b.py at the sizes
 * the kit it replaced had, nothing in a texture stretched). Nine-slice insets in texture pixels [left, top, right,
 * bottom] (static/assets/yacht/ui): corners and end caps keep their drawn size, the plain run between them stretches.
 * The installer prints the insets each texture needs (its drawn ends' reach / 0.94); copy them here when it does.
 */
export const UI_SLICE = {
	ypUiConsole: [131, 66, 128, 66],
	ypUiFrame: [99, 88, 99, 88],
	ypUiBetBox: [69, 30, 69, 30],
	ypUiBetBoxLit: [69, 30, 69, 30],
	ypUiBuy: [88, 88, 88, 88],
	ypUiBuyHover: [88, 88, 88, 88],
	ypUiHeader: [99, 0, 99, 0],
	ypUiBonusBack: [99, 99, 99, 139],
	ypUiShelf: [77, 0, 77, 0],
	ypUiTrough: [82, 0, 82, 0],
	ypUiTroughFill: [82, 0, 82, 0],
	ypUiPromptTag: [144, 181, 142, 66],
	ypUiTicket: [73, 66, 73, 66],
	ypUiOpt: [52, 52, 52, 52],
	ypUiOptHover: [52, 52, 52, 52],
	ypUiOptOn: [52, 52, 52, 52],
	// art batch C (design/install_batch_c.py, art_batch_c_1208.json): the rope cell frames and the RESPINS plates
	ypCellFrame: [89, 85, 86, 84],
	ypCellFrameLit: [89, 85, 86, 84], // registered, not drawn (assets.ts later: 'unused')
	ypCellFrameWide: [73, 63, 71, 63],
	ypRespinsPlateCoral: [64, 0, 64, 0],
	ypRespinsPlateNavy: [64, 0, 64, 0],
} as const satisfies Record<string, readonly [number, number, number, number]>;
export type UiPart = keyof typeof UI_SLICE;
