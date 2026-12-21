<script lang="ts">
	import * as PIXI from 'pixi.js';

	import { UI_COLORS } from '../game/palette';
	import { BOARD_SIZES } from '../game/constants';
	import { createStage, cellRect, clamp01, smooth } from '../game/featureStage';

	/**
	 * A special symbol (FIRE / VS / KILL) that landed is shown off BEFORE its reel
	 * expands (Stone 2026-11-16: "let the player see they landed a special symbol,
	 * especially in turbo"): the rest of the board dims, the cell gets a gold
	 * pulsing frame and two rings ripple out of it, for `seconds`, then the
	 * reel presentation takes over. Several cells (one board can land more than
	 * one) are lit together.
	 */
	type Props = { cells: { reel: number; row: number }[]; seconds: number; ondone: () => void };
	const props: Props = $props();

	const GOLD = 0xf2c14e;
	const DIM = 0.42;
	const IN = 0.12; // s, dim + frame fade in
	const OUT = 0.14; // s, fade out at the end
	let finished = false;

	const dim = new PIXI.Graphics();
	const glow = new PIXI.Graphics();
	glow.blendMode = 'add';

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

		glow.clear();
		for (const c of props.cells) {
			const r = cellRect(c.reel, c.row);
			const cx = r.x + r.width / 2;
			const cy = r.y + r.height / 2;
			// pulsing frame: two beats per reveal
			const beat = 0.5 + 0.5 * Math.cos((t / D) * Math.PI * 4);
			const inset = 4 - 6 * beat;
			glow.roundRect(r.x + inset, r.y + inset, r.width - inset * 2, r.height - inset * 2, 14).stroke({
				width: 6 + 4 * beat,
				color: GOLD,
				alpha: (0.65 + 0.35 * beat) * a,
			});
			// two rings ripple out of the cell
			for (let k = 0; k < 2; k++) {
				const p = clamp01((t - k * D * 0.35) / (D * 0.6));
				if (p <= 0 || p >= 1) continue;
				const rad = (Math.min(r.width, r.height) / 2) * (0.9 + 0.9 * p);
				glow.circle(cx, cy, rad).stroke({ width: 5 * (1 - p) + 1, color: GOLD, alpha: 0.8 * (1 - p) * a });
			}
		}

		if (!finished && t >= D) {
			finished = true;
			props.ondone();
		}
	});
	root.zIndex = 50;
	root.addChild(dim, glow);
</script>
