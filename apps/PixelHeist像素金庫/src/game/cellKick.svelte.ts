import { untrack } from 'svelte';
import { SvelteMap } from 'svelte/reactivity';
import { BOARD_DIMENSIONS } from './constants';

/**
 * The loot feels what happens next to it: a charge going off, a key striking, a vault slamming. The symbol is pressed flat
 * and hops (SymbolSprite draws it): `power` 0..1, `dx` -1..1 which way it is thrown. Tiles (W, vaults) only rattle.
 */
export type Kick = { at: number; dx: number; power: number };
export const cellKicks = new SvelteMap<string, Kick>();

const PRESS = 70;
const AIR = 250;
export const KICK_MS = PRESS + AIR + 130;

export const kickCell = (reel: number, row: number, { dx = 0, power = 1, at = performance.now() }: Partial<Kick> = {}) => {
	if (reel < 0 || reel >= BOARD_DIMENSIONS.x || row < 1 || row > BOARD_DIMENSIONS.y) return;
	const key = `${reel}:${row}`;
	// called from effects (SymbolWinAnim): they must not depend on what they write here
	const last = untrack(() => cellKicks.get(key));
	// still going from the last one: a second knock in the same moment adds nothing
	if (last && Math.abs(at - last.at) < 160) return;
	cellKicks.set(key, { at, dx, power });
};
/** everything within `reach` cells of a blast, the nearer the sooner and the harder */
export const kickAround = (reel: number, row: number, { power = 1, reach = 1.5, at = performance.now(), speed = 1 } = {}) => {
	for (let r = 0; r < BOARD_DIMENSIONS.x; r++)
		for (let c = 1; c <= BOARD_DIMENSIONS.y; c++) {
			const far = Math.hypot(r - reel, (c - row) * 0.8);
			if (far < 0.1 || far > reach) continue;
			kickCell(r, c, { dx: Math.sign(r - reel) * Math.min(1, Math.abs(r - reel)), power: power * (1 - (0.65 * far) / (reach + 0.5)), at: at + (far * 45) / speed });
		}
};

/** ms into the knock: where the symbol is (art px) and how far into its landing act's first, flat drawings (-1: none) */
export const kickPose = (t: number, { dx, power }: Kick, tile: boolean) => {
	if (t < 0 || t >= KICK_MS) return null;
	if (tile) return { x: t < 240 ? Math.round(dx * 2 * Math.cos(t / 26) * (1 - t / 240)) : 0, y: t < 50 ? 1 : 0, act: -1 };
	const u = (t - PRESS) / AIR;
	const air = u > 0 && u < 1;
	return {
		x: air ? Math.round(dx * 5 * power * Math.sin(Math.PI * u)) : 0,
		y: air ? Math.round(-(4 + 12 * power) * 4 * u * (1 - u)) : 0,
		act: t < PRESS ? t * 0.8 : u >= 1 ? (t - PRESS - AIR) * 1.4 : -1,
	};
};
