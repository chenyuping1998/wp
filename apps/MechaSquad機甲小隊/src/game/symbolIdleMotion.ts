import { FRAME_ACTS, frameActMs } from './symbolFrameAct';

/**
 * When a settled symbol plays its drawn idle (12-26). Only timing lives here: the movement is all in the drawings.
 * The cycles are long: on 25 cells one or two act at a time and the rest stand still; cores and the Scatter stir most
 * often. Every cycle divides the shared 520 s clock.
 */
export type IdleFrame = { actT: number };
const CYCLE: Record<string, number> = {
	H1: 10400, H2: 10400, H3: 13000, H4: 13000, H5: 13000,
	L1: 20000, L2: 20000, L3: 26000, L4: 26000,
	W: 13000, S: 8000, CORE: 6500,
};
const TAU = Math.PI * 2;
const REST: IdleFrame = { actT: -1 };

export const idleActMs = (name: string) => (FRAME_ACTS[`${name}_idle`] ? frameActMs(`${name}_idle`) : 0);

export const symbolIdleFrame = (name: string, t: number, phase: number, act = true): IdleFrame => {
	const cycle = CYCLE[name];
	if (!cycle || !act) return REST;
	const c = (((t + (phase / TAU) * cycle) % cycle) + cycle) % cycle;
	return c < idleActMs(name) ? { actT: c } : REST;
};
