/**
 * The spring a paying cell moves on: it crouches, jumps off the board and comes back down in two smaller hops. One curve for
 * every symbol, starting and ending exactly at rest; the symbol's own move (symbolWinMotion.ts) plays inside it. Only a symbol
 * without its drawn act needs it (components/SymbolWinAnim.svelte).
 */
export type CardBeat = { scaleX: number; scaleY: number; /** cell fractions, negative = up */ dy: number };

const REST: CardBeat = { scaleX: 1, scaleY: 1, dy: 0 };

// ms, x scale, y scale, lift
const KEYS: readonly (readonly [number, number, number, number])[] = [
	[0, 1, 1, 0],
	[100, 1.07, 0.88, 0.05],
	// wide enough to stand proud, not so wide that neighbours in a line cover each other's picture
	[240, 1.13, 1.27, -0.1],
	[380, 1.12, 1.08, -0.03],
	[520, 1.07, 1.16, -0.06],
	[650, 1.08, 1.04, 0],
	[760, 1.05, 1.08, -0.02],
	[900, 1, 1, 0],
];
export const CARD_BEAT_MS = KEYS[KEYS.length - 1][0];
/** the card is at its highest here: flashes and bursts are timed to it */
export const CARD_BEAT_PEAK_MS = 240;

const ease = (u: number) => u * u * (3 - 2 * u);

/** `amount` 1 = a lone small win; less when many cells pay at once, so a full board does not jump as one */
export const cardBeat = (ms: number, amount = 1): CardBeat => {
	if (!(ms > 0) || ms >= CARD_BEAT_MS) return REST;
	let i = 1;
	while (KEYS[i][0] < ms) i++;
	const a = KEYS[i - 1];
	const b = KEYS[i];
	const u = ease((ms - a[0]) / (b[0] - a[0]));
	const mix = (k: 1 | 2 | 3) => a[k] + (b[k] - a[k]) * u;
	return { scaleX: 1 + (mix(1) - 1) * amount, scaleY: 1 + (mix(2) - 1) * amount, dy: mix(3) * amount };
};

/** calm rule: three to five cells spring fully, a board full of them about half */
export const beatAmount = (litCells: number) => (litCells <= 5 ? 1 : Math.max(0.5, 1 - (litCells - 5) * 0.04));
