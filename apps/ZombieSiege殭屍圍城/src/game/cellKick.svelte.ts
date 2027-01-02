import { SvelteMap } from 'svelte/reactivity';
import { BOARD_DIMENSIONS } from './constants';

/**
 * What goes on over the board is felt by the symbols on it: a round going past, a zombie coming down on one, the cell next
 * door going off. The symbol is pressed flat and hops (SymbolSprite draws it): `power` 0..1, `dx` -1..1 which way it is
 * knocked. Half-length tiles (survivors, zombies, W) stay on their floor and are only pressed.
 */
export type Kick = { at: number; dx: number; power: number };
export const cellKicks = new SvelteMap<string, Kick>();

/** flat, off the card, down again flat, still */
const UP = 80;
const AIR = 270;
const END = UP + AIR + 130;
export const KICK_MS = END;

export const kickCell = (reel: number, row: number, kick: { dx?: number; power?: number; delay?: number } = {}) => {
	if (reel < 0 || reel >= BOARD_DIMENSIONS.x || row < 1 || row > BOARD_DIMENSIONS.y) return;
	const { dx = 0, power = 1, delay = 0 } = kick;
	const key = `${reel}:${row}`;
	const at = performance.now() + delay;
	const last = cellKicks.get(key);
	// still going from the last one: a second knock in the same moment adds nothing
	if (last && Math.abs(at - last.at) < 160) return;
	cellKicks.set(key, { at, dx, power });
};
export const clearKicks = () => cellKicks.clear();

/** ms into the knock: where the symbol is (art px) and how far into its landing act's first, flat drawings (-1: none) */
export const kickPose = (t: number, { dx, power }: Kick, grounded: boolean) => {
	if (t < 0 || t >= END) return null;
	if (grounded) return { x: t < 260 ? Math.round(dx * 2 * Math.cos(t / 28) * (1 - t / 260)) : 0, y: 0, act: power > 0.4 && t < 230 ? t : -1 };
	const u = (t - UP) / AIR;
	const high = 5 + 11 * power;
	const air = u > 0 && u < 1;
	return {
		x: air ? Math.round(dx * 5 * power * Math.sin(Math.PI * u) * 2) / 2 : 0,
		y: air ? Math.round(-high * 4 * u * (1 - u) * 2) / 2 : 0,
		act: t < UP ? t * 0.8 : u >= 1 ? (t - UP - AIR) * 1.4 : -1,
	};
};
