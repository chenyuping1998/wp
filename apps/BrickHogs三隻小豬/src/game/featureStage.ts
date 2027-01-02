import { onMount } from 'svelte';
import * as PIXI from 'pixi.js';
import { getContextApp, getContextParent } from 'pixi-svelte';

import { stageNow } from './stageNow';


/**
 * A raw pixi container added to the board with a frame callback (seconds since mount), for the houses (HouseStage.svelte).
 * Must be called while the component initialises (it registers onMount).
 */
export const createStage = (onFrame: (t: number) => void) => {
	const parent = getContextParent();
	const app = getContextApp();
	const root = new PIXI.Container();
	parent.addToParent(root);
	onMount(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const start = stageNow();
		const tick = () => onFrame((stageNow() - start) / 1000);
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
