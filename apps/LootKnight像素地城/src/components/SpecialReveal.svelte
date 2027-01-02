<script lang="ts">
	import * as PIXI from 'pixi.js';

	import { getContextApp } from 'pixi-svelte';

	import { GOLD_LIGHT, UI_COLORS } from '../game/palette';
	import { BOARD_SIZES } from '../game/constants';
	import { createStage, cellRect, smooth } from '../game/featureStage';

	/**
	 * A special symbol (the knight / VS / the chest) that landed is shown off BEFORE its reel expands (Stone 2026-11-16):
	 * the rest of the board goes dark and its own card lights up, twice, for `seconds`; then the reel presentation takes
	 * over. Several cells (one board can land more than one) are lit together. 2027-01-01: the light is the dithered one
	 * of the paying cards; it was a smooth round-cornered frame and two thin circles, on a board drawn in dots.
	 */
	type Props = { cells: { reel: number; row: number }[]; seconds: number; ondone: () => void };
	const props: Props = $props();

	const DIM = 0.42;
	const IN = 0.12; // s, dim + frame fade in
	const OUT = 0.14; // s, fade out at the end
	let finished = false;

	const dim = new PIXI.Graphics();
	const glow = new PIXI.Container();
	const app = getContextApp();
	const lights = props.cells.map(({ reel, row }) => {
		const r = cellRect(reel, row);
		const light = new PIXI.Sprite(app.stateApp.loadedAssets.lkCardLight as PIXI.Texture);
		light.position.set(r.x, r.y);
		light.setSize(r.width, r.height);
		light.tint = GOLD_LIGHT;
		light.blendMode = 'add';
		return light;
	});
	glow.addChild(...lights);

	const root = createStage((t) => {
		const D = props.seconds;
		const fadeIn = smooth(t / IN);
		const fadeOut = 1 - smooth((t - (D - OUT)) / OUT);
		const a = Math.min(fadeIn, fadeOut);

		// the board darkens around the lit cells (holes cut out of one sheet)
		dim.clear();
		dim.rect(0, 0, BOARD_SIZES.width, BOARD_SIZES.height).fill({ color: UI_COLORS.ink, alpha: DIM * a });
		for (const c of props.cells) {
			const r = cellRect(c.reel, c.row);
			dim.rect(r.x, r.y, r.width, r.height).cut();
		}

		// two beats per reveal, in four steps of brightness
		const beat = 0.5 + 0.5 * Math.cos((t / D) * Math.PI * 4);
		for (const light of lights) light.alpha = (Math.round((0.15 + 0.6 * beat) * 6) / 6) * a;

		if (!finished && t >= D) {
			finished = true;
			props.ondone();
		}
	});
	root.zIndex = 50;
	root.addChild(dim, glow);
</script>
