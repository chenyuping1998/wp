import { SWAN_WARP } from './flowWarpSwan';
import { warpPair, type Packed, type Warp } from './flowWarp';

/**
 * How awake she is, as one number: 0 and 1 are the two ends of a sleeping breath, 2 one eye open, 3 her head half up,
 * 4 awake, 5 her wing at the paddle. In between, the nearer drawing is bent toward the other (flowWarp.ts), so lifting
 * her head is a movement and not four pictures.
 */
const POSES = ['sleep1', 'sleep2', 'stir1', 'stir2', 'awake', 'raise'] as const;
export const AWAKE = 4;
export const PADDLE_UP = 5;
const SIZE = [768, 1024] as const;

export const swanDraw = (wake: number): { pose: (typeof POSES)[number]; warp: Warp | null } => {
	const at = Math.max(0, Math.min(POSES.length - 1, wake));
	const i = Math.min(POSES.length - 2, Math.floor(at));
	const f = at - i;
	const back = f >= 0.5;
	const amount = back ? 1 - f : f;
	const packed = (SWAN_WARP as unknown as Record<string, Packed>)[`${POSES[i]}>${POSES[i + 1]}`];
	const pair = amount > 1e-3 ? warpPair(packed, SIZE, SIZE) : null;
	return { pose: POSES[back ? i + 1 : i], warp: pair ? { grid: back ? pair.back : pair.fwd, amount } : null };
};

/** the breath of a swan nobody disturbs */
export const DOZE_MS = 3250;
export const doze = (ms: number) => 0.5 - 0.5 * Math.cos((Math.PI * 2 * (ms % DOZE_MS)) / DOZE_MS);
