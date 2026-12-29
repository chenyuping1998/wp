<script lang="ts">
	/**
	 * The entry reveal after the loading screen's START (polish 2026-12-04; every approved sibling has one:
	 * Bounty Blade / Delft Tulips EntryReveal). About 1.1 s (impact.ts ENTRY): a short paper flash over the
	 * cut, ribbons and stars tumbling from the top of the housing (ypRibbon, ypStar), and
	 * the five reels dropping into their windows left to right (ReelMotion reads impact.ts entryDrop), each
	 * landing with its reel-stop sound, a puff of dust off its floor and a small kick of the housing. The
	 * host gives his small nod (the existing `nod` beat -> react_small) as the reels come down.
	 *
	 * Nothing waits on it and nothing is blocked: a spin pressed during it takes the reels at once (a moving
	 * reel is never held by the reveal) and the reveal clears itself at its end. Only on a fresh base game -
	 * not on a replay or a resumed round (Game.svelte decides when it starts).
	 */
	import { onDestroy } from 'svelte';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, keyed } from '../game/clock.svelte';
	import { ENTRY, entryLanding, kick, dust, KICK } from '../game/impact';
	import { BOARD_SIZES, BOARD_DIMENSIONS, SYMBOL_SIZE, GREY } from '../game/constants';
	import { FRAME_SCALE_X, FRAME_SCALE_Y } from '../game/stageLayout';
	import { eventEmitter } from '../game/eventEmitter';
	import BoardContainer from './BoardContainer.svelte';

	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const t = $derived(fx.entry ? (clock.now - fx.entry.start) / 1000 : Infinity);
	const on = $derived(t < ENTRY.total);

	// the landings and the nod, scheduled once per reveal
	const timers: ReturnType<typeof setTimeout>[] = [];
	let scheduled = 0;
	$effect(() => {
		const e = fx.entry;
		if (!e || e.start === scheduled) return;
		scheduled = e.start;
		const after = (seconds: number, run: () => void) => timers.push(setTimeout(run, Math.max(0, e.start + seconds * 1000 - performance.now())));
		for (let r = 0; r < BOARD_DIMENSIONS.x; r++) {
			after(entryLanding(r), () => {
				if (fx.entry?.start !== e.start || context.stateGame.board[r]?.reelState.motion !== 'stopped') return;
				eventEmitter.broadcast({ type: 'soundOnce', name: `reel_stop_${r + 1}` });
				kick(KICK.entryReel);
				dust(r, 0.85);
			});
		}
		after(ENTRY.castAt, () => {
			if (fx.entry?.start !== e.start || context.stateGame.scene !== 'basegame') return;
			const start = performance.now();
			fx.cast.basegame = { act: 'nod', start, end: start + 600 };
		});
		after(ENTRY.total, () => {
			if (fx.entry?.start === e.start) fx.entry = null;
		});
	});
	onDestroy(() => timers.forEach(clearTimeout));

	/** ribbons and stars tumbling from the top of the housing, staggered across it */
	const STREAMS = [0.1, 0.3, 0.5, 0.7, 0.9].map((u, i) => ({ u, at: 0.02 + i * 0.06 + (i % 2) * 0.05, len: 0.9 + 0.25 * (i % 3) }));
	const GRAINS = Array.from({ length: 14 }, (_, i) => {
		const h = (k: number) => {
			const x = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453;
			return x - Math.floor(x);
		};
		return { i, u: 0.04 + 0.92 * h(1), at: 0.02 + 0.4 * h(2), v: 0.9 + 0.5 * h(3), s: 0.7 + 0.6 * h(4), spin: (h(5) - 0.5) * 10 };
	});
	const W = BOARD_SIZES.width;
	const H = BOARD_SIZES.height;
	const C = SYMBOL_SIZE;
	/** the housing's outer edge, board units (nothing spills past it) */
	const HOUSING = { x: (W - W * FRAME_SCALE_X) / 2, y: (H - H * FRAME_SCALE_Y) / 2, w: W * FRAME_SCALE_X, h: H * FRAME_SCALE_Y };
</script>

<MainContainer>
<BoardContainer>
	<!-- always mounted: a pixi-svelte mask that unmounts leaves its parent's mask dangling -->
	<Rectangle isMask x={HOUSING.x} y={HOUSING.y} width={HOUSING.w} height={HOUSING.h} />
	<Container visible={on && fx.entry !== null}>
		{#each STREAMS as s, i (i)}
			{@const u = Math.max(0, t - s.at) / 0.7}
			<Sprite
				key="ypRibbon"
				anchor={0.5}
				x={W * s.u}
				y={HOUSING.y + u * (H + C) * s.len}
				rotation={(i % 2 ? 1 : -1) * u * 2.4}
				width={C * 0.42}
				height={C * 0.42}
				alpha={u <= 0 || u >= 1 ? 0 : Math.min(1, u * 5) * (1 - u) * 0.95}
			/>
		{/each}
		{#each GRAINS as g (g.i)}
			{@const a = Math.max(0, t - g.at)}
			{@const y = HOUSING.y + a * C * 1.2 * g.v + 0.5 * 4.2 * C * a * a}
			<Sprite
				key="ypStar"
				anchor={0.5}
				x={W * g.u}
				{y}
				rotation={a * g.spin}
				width={C * 0.13 * g.s}
				height={C * 0.13 * g.s}
				alpha={a <= 0 || y > H + C * 0.2 ? 0 : 1}
			/>
		{/each}
	</Container>
</BoardContainer>
</MainContainer>

<!-- the paper flash over the cut from the loading screen -->
{#if on && fx.entry}
	<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.paper} alpha={keyed(ENTRY.flash, t)} />
{/if}
