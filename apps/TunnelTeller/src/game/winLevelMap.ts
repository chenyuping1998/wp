import config from './config';
import { TIMING } from './refTiming';

/**
 * The five win levels the maths writes into setWin / freeSpinEnd (`winLevel`):
 * 1 an ordinary win, then BIG / SUPER / MEGA / EPIC from the thresholds in
 * game_config.py (config.winLevels, in bet multiples). The big-win screen counts
 * up from zero through every tier it passes (TIMING.bigWin).
 */
export type WinLevel = 1 | 2 | 3 | 4 | 5;
export type WinTier = { level: WinLevel; alias: 'win' | 'big' | 'super' | 'mega' | 'epic'; from: number; run: number; hold: number; art: string };

const ALIASES = ['big', 'super', 'mega', 'epic'] as const;

export const winTiers: WinTier[] = config.winLevels.map((from, i) => ({
	level: (i + 2) as WinLevel,
	alias: ALIASES[i],
	from,
	run: TIMING.bigWin.run[i],
	hold: TIMING.bigWin.hold[i],
	art: `ttWinTier${i + 2}`,
}));

export const isBigWinLevel = (level: number) => level >= 2;

/** Recorded compound win: its opening BIG count is 3 s; a stand-alone BIG is 2 s.
 * Keep this schedule shared by picture, audio and the book handler. */
export const presentationTiers = (level: number) => winTiers.filter((tier) => tier.level <= level).map((tier, i) => ({
	...tier, run: tier.run + (i === 0 && level > 2 ? 1 : 0),
}));
export const bigWinDuration = (level: number) => {
	const tiers = presentationTiers(level);
	return tiers.reduce((total, tier) => total + tier.run, 0) + (tiers.at(-1)?.hold ?? 0) + TIMING.bigWin.end;
};
