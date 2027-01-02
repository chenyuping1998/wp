import { FRAME_ACTS, frameActMs } from './symbolFrameAct';

/**
 * When a settled symbol plays its drawn idle (12-26). Only timing lives here: the movement is all in the drawings.
 * The acts are big, so the cycles stay long: with 20 cells two or three act at a time and the rest stand still;
 * survivors and the Scatter stir most often (every 6.5 s), the plain supplies least. Every cycle divides the shared 520 s clock.
 */
export type IdleFrame = { actT: number };
const CYCLE: Record<string, number> = {
	H1: 8000, H2: 8000, H3: 10400, H4: 10400,
	L1: 13000, L2: 13000, L3: 16250, L4: 16250,
	W: 8000, S: 6500,
	SVSH: 6500, SVCH: 6500, SVCR: 6500,
	ZO: 8000, ZC: 10400, ZJ: 10400,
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
