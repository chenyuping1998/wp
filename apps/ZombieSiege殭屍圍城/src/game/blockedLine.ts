import config from './config';
import type { Position, RawSymbol } from './types';

/**
 * The zombie that stands in the way of a line: two matching symbols (or WILD) from reel 1, then this zombie, then a
 * symbol that would have carried on. The first such line in the paylines' order; null when there is none.
 * `board` is padded (row 1 = the first visible row).
 */
export const blockedZombie = (board: RawSymbol[][]): Position | null => {
	const wild = (name: string) => name === 'W' || name === 'SV';
	for (const line of Object.values(config.paylines as Readonly<Record<string, readonly number[]>>)) {
		const names = line.map((row, reel) => board[reel]?.[row + 1]?.name ?? '');
		if (names[2] !== 'Z') continue;
		const lead = [names[0], names[1]].filter((name) => !wild(name));
		if (lead.some((name) => name === 'Z' || name === 'S' || name !== lead[0])) continue;
		if (names[3] === 'Z' || names[3] === 'S') continue;
		if (lead.length && !wild(names[3]) && names[3] !== lead[0]) continue;
		return { reel: 2, row: line[2] + 1 };
	}
	return null;
};
