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

	const LAMPS = 10;
	const step = $derived((beamT / (105 - 14 * tier)) % (LAMPS + 4));
	const lit = $derived(Math.min(LAMPS, Math.floor(step) + 1));
	const hot = $derived(step >= LAMPS && Math.floor(step * 2) % 2 === 0);
	function drawLamps(g: PixiGraphics) {
		g.clear();
		const h = BOARD_SIZES.height, pitch = h / LAMPS, lw = SYMBOL_SIZE * 0.05, lh = pitch * 0.62;
		g.rect(x - SYMBOL_SIZE / 2 + 3, 3, SYMBOL_SIZE - 6, h - 6).fill({ color: 0xd9230f, alpha: (0.05 + 0.05 * pulse) * intensity });
		for (const side of [-1, 1]) for (let i = 0; i < LAMPS; i++) {
			const on = i < lit, cx = x + side * (SYMBOL_SIZE / 2 - lw), y = h - (i + 0.5) * pitch - lh / 2;
			g.rect(cx - lw / 2, y, lw, lh).fill({ color: on ? (hot ? 0xfff0dc : i >= LAMPS - 2 ? 0xff3a24 : 0xff8a26) : 0x2b3038, alpha: on ? 0.95 : 0.7 });
		}
	}
</script>

<BoardContainer>
	<!-- the grid lights count this reel in: lamps up both edges light one by one from the foot, then the whole row blinks and
	     starts again (faster on the last reels). Between them only a faint wash of the same red. -->
	<Graphics draw={drawLamps} />
	<Sprite key="fxGlow" anchor={0.5} {x} y={BOARD_SIZES.height * (1 - lit / LAMPS)} width={SYMBOL_SIZE * 1.5} height={SYMBOL_SIZE * 1.1}
		tint={hot ? 0xffb066 : 0xff3a24} blendMode="add" alpha={(0.26 + 0.2 * pulse) * intensity} />
</BoardContainer>
