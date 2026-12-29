<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { onMount, untrack } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';

	import { showPace } from '../game/showClock';
	import { SYMBOL_SIZE } from '../game/constants';
	import { stateGame } from '../game/stateGame.svelte';
	import type { getSymbolInfo } from '../game/utils';
	import { getSymbolWinMotion, HOLD_MS } from '../game/symbolWinMotion';
	import { cardBeat, beatAmount, CARD_BEAT_PEAK_MS } from '../game/cardBeat';
	import { burstId, winBursts } from '../game/winBursts.svelte';
	import { frameActRunningSince } from '../game/symbolFrameAct';
	import { actDrawAt } from '../game/symbolWarp';
	import { cardKey } from '../game/symbolCards';
	import { cellId, firstPass, winLines } from '../game/winLines.svelte';
	import SymbolArt from './SymbolArt.svelte';

	/**
	 * A paying symbol, as the swallow with its ribbon flies past: the whole symbol hits (0.88 -> 1.27 -> settles, cardBeat), the big
	 * ones play their drawn act, every kind moves in its own way on top (symbolWinMotion). Its ground, its light frame and
	 * its burst are drawn in layers of their own (winBursts), so the ribbon can pass between card and picture. A later line
	 * through the same cell makes it hop once more. All cells of a volley report back together, when the ribbons leave. It
	 * stays where it is: nothing pays by disappearing.
	 */
	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		symbolName: string;
		cell?: { reel: number; row: number };
		oncomplete?: () => void;
	};
	const props: Props = $props();

	/** ms since this cell's turn; under zero while the line is still on its way */
	const delay = untrack(() => firstPass(props.cell));
	/** later lines through this cell, on its own clock; how long the cell is held: until all of the volley is through */
	const later = untrack(() => (winLines.total_ms && props.cell ? (winLines.passes[cellId(props.cell)] ?? []).slice(1).map((at) => at - delay) : []));
	const held = untrack(() => (winLines.total_ms ? winLines.total_ms - delay : HOLD_MS));
	let since = $state(-delay);
	const elapsed = $derived(Math.max(0, since));
	const motion = $derived(getSymbolWinMotion(props.symbolName));
	const frame = $derived(motion.frame(elapsed));
	const mountedAt = performance.now();
	const actFrom = frameActRunningSince(props.cell, props.symbolInfo.assetKey, mountedAt);
	const act = $derived(actDrawAt(props.symbolInfo.assetKey, actFrom !== null ? mountedAt - actFrom + elapsed : elapsed));

	const HOP_MS = 260;
	const pace = untrack(showPace);
	const real = (ms: number) => ms / pace;
	const amount = beatAmount(stateGame.winningCells.length) * Math.min(1.1, untrack(() => motion.hitScale));
	const beat = $derived.by(() => {
		const first = cardBeat(elapsed, amount);
		const hop = later.reduce((most, at) => Math.max(most, elapsed > at && elapsed < at + HOP_MS ? Math.sin((Math.PI * (elapsed - at)) / HOP_MS) : 0), 0) * amount;
		return { scaleX: first.scaleX + 0.07 * hop, scaleY: first.scaleY + 0.1 * hop, dy: first.dy - 0.06 * hop };
	});
	const flash = new Tween(0, { duration: real(300), easing: cubicOut });

	const BURST_MS = 560;
	const burst = $derived.by(() => {
		const u = (elapsed - 90) / BURST_MS;
		if (u <= 0 || u >= 1) return { size: 1, alpha: 0, turn: 0 };
		const open = 1 - (1 - Math.min(1, u / 0.35)) ** 3;
		return { size: 1.15 + 0.75 * open * Math.min(1, amount), alpha: u < 0.45 ? 1 : 1 - (u - 0.45) / 0.55, turn: 0.1 * u };
	});
	const card = $derived(cardKey(props.symbolName));
	/** the light frame: on as the bird passes, off again just before the cell is let go */
	const lit = $derived(Math.min(1, elapsed / 80, Math.max(0, (held - elapsed) / 150)));
	$effect(() => {
		if (!props.cell) return;
		const id = burstId(props.cell);
		winBursts.cells[id] = { ...burst, card, lit, swell: 1 + 0.35 * Math.max(0, beat.scaleX - 1) };
		return () => {
			delete winBursts.cells[id];
		};
	});

	onMount(() => {
		const started = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			since = Math.max(0, now - started) * pace - delay;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		const settle = setTimeout(() => {
			flash.set(0.2, { duration: 0 });
			flash.set(0, { duration: real(260), easing: cubicOut });
		}, real(delay + CARD_BEAT_PEAK_MS - 60));
		const done = setTimeout(() => props.oncomplete?.(), real(delay + held));
		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(settle);
			clearTimeout(done);
			props.oncomplete?.();
		};
	});
</script>

{#snippet lights(behind: boolean)}
	{#each frame.overlays.filter((overlay) => !!overlay.behind === behind) as overlay, i (i)}
		<Sprite
			anchor={0.5}
			key={overlay.key}
			x={overlay.x * SYMBOL_SIZE}
			y={overlay.y * SYMBOL_SIZE}
			width={overlay.width * SYMBOL_SIZE}
			height={overlay.height * SYMBOL_SIZE}
			rotation={overlay.rotation}
			alpha={overlay.alpha}
			tint={overlay.tint}
			blendMode="add"
		/>
	{/each}
{/snippet}

<Container x={props.x} y={props.y}>
	{@render lights(true)}
	<Container
		scale={{ x: beat.scaleX * frame.scaleX, y: beat.scaleY * frame.scaleY }}
		rotation={frame.rotation}
		x={frame.dx * SYMBOL_SIZE}
		y={(frame.dy + beat.dy) * SYMBOL_SIZE}
	>
		<Container>
			<SymbolArt symbolInfo={props.symbolInfo} {act} bend={frame.bend} />
		</Container>
		<Container>
			{#if frame.bloomAlpha > 0.01}
				<SymbolArt symbolInfo={props.symbolInfo} {act} bend={frame.bend} overlayTint={frame.bloomTint} overlayAlpha={frame.bloomAlpha} />
			{/if}
		</Container>
		{#if flash.current > 0.01}
			<SymbolArt symbolInfo={props.symbolInfo} {act} bend={frame.bend} overlayTint={0xfff0d8} overlayAlpha={flash.current} />
		{/if}
	</Container>
	{@render lights(false)}
</Container>
