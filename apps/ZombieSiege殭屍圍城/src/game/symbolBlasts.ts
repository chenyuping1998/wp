import type { SiegeFx } from './siegeFx';

/**
 * What a symbol lets off in its win act, on the act's own ms (game/symbolFrameAct.ts) and in art px from the cell's
 * middle: the picture for the sound in landCues.ts WINS. The small bits it throws are in symbolBits.ts.
 */
export type Blast = { name: SiegeFx; at: number; x: number; y: number; /** how hard the cells next to it are knocked, 0..1 */ shake?: number };
const BLASTS: Record<string, readonly Blast[]> = {
	H1: [{ name: 'mzShotgun', at: 890, x: 22, y: -14, shake: 1 }], // goes off
	H2: [{ name: 'hearts', at: 240, x: 0, y: 12 }], // the lid is up
	H3: [{ name: 'soup', at: 240, x: 0, y: -14, shake: 0.7 }], // and here
	H4: [{ name: 'call', at: 280, x: 4, y: 14, shake: 0.4 }], // the radio rings
	L1: [{ name: 'fizz', at: 610, x: 0, y: -16, shake: 0.8 }], // shaken, goes up
	L2: [{ name: 'cereal', at: 300, x: 0, y: -12, shake: 0.5 }],
	L3: [{ name: 'zap', at: 530, x: 0, y: -28, shake: 0.9 }], // the two meet
	W: [{ name: 'goo', at: 560, x: 0, y: 18, shake: 0.5 }],
	S: [{ name: 'flare', at: 560, x: 0, y: -8, shake: 0.8 }], // up it goes: the night is coming
};
export const blastsOf = (art: string): readonly Blast[] => BLASTS[art] ?? [];
