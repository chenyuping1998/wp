import type { CastWho } from './castActs';

/**
 * The host on a full-screen moment (components/Win.svelte, FeaturePanel.svelte): a second, bigger figure in canvas px.
 *
 *  - landscape (`hostBeside`): at the right, cut by the bottom edge; the words get everything left of `left`;
 *  - portrait (`hostBelow`): under the plates, waist up, cut by the bottom edge;
 *  - portrait card (`hostBehind`): looks over the card's top edge.
 *
 * `reach` is as far as its clips go towards the words (rig units, measured with castSpine43.ts `measureClip`); a clip that
 * goes further makes the figure step back (CastRig's `room`), so it never comes over a title or an amount. On the other
 * side only `keep` has to be on the screen: a wing may leave it.
 */
type Shape = { reach: number; keep: number; crown: number; top: number };
const HOST: Record<CastWho, Shape> = {
	auctioneer: { reach: 820, keep: 500, crown: 1500, top: 1640 },
	swan: { reach: 760, keep: 440, crown: 1460, top: 1550 },
};
type Canvas = { width: number; height: number };
export type HostStand = { x: number; y: number; scale: number; room: number };

/** share of the figure under the bottom edge */
const CUT = 0.1;
export const hostBeside = (who: CastWho, canvas: Canvas): HostStand & { left: number } => {
	const { reach, keep, crown } = HOST[who];
	// a pop-out window needs its width for the words
	const share = canvas.height < 300 ? 0.33 : 0.46;
	const scale = Math.min((canvas.height * 0.85) / (crown * (1 - CUT)), (canvas.width * share) / (reach + keep));
	const x = canvas.width - keep * scale;
	return { x, y: canvas.height + CUT * crown * scale, scale, room: reach, left: x - reach * scale };
};

/** the words' share of the width on a feature's card, where the swan stands beside it */
export const cardShare = (canvas: Canvas) => (canvas.height > canvas.width ? 1 : hostBeside('swan', canvas).left / canvas.width);

const WAIST = 0.62;
export const hostBelow = (who: CastWho, canvas: Canvas): HostStand & { top: number } => {
	const { top } = HOST[who];
	const scale = (canvas.height * 0.4) / (top * WAIST);
	return { x: canvas.width / 2, y: canvas.height + top * (1 - WAIST) * scale, scale, room: Infinity, top: canvas.height * 0.6 };
};

export const hostBehind = (who: CastWho, canvas: Canvas, edge: number, space: number): HostStand & { shown: number } => {
	const { top, reach } = HOST[who];
	const scale = Math.min(space / (top * WAIST), (canvas.width * 1.05) / (reach * 2));
	return { x: canvas.width / 2, y: edge + top * (1 - WAIST) * scale, scale, room: Infinity, shown: top * WAIST * scale };
};
