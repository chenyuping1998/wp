import type { SymbolName } from './types';

/** Individual schedules; cell offsets prevent a whole board acting together. */
export const SYMBOL_IDLE: Record<SymbolName, { period: number; duration: number; frames: boolean }> = {
	// premiums, guests, WILD and scatters play their drawn eight as their idle (C1b); the royals breathe and sparkle
	H1: { period: 6100, duration: 920, frames: true },
	H2: { period: 6900, duration: 920, frames: true },
	H3: { period: 7300, duration: 1000, frames: true },
	H4: { period: 6500, duration: 1000, frames: true },
	F: { period: 5600, duration: 960, frames: true },
	W: { period: 5700, duration: 900, frames: true },
	S1: { period: 6300, duration: 960, frames: true },
	S2: { period: 6600, duration: 960, frames: true },
	L1: { period: 5400, duration: 1050, frames: false },
	L2: { period: 5900, duration: 1150, frames: false },
	L3: { period: 6700, duration: 1250, frames: false },
	L4: { period: 6200, duration: 1100, frames: false },
	L5: { period: 7000, duration: 1200, frames: false },
};

export const symbolIdleAge = (name: SymbolName, now: number, reel: number, row: number) => {
	const spec = SYMBOL_IDLE[name];
	const age = ((now + reel * 997 + row * 1663) % spec.period + spec.period) % spec.period;
	return age < spec.duration ? age : -1;
};
