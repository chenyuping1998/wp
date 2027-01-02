import type { RawSymbol } from './types';

/** The three zombies are one symbol (Z) in the math: each cell is dealt a look once, before the reels carry it. */
const LOOKS = ['ZO', 'ZC', 'ZJ'] as const;

const MOAN_CUES = { ZO: 'zombie_moan', ZC: 'zombie_moan_clerk', ZJ: 'zombie_moan_jogger' } as const;

export const zombieMoanCue = (look: RawSymbol['look']) => MOAN_CUES[look ?? 'ZO'];

export const dealZombieLooks = (board: readonly (readonly RawSymbol[])[], random: () => number): RawSymbol[][] => {
	let next = Math.floor(random() * LOOKS.length);
	return board.map((reel) =>
		reel.map((cell) => {
			if (cell.name !== 'Z') return { ...cell };
			// neighbours never wear the same one twice running
			next = (next + 1 + (random() < 0.4 ? 1 : 0)) % LOOKS.length;
			return { ...cell, look: LOOKS[next] };
		}),
	);
};
