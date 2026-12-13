<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite, anchorToPivot } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { BACKGROUND_SIZE } from '../game/backgroundMotion';

	/**
	 * Opening: the second half of the loading screen's starburst gate (TransitionAnimation). The gate hands over on
	 * its cover frame (1.5 s), when the screen is the stage's painted backdrop under a soft bloom on the board, and
	 * the loading screen (with the gate) is torn down. This picks up that exact picture: the same backdrop, drawn
	 * where Background draws it, fades off the live scene (which has the same backdrop in the same place, so only the
	 * board, the cast, the props and the bar fade in) while the bloom dies away, on the gate's own after-cover clock.
	 *
	 * House-rules A21 (12-13): this was a flat 0x0b0d14 full-screen veil with a gaze-green band sweeping up it, so the
	 * hand-off cut from the painted backdrop to near-black and the game faded up out of a flat fill.
	 *
	 * Always the base stage's backdrop (mgBgBase), also on a resume into the free game: the gate shows that one, and
	 * Background starts on the showroom and turns to the lounge by itself.
	 */
	const context = getContext();

	// TransitionAnimation's clock after its cover frame: DONE 2330 - COVER_MS 1500; its backdrop fades over that
	// less 80 ms, and its bloom (BLOOM 0.5, the non-gold core colour) falls off with a 1.6 power
	const TOTAL_MS = 830;
	const FADE_MS = 750;
	const BLOOM = 0.5;
	const BLOOM_CORE = 0xfff6e0;

	let elapsed = $state(0);

	onMount(() => {
		context.eventEmitter.broadcast({ type: 'soundEntryReveal' });
		let raf = 0;
		let start = 0;
		const tick = (now: number) => {
			if (!start) start = now;
			elapsed = now - start;
			if (elapsed >= TOTAL_MS) return;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		// rAF stops in a hidden tab; never leave the backdrop over the board
		const fallback = setTimeout(() => (elapsed = TOTAL_MS), TOTAL_MS + 400);
		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(fallback);
		};
	});

	const smooth = (v: number) => {
		const c = Math.max(0, Math.min(1, v));
		return c * c * (3 - 2 * c);
	};

	const cover = $derived(1 - smooth(elapsed / FADE_MS));
	const bloom = $derived(BLOOM * Math.max(0, 1 - elapsed / TOTAL_MS) ** 1.6);
	const sizes = $derived(context.stateLayoutDerived.canvasSizes());
	// the backdrop exactly where Background draws it (backgroundScene.setBounds: canvas cover, centred)
	const scale = $derived(Math.max(sizes.width / BACKGROUND_SIZE.width, sizes.height / BACKGROUND_SIZE.height));
	const scene = $derived({
		w: BACKGROUND_SIZE.width * scale,
		h: BACKGROUND_SIZE.height * scale,
		x: (sizes.width - BACKGROUND_SIZE.width * scale) / 2,
		y: (sizes.height - BACKGROUND_SIZE.height * scale) / 2,
	});
	// the board's centre in canvas pixels, where the gate's bloom sits (MainContainer: main.x/y + scale * (local - pivot))
	const main = $derived(context.stateLayoutDerived.mainLayout());
	const board = $derived(context.stateGameDerived.boardLayout());
	const pivot = $derived(anchorToPivot({ anchor: main.anchor, sizes: { width: main.width, height: main.height } }));
	const gate = $derived({ x: main.x + main.scale * (board.x - pivot.x), y: main.y + main.scale * (board.y - pivot.y) });
	const bloomSize = $derived(Math.hypot(sizes.width, sizes.height) * 1.5);
</script>

<!-- drawn in canvas pixels at the stage root, over the bar (Game.svelte mounts it after <UI>) -->
{#if elapsed < TOTAL_MS}
	<Container>
		{#if cover > 0}
			<Sprite key="mgBgBase" x={scene.x} y={scene.y} width={scene.w} height={scene.h} alpha={cover} />
		{/if}
		{#if bloom > 0}
			<Sprite key="fxGlow" anchor={0.5} x={gate.x} y={gate.y} width={bloomSize} height={bloomSize} tint={BLOOM_CORE} blendMode="add" alpha={bloom} />
		{/if}
	</Container>
{/if}
