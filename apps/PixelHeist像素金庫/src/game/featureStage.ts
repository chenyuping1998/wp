import { onMount } from 'svelte';
import * as PIXI from 'pixi.js';
import { getContextApp, getContextParent } from 'pixi-svelte';


/**
 * A raw pixi container added to the board with a frame callback (seconds since mount), for the vault room.
 * Must be called while the component initialises (it registers onMount).
 */
export const createStage = (onFrame: (t: number) => void) => {
	const parent = getContextParent();
	const app = getContextApp();
	const root = new PIXI.Container();
	parent.addToParent(root);
	onMount(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const start = performance.now();
		const qa = (typeof window !== 'undefined' ? window : {}) as { __HM_STAGE_CLOCK__?: () => number };
		let clock0: number | undefined;
		const now = () => {
			if (qa.__HM_STAGE_CLOCK__) {
				const c = qa.__HM_STAGE_CLOCK__();
				clock0 ??= c - (performance.now() - start) / 1000;
				return c - clock0;
			}
			return (performance.now() - start) / 1000;
		};
		const tick = () => onFrame(now());
		tick();
		ticker?.add(tick);
		return () => ticker?.remove(tick);
	});
	return root;
};

export const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
export const smooth = (x: number) => {
	const v = clamp01(x);
	return v * v * (3 - 2 * v);
};
