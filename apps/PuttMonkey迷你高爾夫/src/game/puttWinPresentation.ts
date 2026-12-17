/** Shared by the live board and the animation review. Coordinates are cells.
 * Ways wins branch to every paying cell; no arbitrary payline is invented. */
export type WinCell = { reel: number; row: number };
export const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
export const ease = (v: number) => { const u = clamp01(v); return u * u * (3 - 2 * u); };

export function validWinCells(positions: WinCell[], reels: number, rows: number): WinCell[] {
	const unique = new Map<string, WinCell>();
	for (const p of positions) {
		if (Number.isInteger(p.reel) && Number.isInteger(p.row) && p.reel >= 0 && p.reel < reels && p.row >= 1 && p.row <= rows)
			unique.set(`${p.reel},${p.row}`, p);
	}
	return [...unique.values()];
}
