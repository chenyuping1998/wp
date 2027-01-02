<script lang="ts">
	import { Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import type { Reel } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import { pulseRateMs, tierIntensity, tierOf } from '../game/anticipationFocus';

	type Props = {
		reel: Reel;
		oncomplete: () => void;
	};

	const props: Props = $props();
	const context = getContext();
	let pulse = $state(0);
	let beamT = $state(0);
	// how hard this tease leans in: harder once the fourth Scatter is down
	const tier = $derived(tierOf(context.stateGame.scatterCounter));
	const intensity = $derived(tierIntensity(tier));
	let finished = $state(false);
	let moved = false;

	// Drawn entirely here rather than through the old `anticipation` spine: that
	// asset is template art from a mining game (rocks, dust, sparks) whose
	// artwork sat off-centre — it was the bright block that showed up at the top
	// left — and it was only ~1.6 cells tall, so it never framed the reel.
	const x = $derived(getSymbolX(props.reel.reelIndex));

	onMount(() => {
		// offset per reel: when several reels tease at once, a shared phase makes
		// them strobe as one block instead of shimmering along the board
		const phase = props.reel.reelIndex * 0.9;
		// FASTER towards the right (game/anticipationFocus.ts). This was
		// 145 + reel * 11 — slower to the right, so the tension drained exactly
		// as the payoff approached.
		const started = Date.now();
		const id = setInterval(() => {
			const now = Date.now();
			pulse = 0.5 + 0.5 * Math.sin(now / pulseRateMs(props.reel.reelIndex, tier) + phase);
			beamT = now - started;
		}, 24);

		return () => clearInterval(id);
	});

	$effect(() => {
		// Stop immediately when reel stops to avoid the heavy "falling/landing" outro feel.
		const moving = props.reel.reelState.motion !== 'stopped';
		if (moving) moved = true;
		if (!finished && moved && !moving) {
			finished = true;
			props.oncomplete();
		}
	});

	function drawRunnels(g: PixiGraphics) {
		g.clear();
		const h = BOARD_SIZES.height, len = h * 0.34, travel = (beamT / (1500 - 260 * tier)) % 1;
		for (const side of [-1, 1]) {
			const px = x + side * (SYMBOL_SIZE / 2 - 5);
			g.moveTo(px, 4).lineTo(px, h - 4).stroke({ color: 0x6b2a14, width: 5, alpha: 0.8 * intensity });
			for (let n = 0; n < 2; n++) {
				const head = h * 1.34 * ((travel + n * 0.5 + (side > 0 ? 0.18 : 0)) % 1);
				for (let k = 0; k < 9; k++) {
					const y0 = h - head + (len * k) / 9, y1 = y0 + len / 9 + 1;
					if (y1 < 4 || y0 > h - 4) continue;
					g.moveTo(px, Math.max(4, y0)).lineTo(px, Math.min(h - 4, y1)).stroke({ color: k < 2 ? 0xfff0c8 : k < 5 ? 0xf2b544 : 0xc8521f, width: 5 - k * 0.4, alpha: (1 - k / 9) * intensity });
				}
			}
		}
	}
</script>

<BoardContainer>
	<!-- the reel stands in the gateway: molten gold climbs both posts in slow runnels, firelight breathes up from the sill -->
	<Sprite key="vkFan" anchor={{ x: 0.5, y: 1 }} {x} y={BOARD_SIZES.height + 6} width={SYMBOL_SIZE * 1.5} height={BOARD_SIZES.height * (0.62 + 0.16 * pulse)}
		tint={0xf08a34} blendMode="add" alpha={(0.3 + 0.22 * pulse) * intensity} />
	<Graphics draw={drawRunnels} />
</BoardContainer>
