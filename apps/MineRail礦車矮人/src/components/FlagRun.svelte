<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';

	import { createStage, clamp01, smooth } from '../game/featureStage';
	import { FLAG_SHEET, FLAG_CANVAS, FLAG_CUT_ROW, FLAG_SEQUENCE, FLAG_RISE, FLAG_LOWER, flagStepAt } from '../game/flagTimeline';

	/**
	 * One wave of the chequered flag (brief 1123D §3), in board units, drawn BEHIND the board housing
	 * (FlagWave.svelte sits in the layer under BoardFrame): the canvas stands on the housing's top rim with
	 * every row from FLAG_CUT_ROW down (the forearm and the pole end, both cut straight in the art) under the
	 * rim, so the gloved hand comes up from behind the frame. It rises out from behind the rim, waves
	 * `seconds` (flagTimeline.ts order, looping), and sinks back. `speed` = the caller's clock rate (turbo).
	 */
	type Props = { seconds: number; speed: number; ondone: () => void };
	const props: Props = $props();
	const app = getContextApp();
	const frames = ((app.stateApp.loadedAssets?.[FLAG_SHEET] as PIXI.Texture[] | undefined) ?? []) as PIXI.Texture[];
	const byName = (name: string) => frames[Number(name.slice(-2))] ?? PIXI.Texture.EMPTY;
	const textures = FLAG_SEQUENCE.map(byName);

	/** the housing's top rim (BoardFrame FRAME: y -73 / 1.5 board units, ring ~49 deep) and right end */
	const RIM_TOP = -73 / 1.5;
	const HOUSING_RIGHT = 1120 + 77 / 1.5;
	/** board units per art px: the flag ~0.7 of a reel's height above the rim */
	const S = 0.75;
	/** the canvas's top-left, resting: FLAG_CUT_ROW 3 units under the rim's top, right end inside the housing */
	const x = HOUSING_RIGHT - 24 - FLAG_CANVAS.w * S;
	const restY = RIM_TOP + 3 - FLAG_CUT_ROW * S;
	/** fully down = the glove's top under the rim too */
	const downY = RIM_TOP + 6;

	const flag = new PIXI.Sprite(textures[0]);
	flag.anchor.set(0, 0);
	flag.scale.set(S);
	let done = false;
	const root = createStage((wall) => {
		const t = wall * props.speed;
		const up = smooth(t / FLAG_RISE) * (1 - smooth((t - (props.seconds - FLAG_LOWER)) / FLAG_LOWER));
		const step = flagStepAt(t);
		flag.texture = textures[step];
		// the canvases share one size and one glove anchor: no per-drawing offset
		flag.anchor.set(0, 0);
		flag.position.set(x, downY + (restY - downY) * up);
		flag.visible = up > 0.001;
		flag.alpha = clamp01(up * 4);
		if (!done && t >= props.seconds) {
			done = true;
			props.ondone();
		}
	});
	root.addChild(flag);
	root.label = 'flag-wave';
</script>
