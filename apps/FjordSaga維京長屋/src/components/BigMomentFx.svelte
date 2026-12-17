<script lang="ts">
	// The big-moment backdrop (2026-11-27, round 44 — Effekseer CC0 textures, one per game, each its own
	// motion; user: no two games the same effect). Screen space, behind the board, while a big win is up or
	// for a moment after a free-game trigger (boardKick.flashScene):
	//   spray    comic focus lines — the radial lines rushing in from every edge, two layers turning against
	//            each other and stepping through the three paint colours (the texture's outer rim kept past
	//            the screen corners, so no ring is ever seen)
	//   gallery  moonlight shafts slanting down from the high windows on both sides, swaying slowly
	//   fjord    the hearth roars: warm firelight floods the longhouse from below and up both sides, flickering
	// Additive over the dark ground of the texture, so black is nothing. Fades in and out; the clock runs only
	// while it is up.
	import { Container, Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { boardKick } from '../game/boardKick.svelte';
	import symbolManifest from '../game/artBriefSymbols.json';
	import HearthFlames from './HearthFlames.svelte';

	const context = getContext();
	const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());

	let level = $state(0);
	let clock = $state(0);
	let raf = 0;
	let last = 0;
	const HOLD_MS = 2200;

	const target = () => {
		if (stateGame.winCelebrationShow) return 1;
		if (performance.now() - boardKick.bigAt < HOLD_MS) return 1;
		return 0;
	};
	const tick = (now: number) => {
		const dt = Math.min(0.05, (now - last) / 1000);
		last = now;
		clock += dt;
		const goal = target();
		// in quickly, out slowly
		level += (goal - level) * Math.min(1, dt * (goal > level ? 4 : 1.6));
		if (goal === 0 && level < 0.01) {
			level = 0;
			raf = 0;
			return;
		}
		raf = requestAnimationFrame(tick);
	};
	$effect(() => {
		// wakes on a big win, a trigger's flash, or entering the free games
		void stateGame.winCelebrationShow;
		void boardKick.bigAt;
		if (!raf && target() > 0) {
			last = performance.now();
			raf = requestAnimationFrame(tick);
		}
	});
	$effect(() => () => cancelAnimationFrame(raf));

	// each game registers only its own picture (efkBig: lines / rays; Fjord Saga draws with the soft glow only)
	const BIG_KEY = THEME === 'fjord' ? 'fxGlow' : 'efkBig';
	const PAINT = [0xff4f8b, 0x2ec4e6, 0xffd23f];
	const diag = $derived(Math.hypot(canvas.width, canvas.height));
</script>

<Container>
	{#if level > 0.005}
		{#if THEME === 'spray'}
			<!-- white lines on a clear ground (drawn normally, so they read over the bright brick); the solid outer rim is cut away in the asset (faded out past 0.72 of its radius), so it
			     is sized for the lines to reach just past the screen corners -->
			{@const k = Math.floor(clock * 1.6) % 3}
			<Sprite key={BIG_KEY} anchor={0.5} x={canvas.width / 2} y={canvas.height * 0.46} width={diag * 1.16 * (1 + 0.03 * Math.sin(clock * 6))} height={diag * 1.16 * (1 + 0.03 * Math.sin(clock * 6))} rotation={clock * 0.18} tint={PAINT[k]} alpha={0.55 * level} />
			<Sprite key={BIG_KEY} anchor={0.5} x={canvas.width / 2} y={canvas.height * 0.46} width={diag * 1.3} height={diag * 1.3} rotation={-clock * 0.12 + 0.4} tint={PAINT[(k + 1) % 3]} alpha={0.35 * level} />
		{:else if THEME === 'gallery'}
			<!-- shafts: the streak texture turned over (anchored at its bright edge, at the window) so it hangs down,
			     slanted inward toward the board -->
			{#each [-1, 1] as side (side)}
				<Sprite key={BIG_KEY} anchor={{ x: 0.5, y: 1 }} x={canvas.width * (0.5 + side * 0.36)} y={-canvas.height * 0.06} width={canvas.width * 0.2} height={canvas.height * 1.15} rotation={Math.PI + side * (0.32 + 0.035 * Math.sin(clock * 0.6 + side))} tint={0xd6e4ff} blendMode="add" alpha={0.45 * level * (0.85 + 0.15 * Math.sin(clock * 1.3 + side * 2))} />
				<Sprite key={BIG_KEY} anchor={{ x: 0.5, y: 1 }} x={canvas.width * (0.5 + side * 0.27)} y={-canvas.height * 0.04} width={canvas.width * 0.12} height={canvas.height * 1.05} rotation={Math.PI + side * (0.24 + 0.03 * Math.sin(clock * 0.8 + side * 3))} tint={0xffe8c0} blendMode="add" alpha={0.3 * level * (0.8 + 0.2 * Math.sin(clock * 1.7 + side))} />
			{/each}
		{:else}
			<!-- 11-27 (user: the icicles were out of place): the hearth roars — warm firelight floods the longhouse
			     from below and licks up both sides, flickering on several uneven beats like a real fire -->
			{@const flick = 0.78 + 0.22 * (0.5 * Math.sin(clock * 9) + 0.3 * Math.sin(clock * 13.7 + 1) + 0.2 * Math.sin(clock * 5.3 + 2))}
			<Sprite key="fxGlow" anchor={0.5} x={canvas.width / 2} y={canvas.height * 1.02} width={canvas.width * 1.7} height={canvas.height * 1.15} tint={0xff8a33} blendMode="add" alpha={0.38 * level * flick} />
			{#each [-1, 1] as side (side)}
				{@const sf = 0.75 + 0.25 * (0.6 * Math.sin(clock * 7.3 + side * 2.1) + 0.4 * Math.sin(clock * 11.9 + side))}
				<Sprite key="fxGlow" anchor={0.5} x={canvas.width * (0.5 + side * 0.44)} y={canvas.height * 0.72} width={canvas.width * 0.55} height={canvas.height * 0.95} tint={0xffa44d} blendMode="add" alpha={0.26 * level * sf} />
			{/each}
		{/if}
	{/if}
	<!-- Fjord Saga: real flame tongues up both sides (Effekseer Pierre Flame, 11-27); mounted once, spawns only while up -->
	{#if THEME === 'fjord'}
		<HearthFlames {level} width={canvas.width} height={canvas.height} />
	{/if}
</Container>
