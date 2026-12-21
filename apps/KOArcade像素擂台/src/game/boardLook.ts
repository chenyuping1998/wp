/**
 * Board / small-win look (12-02 trial; audit new-games/hairpin-heat/qa/1202-vs-bounty/REPORT.md item 3-4:
 * the most common win reads weakly because the board is pale and a "dimmed" cell is only made 38 % transparent
 * over the cream panel, so it turns khaki instead of dark. Bounty does the same thing over a navy panel.)
 *
 *   v8  as published: pastel cards, cream panel, dim = alpha 0.38 + asphalt tint
 *   a   resting board unchanged; while a win is shown the other cells are tinted dark (opaque) and a dark
 *       scrim covers the panel, so the lit cells and the line stand on a dark board
 *   b   resting board dark too: deep cards (cards_dark/, art/2026-12-02-board-look/recolor_cards.py) on an
 *       asphalt panel; while a win is shown the other cells are tinted near-black (opaque) with the scrim, as in a.
 *       (First try kept the v8 dim: 38 % of a deep card over the grey panel came out LIGHTER than a resting card.)
 *
 * Stone 12-02 picked **b** (問答, out/look_trial_*.jpg). `?board=v8` / `?board=a` in the dev build still shows the
 * others for side-by-side films; a production build always uses DEFAULT_LOOK.
 */
export type BoardLook = 'v8' | 'a' | 'b';

export const DEFAULT_LOOK: BoardLook = 'b';

const devLook = (): BoardLook | null => {
	if (!import.meta.env.DEV || typeof window === 'undefined') return null;
	const v = new URLSearchParams(window.location.search).get('board');
	return v === 'a' || v === 'b' || v === 'v8' ? v : null;
};

export const boardLook: BoardLook = devLook() ?? DEFAULT_LOOK;

/** how a cell that is not part of the shown win stands down */
export const DIM_LOOK: Record<BoardLook, { alpha: number; tint: number }> = {
	v8: { alpha: 0.38, tint: 0x5d6474 },
	a: { alpha: 1, tint: 0x3a404c },
	b: { alpha: 1, tint: 0x4a5060 },
};

/** a, b: the scrim over the panel while a win is shown (the seams between cards go dark with the cells) */
export const WIN_SCRIM = { color: 0x15181e, alpha: 0.82, fade: 0.14 };
export const winScrimOn = boardLook === 'a' || boardLook === 'b';

/** b: the cream panel multiplied down to asphalt, contour lines kept; the backing rect behind it */
export const DARK_PANEL_TINT = 0x56606e;
export const DARK_BACKING = 0x2a2e36;
