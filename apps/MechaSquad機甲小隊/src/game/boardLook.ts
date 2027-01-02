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
