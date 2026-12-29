/**
 * The painted UI kit (new-games/tunnel-teller/art/2026-12-03-ui-kit; Stone 12-03 「都換 我要專業專案的水準」).
 * Nine-slice insets in texture pixels [left, top, right, bottom] (the 55 % webp in static/assets/tunnel/ui):
 * corners and end caps keep their drawn size, the timber between them stretches.
 */
export const UI_SLICE = {
	ttUiConsole: [82, 66, 82, 66],
	ttUiFrame: [99, 88, 99, 88],
	ttUiBetBox: [69, 27, 69, 27],
	ttUiBetBoxLit: [69, 27, 69, 27],
	ttUiBuy: [88, 88, 88, 88],
	ttUiBuyHover: [88, 88, 88, 88],
	ttUiHeader: [99, 0, 99, 0],
	ttUiBonusBack: [99, 99, 99, 99],
	ttUiShelf: [77, 0, 77, 0],
	ttUiTrough: [82, 0, 82, 0],
	ttUiTroughFill: [82, 0, 82, 0],
	ttUiPromptTag: [82, 165, 82, 66],
	ttUiTicket: [72, 66, 72, 66],
	ttUiOpt: [52, 52, 52, 52],
	ttUiOptHover: [52, 52, 52, 52],
	ttUiOptOn: [52, 52, 52, 52],
	// 12-11 overhaul (art/2026-12-11-overhaul respins-plaque-a, the red enamel field): RESPINS at 1 and 0
	ttUiRespinsDanger: [34, 30, 34, 30],
} as const satisfies Record<string, readonly [number, number, number, number]>;
export type UiPart = keyof typeof UI_SLICE;
