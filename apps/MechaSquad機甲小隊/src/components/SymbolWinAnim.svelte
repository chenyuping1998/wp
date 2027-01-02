<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics } from 'pixi-svelte';

	import { BOARD_ART_DOT as U } from '../game/constants';
	import { featureTimeScale } from '../game/timeScale';
	import { getSymbolInfo } from '../game/utils';
	import { HOLD_MS, actPace } from '../game/symbolFrameAct';
	import { CREW_LIGHT, heroPick } from '../game/heroPick.svelte';
	import SymbolBits from './SymbolBits.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import SymbolCard from './SymbolCard.svelte';

	/**
	 * A winning cell (animation brief §1): the symbol's own act plays once (game/symbolFrameAct.ts) and
	 * throws its bits (game/symbolBits.ts). The cell is marked by a frame on its own footprint in the picked crew member's colour, square and
	 * on the art-pixel grid, with a two-dot light stepping round it.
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

	let elapsed = $state(0);
	onMount(() => {
		const started = performance.now();
		// on the music's tempo, twice as fast in Turbo
		const pace = actPace() / featureTimeScale();
		let raf = 0;
		const tick = (now: number) => {
			elapsed = Math.max(0, now - started) / pace;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		const done = setTimeout(() => props.oncomplete?.(), HOLD_MS * pace);
		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(done);
			// the cell left the win early: Board.svelte must not wait for a callback that can no longer come
			props.oncomplete?.();
		};
	});

	const flash = $derived(elapsed < 50 ? 0.5 : elapsed < 100 ? 0.25 : 0);

	const light = $derived(CREW_LIGHT[heroPick.hero]);
	/** half the cell, in art px (64 x 42) */
	const HW = 32;
	const HH = 21;
	const lit = $derived(Math.floor(elapsed / 253) % 2 === 0);
	/** the frame snaps in from two dots out */
	const grow = $derived(elapsed < 40 ? 2 : elapsed < 80 ? 1 : 0);
	const frame = (g: import('pixi.js').Graphics, w: number, h: number, thick: number, color: number, alpha: number) => {
		g.rect((-w + 1) * U, -h * U, (2 * w - 2) * U, thick * U);
		g.rect((-w + 1) * U, (h - thick) * U, (2 * w - 2) * U, thick * U);
		g.rect(-w * U, (-h + 1) * U, thick * U, (2 * h - 2) * U);
		g.rect((w - thick) * U, (-h + 1) * U, thick * U, (2 * h - 2) * U);
		g.fill({ color, alpha });
	};
	/** a spot on the frame, clockwise from the top left, in whole dots */
	const spot = (u: number) => {
		const w = 2 * HW - 2;
		const h = 2 * HH - 2;
		let d = Math.floor((((u % 1) + 1) % 1) * 2 * (w + h));
		if (d < w) return { x: -HW + 1 + d, y: -HH };
		d -= w;
		if (d < h) return { x: HW - 2, y: -HH + 1 + d };
		d -= h;
		if (d < w) return { x: HW - 2 - d, y: HH - 2 };
		d -= w;
		return { x: -HW, y: HH - 2 - d };
	};
</script>

<Container x={props.x} y={props.y}>
	<SymbolCard name={props.symbolName} />
	<Graphics
		draw={(g) => {
			g.clear();
			frame(g, HW + grow, HH + grow, 2, light.band, 1);
			frame(g, HW + grow, HH + grow, 1, light.hi, lit ? 0.9 : 0.45);
			for (const off of [0, 0.5]) {
				const p = spot(Math.floor((elapsed / 1400 + off) * 56) / 56);
				g.rect(p.x * U, p.y * U, 2 * U, 2 * U).fill({ color: light.hi });
			}
		}}
	/>
	<SymbolArt symbolInfo={props.symbolInfo} symbolName={props.symbolName} mode="win" t={elapsed} />
	{#if flash > 0}
		<SymbolArt symbolInfo={props.symbolInfo} symbolName={props.symbolName} mode="win" t={elapsed} overlayTint={0xffffff} overlayAlpha={flash} />
	{/if}
	<SymbolBits name={props.symbolName} phase="win" t={elapsed} />
</Container>
