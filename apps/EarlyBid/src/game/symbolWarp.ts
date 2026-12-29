import { FLOW_WARP } from './flowWarpSymbols';
import { warpAt, warpPair, type Packed, type Warp } from './flowWarp';
import { actFrameAt, actTimeline } from './symbolFrameAct';

/**
 * What an act shows at a moment: ONE drawing, bent toward its neighbour as the swap comes up, and never standing still in
 * between: a long hold gives a little toward the next drawing and back, so the bird beats its wings and the vase trembles
 * where v3 showed a still.
 */
export type ActDraw = {
	/** null: the symbol's own resting picture (the first and the last frames of an act) */
	key: string | null;
	scale: number;
	warp: Warp | null;
};

/** frames spent bending at either end of a drawing's hold */
const TRAVEL = 5;
const FLUTTER = { frames: 7, amount: 0.16 };

type Acts = Record<string, readonly (Packed | null)[]>;
const ACTS = FLOW_WARP.acts as unknown as Acts;
const size = (i: number, last: number): readonly [number, number] =>
	i === 0 || i === last ? [FLOW_WARP.rest, FLOW_WARP.rest] : [FLOW_WARP.size, FLOW_WARP.size];

export const actDrawAt = (assetKey: string, ms: number | undefined): ActDraw | null => {
	const now = actFrameAt(assetKey, ms);
	if (!now) return null;
	const { spec, at } = now;
	const holds = actTimeline(spec);
	const last = holds.length - 1;
	const w = warpAt(holds, at, TRAVEL);
	const pairs = ACTS[spec.keys[0].split('_')[1]] ?? [];
	const bend = (i: number, side: 'fwd' | 'back', amount: number): Warp | null => {
		const packed = pairs[i];
		if (!packed || amount < 1e-3) return null;
		const pair = warpPair(packed, size(i, last), size(i + 1, last));
		return { grid: side === 'fwd' ? pair.fwd : pair.back, amount };
	};
	let warp: Warp | null = null;
	if (w.pair >= 0) warp = bend(w.pair, w.side, w.amount);
	else if (w.index > 0 && w.index < last) {
		const still = holds[w.index] - 2 * TRAVEL;
		const into = at - holds.slice(0, w.index).reduce((sum, hold) => sum + hold, 0) - TRAVEL;
		const beats = Math.max(1, Math.round(still / FLUTTER.frames));
		warp = bend(w.index, 'fwd', (FLUTTER.amount * (1 - Math.cos((Math.PI * 2 * beats * into) / still))) / 2);
	}
	const rest = w.index === 0 || w.index === last;
	return { key: rest ? null : spec.keys[w.index - 1], scale: rest ? 1 : spec.scale, warp };
};
