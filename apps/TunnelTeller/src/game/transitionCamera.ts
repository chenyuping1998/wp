import { easeOutCubic } from './clock.svelte';
import { TIMING } from './refTiming';

/**
 * Into the BONUS, after the swap: the camera pulls back out of the vault doorway to the game's own framing
 * (the reference's "white, then the destination pulled back into view"). Since 12-14 the smoke breaks open
 * straight onto the live stage, so the pull-back is a camera on the stage itself (Game.svelte), not on a
 * filmed copy of the plate. Returns the zoom and the screen point it is about, or null when the stage is at rest.
 */
export const vaultPullBack = (
	tr: { dir: string; start: number } | null | undefined,
	now: number,
	canvas: { width: number; height: number },
) => {
	if (!tr || tr.dir !== 'toBonus') return null;
	const E = TIMING.transition.entry;
	const t = (now - tr.start) / 1000 - TIMING.transition.toBonusSwitch;
	if (t < 0 || t >= E.pullBack) return null;
	const portrait = canvas.width / canvas.height < 0.8;
	const plate = portrait ? [1080, 1920] : [1920, 1080];
	const s = Math.max(canvas.width / plate[0], canvas.height / plate[1]);
	// the same point of the vault plate Transition.svelte pushes toward (vaultFocus)
	const [u, v] = portrait ? [0.13, 0.63] : [0.12, 0.56];
	return {
		z: 1 + (E.pullBackFrom - 1) * (1 - easeOutCubic(t / E.pullBack)),
		x: (canvas.width - plate[0] * s) / 2 + u * plate[0] * s,
		y: (canvas.height - plate[1] * s) / 2 + v * plate[1] * s,
	};
};
