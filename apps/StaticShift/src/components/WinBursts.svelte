<script lang="ts">
	// THE RAY BURST UNDER EVERY WINNER (2026-12-06; Tunnel Teller's 12-02 fix for "symbol win animations could be
	// improved", Hairpin Heat's 12-03 one for "line and symbol win animations lack polish"). The painted studio-lamp
	// burst (staticShiftUi1206/win_burst, design/中獎光芒_20261206) opens behind a card as the win's wake lights it and
	// fades in 0.6 s. Drawn here, between the scrim and the winning layer, so every burst sits UNDER every winning
	// card: drawn inside its own cell it lay over the neighbouring winner (Tunnel, 12-02). The idle replay relights
	// the cells, and the bursts play again with it.
	import { Sprite } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import { everyFrame } from '../game/frameLoop';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, REEL_PADDING } from '../game/constants';

	const BURST_MS = 600;
	const starts = new Map<string, number>();
	let now = $state(performance.now());
	let stop: (() => void) | undefined;
	const run = () => {
		if (stop) return;
		stop = everyFrame(() => {
			now = performance.now();
			let live = false;
			for (const t0 of starts.values()) if (now - t0 < BURST_MS) live = true;
			if (!live) {
				stop?.();
				stop = undefined;
			}
		});
	};
	$effect(() => {
		const lit = stateGame.winLitCells;
		if (!lit || !lit.length || stateGame.winCelebrationShow) {
			starts.clear();
			return;
		}
		const t = performance.now();
		let added = false;
		for (const k of lit)
			if (!starts.has(k)) {
				starts.set(k, t);
				added = true;
			}
		for (const k of [...starts.keys()]) if (!lit.includes(k)) starts.delete(k);
		if (added) {
			now = t;
			run();
		}
	});
	onDestroy(() => stop?.());

	const cellX = (reel: number) => SYMBOL_SIZE * (reel + REEL_PADDING) - SYMBOL_SIZE / 2 + SYMBOL_SIZE / 2;
	const cellY = (row: number) => -SYMBOL_SIZE + row * SYMBOL_SIZE + SYMBOL_SIZE / 2;
	const k = $derived.by(() => {
		const n = stateGame.winLitCells?.length ?? 1;
		return n <= 5 ? 1 : n <= 8 ? 0.8 : 0.65;
	});
	// `starts` is a plain Map, so `now` must be read up front: read only inside the map callback, an empty Map left
	// this derived with no dependency at all and it never recomputed (no burst ever drew, 12-06 QA).
	const bursts = $derived.by(() => {
		const clock = now;
		return [...starts.entries()]
			.map(([key, t0]) => {
				const t = clock - t0;
				if (t < 0 || t > BURST_MS) return null;
				const [reel, row] = key.split(',').map(Number);
				const u = Math.min(1, t / 420);
				const ease = 1 - (1 - u) ** 3;
				return {
					key,
					x: cellX(reel),
					y: cellY(row),
					// Static's cards are opaque squares that pop to ~1.26x, so a burst sized like Tunnel's (0.6-1.4 cells)
					// stayed entirely behind the card (12-06 QA). It opens to ~2.2 cells so its rays reach half a cell
					// past the popped card, over the dimmed neighbours.
					size: SYMBOL_SIZE * (1.0 + 1.2 * ease) * (0.75 + 0.25 * k),
					alpha: t < 180 ? 0.85 : Math.max(0, 0.85 * (1 - (t - 180) / 420)),
					rotation: t / 1500,
				};
			})
			.filter((b) => b !== null);
	});
</script>

{#each bursts as b (b.key)}
	<Sprite key="ssWinBurst" anchor={0.5} x={b.x} y={b.y} width={b.size} height={b.size} alpha={b.alpha} rotation={b.rotation} />
{/each}
