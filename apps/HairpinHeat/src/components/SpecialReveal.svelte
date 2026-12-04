<script lang="ts">
	import * as PIXI from 'pixi.js';

	import { UI_COLORS } from '../game/palette';
	import { BOARD_SIZES } from '../game/constants';
	import { createStage, cellRect, clamp01, smooth } from '../game/featureStage';
	import { getContextApp } from 'pixi-svelte';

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
	// 12-03 (house-rules D8, review tag "Low quality assets"): the pulsing frame is the lit card's painted gold frame
	// (hud/win_frame.png) with an additive copy of itself for the glow, and the rings are the painted ray burst
	// (fx/win_burst.png) opening out of the cell — no code-drawn strokes
	const assets = (getContextApp().stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const tex = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;
	const glow = new PIXI.Container();
	const parts = props.cells.map(() => {
		const burst = [0, 1].map(() => {
			const b = new PIXI.Sprite(tex('hhWinBurst'));
			b.anchor.set(0.5);
			return b;
		});
		const frame = new PIXI.Sprite(tex('hhWinFrame'));
		frame.anchor.set(0.5);
		const halo = new PIXI.Sprite(tex('hhWinFrame'));
		halo.anchor.set(0.5);
		halo.blendMode = 'add';
		glow.addChild(...burst, frame, halo);
		return { burst, frame, halo };
	});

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

		props.cells.forEach((c, i) => {
			const r = cellRect(c.reel, c.row);
			const cx = r.x + r.width / 2;
			const cy = r.y + r.height / 2;
			const p = parts[i];
			// pulsing frame: two beats per reveal
			const beat = 0.5 + 0.5 * Math.cos((t / D) * Math.PI * 4);
			const k = 1.02 + 0.05 * beat;
			p.frame.position.set(cx, cy);
			p.frame.width = r.width * k;
			p.frame.height = r.height * k;
			p.frame.alpha = a;
			p.halo.position.set(cx, cy);
			p.halo.width = r.width * k;
			p.halo.height = r.height * k;
			p.halo.alpha = (0.25 + 0.45 * beat) * a;
			// two ray bursts open out of the cell, one after the other
			p.burst.forEach((b, j) => {
				const u = clamp01((t - j * D * 0.35) / (D * 0.6));
				b.visible = u > 0 && u < 1;
				if (!b.visible) return;
				const size = Math.min(r.width, r.height) * (1.1 + 1.3 * u);
				b.position.set(cx, cy);
				b.width = size;
				b.height = size;
				b.rotation = u * 0.6 + j;
				b.alpha = 0.9 * (1 - u) * a;
			});
		});

		if (!finished && t >= D) {
			finished = true;
			props.ondone();
		}
	});
	root.zIndex = 50;
	// the bursts under the frames, both over the dim
	root.addChild(dim, glow);
</script>
