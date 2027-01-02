<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics } from 'pixi-svelte';

	import { BOARD_ART_DOT as U } from '../game/constants';
	import { featureTimeScale } from '../game/timeScale';
	import { getSymbolInfo } from '../game/utils';
	import { HOLD_MS } from '../game/symbolFrameAct';
	import { BOARD_DIMENSIONS, reelCenterX, rowCenterY } from '../game/constants';
	import { blastsOf } from '../game/symbolBlasts';
	import { kickCell } from '../game/cellKick.svelte';
	import { strikeHits } from '../game/strikeHits';
	import { getContext } from '../game/context';
	import SymbolBits from './SymbolBits.svelte';
	import { CREW_LIGHT, heroPick } from '../game/heroPick.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import SymbolCard from './SymbolCard.svelte';

	/**
	 * A winning cell: it waits for the crew's strike to reach it (game/strikeHits.ts), takes the hit, and plays its own act
	 * (game/symbolFrameAct.ts) with what it sheds (symbolBits) and lets off (symbolBlasts → BoardBlasts). The cell is marked
	 * by a frame on its own footprint in the picked crew member's colour, square and on the art-pixel grid, with a two-dot
	 * light stepping round it.
	 */
	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		symbolName: string;
		cell?: { reel: number; row: number };
		/** false: ReelSymbol draws the card under the board's objects */
		card?: boolean;
		oncomplete?: () => void;
	};
	const props: Props = $props();
	const context = getContext();

	/** ms since the hit, negative until then */
	let elapsed = $state(-1);
	onMount(() => {
		const speed = featureTimeScale();
		const { cell } = props;
		const now = performance.now();
		const reached = cell ? strikeHits.get(`${cell.reel}:${cell.row}`) : undefined;
		// a strike of this round only; the idle replay finds none
		const started = reached !== undefined && Math.abs(reached - now) < 900 ? Math.max(now, reached) : now;
		if (cell)
			for (const { name, at, x, y, shake = 0 } of blastsOf(props.symbolName, 'win')) {
				if (shake)
					for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) kickCell(cell.reel + dx, cell.row + dy, { dx, power: shake * (dy > 0 ? 0.6 : 1), at: started + at / speed });
				context.eventEmitter.broadcast({ type: 'boardBlast', name, x: reelCenterX(cell.reel) + x * U, y: rowCenterY(cell.row) + y * U, at: started + at / speed, rate: speed, flip: cell.reel >= BOARD_DIMENSIONS.x / 2 });
			}
		let raf = 0;
		const tick = (t: number) => {
			elapsed = t < started ? -1 : (t - started) * speed;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		const done = setTimeout(() => props.oncomplete?.(), started - now + HOLD_MS / speed);
		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(done);
			// the cell left the win early: Board.svelte must not wait for a callback that can no longer come
			props.oncomplete?.();
		};
	});

	/** the hit: the picture burns white for two drawings, then comes back in the striker's light */
	const flash = $derived(elapsed < 0 ? 0 : elapsed < 50 ? 0.85 : elapsed < 100 ? 0.4 : 0);
	const light = $derived(CREW_LIGHT[heroPick.hero]);
	/** half the cell, in art px (64 x 48) */
	const HW = 32;
	const HH = 24;
	const lit = $derived(Math.floor(elapsed / 220) % 2 === 0);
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
	{#if props.card !== false}
		<SymbolCard name={props.symbolName} />
	{/if}
	<Graphics
		draw={(g) => {
			g.clear();
			if (elapsed < 0) return;
			frame(g, HW + grow, HH + grow, 2, light.band, 1);
			frame(g, HW + grow, HH + grow, 1, light.hi, lit ? 0.9 : 0.45);
			for (const off of [0, 0.5]) {
				const p = spot(Math.floor((elapsed / 1400 + off) * 56) / 56);
				g.rect(p.x * U, p.y * U, 2 * U, 2 * U).fill({ color: light.hi });
			}
		}}
	/>
	<SymbolArt symbolInfo={props.symbolInfo} symbolName={props.symbolName} mode="win" t={elapsed} />
	<!-- the hacker's hit pulls the picture's colours apart -->
	{#if heroPick.hero === 'hacker' && elapsed >= 50 && elapsed < 300}
		{@const off = 1 + ((Math.floor(elapsed / 42) * 7) % 4)}
		<SymbolArt symbolInfo={props.symbolInfo} symbolName={props.symbolName} mode="win" t={elapsed} shiftX={-off} overlayTint={0x01a4f3} overlayAlpha={0.55} />
		<SymbolArt symbolInfo={props.symbolInfo} symbolName={props.symbolName} mode="win" t={elapsed} shiftX={off} overlayTint={0xe239f8} overlayAlpha={0.45} />
	{/if}
	{#if flash > 0}
		<SymbolArt symbolInfo={props.symbolInfo} symbolName={props.symbolName} mode="win" t={elapsed} overlayTint={0xffffff} overlayAlpha={flash} />
	{/if}
	<SymbolBits name={props.symbolName} phase="win" t={elapsed} />
</Container>
