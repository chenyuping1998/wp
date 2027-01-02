import { frameActMs } from './symbolFrameAct';

// Spread the 20 cells over 13 seconds. Jump seven places each beat so neighbouring
// loot takes turns. Two beats exceed the longest act. The shared clock wraps at 520 s.
const BEAT = 650;
const CYCLE = 20 * BEAT;
export const idleSlot = (reel: number, row: number) => ((reel * 4 + row - 1) * 7) % 20;
export const idleActMs = (name: string) => frameActMs(name + '_idle');
const REST = { actT: -1 };

export const symbolIdleFrame = (name: string, t: number, slot: number, act = true) => {
	if (!act) return REST;
	const elapsed = (t % CYCLE + CYCLE - slot * BEAT) % CYCLE;
	return elapsed < idleActMs(name) ? { actT: elapsed } : REST;
};
