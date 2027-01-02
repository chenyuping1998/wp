import type { CaperFx } from './caperFx';

/** What a symbol lets off over the board, on its act's own ms (game/symbolFrameAct.ts), in art px from the cell's middle. */
export type Blast = { name: CaperFx; at: number; x: number; y: number; /** how hard the cells next to it are knocked, 0..1 */ shake?: number };
const WIN: Record<string, readonly Blast[]> = {
	H1: [{ name: 'coins', at: 975, x: 0, y: -2, shake: 0.7 }], // the last bar comes down on the stack
	H2: [{ name: 'shards', at: 900, x: 0, y: 2, shake: 0.9 }], // the point drives into the card
	H3: [{ name: 'puff', at: 180, x: 0, y: -8, shake: 0.4 }], // the face springs off
	L4: [{ name: 'clash', at: 935, x: 0, y: 2, shake: 0.6 }],
	W: [{ name: 'puff', at: 150, x: 0, y: -2, shake: 0.5 }],
};
/** the thief is seen and is gone */
const LAND: Record<string, readonly Blast[]> = { W: [{ name: 'puff', at: 720, x: 0, y: -4 }] };
export const blastsOf = (art: string, phase: 'win' | 'land'): readonly Blast[] => (phase === 'win' ? WIN : LAND)[art] ?? [];
