<script lang="ts">
	import { Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import type { Reel } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { SHOW } from '../game/showPalette';
	import BoardContainer from './BoardContainer.svelte';

	type Props = {
		reel: Reel;
		oncomplete: () => void;
	};

	const props: Props = $props();
	const context = getContext();

	/**
	 * The teasing column: enough Neon Stars are down that this reel decides FREE SPINS.
	 *
	 * The column turns into a marquee. Every cell wears the board's painted bulb frame (winFrameArt, the chrome
	 * marquee with crystal bulbs) and a light chases up through the frames, bottom to top, while turquoise neon
	 * wisps climb both rails and the column glows from within. House-rules A21 (12-13): every piece is a painted
	 * texture; it was a code-drawn gaze-green rounded wash, a stroked rim and stroked cell ticks (pixi v7 API).
	 * Light is added rather than strokes thickened, so it brightens without flattening.
	 */
	const x = $derived(getSymbolX(props.reel.reelIndex));
	const LEFT = $derived(x - SYMBOL_SIZE / 2);
	const RIGHT = $derived(x + SYMBOL_SIZE / 2);
	const H = BOARD_SIZES.height;
	const ROWS = Math.round(H / SYMBOL_SIZE);

	// Seconds since the tease started. The wisps travel, so this is a running clock.
	let t = $state(0);
	let finished = $state(false);

	// Per-reel phase offset: when several reels tease at once a shared phase makes
	// them strobe as one block.
	const phase = $derived(props.reel.reelIndex * 0.9);
	const pulse = $derived(0.5 + 0.5 * Math.sin(t * 6.5 + phase));

	// Wisps climbing each rail. Deterministic per index so a reel looks the same
	// every time it teases, and the two rails are offset so they never rise level.
	const WISPS = 7;
	const wisps = $derived.by(() =>
		[0, 1].flatMap((side) =>
			Array.from({ length: WISPS }, (_, i) => ({
				key: `${side}-${i}`,
				side,
				speed: 0.55 + Math.abs(Math.sin(i * 78.233 + side * 3.1)) * 0.45,
				offset: (i + 0.5) / WISPS + side * 0.5 / WISPS,
				width: 0.5 + Math.abs(Math.sin(i * 43.11 + side)) * 0.5,
				warm: Math.abs(Math.sin(i * 5.31 + side * 2.7)),
			})),
		),
	);

	// the show's neon: deep turquoise to pale, with a champagne spark now and then
	const WISP_TINTS = [SHOW.turquoise, SHOW.neonTurquoise, SHOW.paleTurquoise, SHOW.champagne];

	// the marquee frames fade up over the first quarter second, then the chase runs: one light climbs the column
	// every CHASE_S, each frame flaring as it passes and decaying behind it
	const FRAME_IN_S = 0.25;
	const CHASE_S = 0.6;
	const frameIn = $derived(Math.min(1, t / FRAME_IN_S));
	const chaseOf = (row: number) => {
		const fromFloor = (ROWS - 1 - row) / ROWS;
		const since = (((t / CHASE_S - fromFloor) % 1) + 1) % 1;
		return Math.max(0, 1 - since * 2.6);
	};

	// A pool of light at the foot of the column and a spill off the top. Hoisted
	// out of the template so the array is not rebuilt on every frame.
	const VENTS = [
		{ y: H, width: 1.5, height: 0.85, alpha: 0.5 },
		{ y: 0, width: 1.2, height: 0.6, alpha: 0.34 },
	];

	onMount(() => {
		const start = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			t = (now - start) / 1000;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	$effect(() => {
		// Stop the moment the reel lands, so the tease hands over to the result.
		if (!finished && props.reel.reelState.motion === 'stopped') {
			finished = true;
			props.oncomplete();
		}
	});

	/** Where one wisp is on its climb, 0 at the floor to 1 past the top. */
	const climbOf = (wisp: { speed: number; offset: number }) =>
		(t * wisp.speed + wisp.offset) % 1;
</script>

<BoardContainer>
	<!-- the column glows from within: a warm spotlight, so it lifts off the turquoise board instead of matching it -->
	<Sprite
		key="fxGlow"
		anchor={0.5}
		{x}
		y={H / 2}
		width={SYMBOL_SIZE * 1.3}
		height={H * 1.12}
		tint={SHOW.spotlight}
		blendMode="add"
		alpha={0.3 + 0.18 * pulse}
	/>

	<!-- the marquee: the painted bulb frame on every cell, and the chase light flaring through them -->
	{#each Array.from({ length: ROWS }, (_, row) => row) as row (row)}
		{@const chase = chaseOf(row)}
		<Sprite
			key="winFrameArt"
			anchor={0.5}
			{x}
			y={row * SYMBOL_SIZE + SYMBOL_SIZE / 2}
			width={SYMBOL_SIZE * 0.98}
			height={SYMBOL_SIZE * 0.98}
			alpha={0.85 * frameIn}
		/>
		<Sprite
			key="winFrameArt"
			anchor={0.5}
			{x}
			y={row * SYMBOL_SIZE + SYMBOL_SIZE / 2}
			width={SYMBOL_SIZE * 0.98}
			height={SYMBOL_SIZE * 0.98}
			tint={SHOW.paleTurquoise}
			blendMode="add"
			alpha={frameIn * (0.18 + 0.7 * chase)}
		/>
	{/each}

	<!-- wisps climbing both rails -->
	{#each wisps as wisp (wisp.key)}
		{@const climb = climbOf(wisp)}
		{@const rail = wisp.side === 0 ? LEFT + 5 : RIGHT - 5}
		{@const fade = Math.sin(climb * Math.PI) ** 0.7}
		<Sprite
			key="fxGlow"
			anchor={0.5}
			x={rail + Math.sin(t * 5 + wisp.offset * 9) * 3}
			y={H - climb * (H + SYMBOL_SIZE * 0.6)}
			width={SYMBOL_SIZE * (0.34 + wisp.width * 0.3)}
			height={SYMBOL_SIZE * (0.95 + wisp.width * 0.7) * (0.6 + fade * 0.7)}
			tint={WISP_TINTS[Math.floor(wisp.warm * WISP_TINTS.length) % WISP_TINTS.length]}
			blendMode="add"
			alpha={0.5 * fade}
		/>
	{/each}

	<!-- the two rails themselves, held lit under the wisps -->
	{#each [LEFT + 4, RIGHT - 4] as railX (railX)}
		<Sprite
			key="fxGlow"
			anchor={0.5}
			x={railX}
			y={H * 0.5}
			width={SYMBOL_SIZE * 0.42}
			height={H}
			tint={SHOW.turquoise}
			blendMode="add"
			alpha={0.26 + 0.2 * pulse}
		/>
	{/each}

	{#each VENTS as vent (vent.y)}
		<Sprite
			key="fxGlow"
			anchor={0.5}
			{x}
			y={vent.y}
			width={SYMBOL_SIZE * vent.width}
			height={SYMBOL_SIZE * vent.height}
			tint={SHOW.neonTurquoise}
			blendMode="add"
			alpha={vent.alpha * (0.7 + 0.5 * pulse)}
		/>
	{/each}
</BoardContainer>
