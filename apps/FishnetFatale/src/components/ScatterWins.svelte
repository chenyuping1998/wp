<script lang="ts" module>
	import type { ScatterWinDatum } from '../game/bookEventHandlerMap';
	export type WinPace = 'normal' | 'freegame' | 'turbo' | 'turboFreegame';
	export type EmitterEventScatterWins = { type: 'scatterWinsShow'; wins: ScatterWinDatum[]; pace?: WinPace } | { type: 'scatterWinsHide' };
</script>
<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import { waitForTimeout } from 'utils-shared/wait';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { stateBet } from 'state-shared';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { tumbleTiming } from '../game/animationTimeline';
	import { smooth } from '../game/symbolMotion';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import GoldText from './GoldText.svelte';
	const context = getContext();
	let wins = $state<ScatterWinDatum[]>([]);
	let visible = $state(false);
	let age = $state(0);
	let markMs = $state(1);
	let raf = 0, generation = 0, alive = true;
	onDestroy(() => { alive = false; generation++; cancelAnimationFrame(raf); });
	const slotY = (row: number) => (row - 0.5) * SYMBOL_SIZE;
	// Stone 11-04: one number per win (no pop, no lift) — quick fade in, hold, fade
	// out before the winners burst.
	const amountAlpha = $derived(Math.min(smooth(age / markMs / 0.12), 1 - smooth((age / markMs - 0.68) / 0.32)));
	context.eventEmitter.subscribeOnMount({
		scatterWinsHide: () => { generation++; visible = false; wins = []; cancelAnimationFrame(raf); },
		scatterWinsShow: async ({ wins: incoming, pace = 'normal' }) => {
			const run = ++generation; cancelAnimationFrame(raf);
			wins = incoming; age = 0; visible = incoming.length > 0; if (!visible) return;
			const chain = context.stateGame.tumbleChain;
			const timing = tumbleTiming({ chain, turbo: pace === 'turbo' || pace === 'turboFreegame', turboLevel: stateBet.turboLevel });
			markMs = timing.markMs;
			for (const pos of incoming.flatMap((win) => win.positions)) {
				if (pos.row < 1 || pos.row > BOARD_DIMENSIONS.y) continue;
				const symbol = context.stateGame.board[pos.reel]?.reelState.symbols[pos.row];
				if (symbol) symbol.symbolState = 'win';
			}
			const start = performance.now();
			const tick = (now: number) => { if (!alive || run !== generation) return; age = Math.min(timing.markMs, now - start); if (age < timing.markMs) raf = requestAnimationFrame(tick); };
			raf = requestAnimationFrame(tick);
			await waitForTimeout(timing.highlightMs);
			if (!alive || run !== generation) return;
			context.eventEmitter.broadcast({ type: 'soundTumbleHit', chain });
			await waitForTimeout(timing.stoneMs + timing.crackMs);
		},
	});
	// the mark's clock, shared by every winning cell (house-rules A21, 12-13: the frame used to be three code-drawn
	// gold round rects, a flat cream flash and a drawn dot under the painted frame; now each beat is painted art)
	const mark = $derived.by(() => {
		const k = age / markMs;
		const heat = Math.min(3, Math.max(0, context.stateGame.tumbleChain - 1));
		return {
			k,
			entrance: smooth(k / 0.08),
			// snaps in from 1.14x
			grow: 1 + 0.14 * (1 - smooth(k / 0.12)),
			// the arrival flash, over the first 14 %
			flare: Math.max(0, 1 - k / 0.14),
			// a slow shimmer on the frame's chrome for the rest of the mark
			pulse: 0.5 + 0.5 * Math.sin(age / 110),
			heat,
			// one lap of the frame by a rhinestone glint over the first 70 %
			lap: Math.min(1, k / 0.7),
		};
	});
	const positions = $derived(wins.flatMap((win) => win.positions).filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y));
	/** where the glint is on its lap: along the frame's chrome band (0.455 of a cell out from the centre) */
	const bead = (lap: number, grow: number) => {
		const h = SYMBOL_SIZE * 0.455 * grow;
		const d = lap * 4, edge = Math.floor(d), f = d - edge;
		return edge === 0 ? { x: -h + 2 * h * f, y: -h } : edge === 1 ? { x: h, y: -h + 2 * h * f } : edge === 2 ? { x: h - 2 * h * f, y: h } : { x: -h, y: h - 2 * h * f };
	};
</script>
{#if visible}
	<BoardContainer>
		<Graphics draw={(g) => {
			// paint-ok: a translucent shade (black at 40 %) over the cells that did NOT win, so the winners read; a dim, not a plate (house-rules A21)
			g.clear();
			const winning = new Set(wins.flatMap((win) => win.positions.map((p) => `${p.reel}:${p.row}`)));
			for (let reel = 0; reel < BOARD_DIMENSIONS.x; reel++) for (let row = 1; row <= BOARD_DIMENSIONS.y; row++) {
				if (!winning.has(`${reel}:${row}`)) g.rect(getSymbolX(reel) - SYMBOL_SIZE / 2, slotY(row) - SYMBOL_SIZE / 2, SYMBOL_SIZE, SYMBOL_SIZE).fill({ color: 0x000000, alpha: 0.4 });
			}
		}} />
		<!-- the win frame round every winner for the whole mark: the delivered chrome frame (dragonArt/win_frame.webp).
		     Review 2026-11-12 "Poor animations": it read as nothing. It snaps in from 1.14x under a soft flash, holds
		     with a slow shimmer on its chrome (hotter down a tumble chain), and a rhinestone glint runs round it once. -->
		{#each positions as pos, i (i)}
			<Container x={getSymbolX(pos.reel)} y={slotY(pos.row)}>
				<!-- self-check 12-14 (AI-feel audit): a 1.5x cream additive glow over the arrival washed the silver lows
				     to a white tile; the frame's own relit chrome (below, +0.3 x flare) carries the arrival now -->
				<Sprite key="winFrameArt" anchor={0.5} width={SYMBOL_SIZE * 0.98 * mark.grow} height={SYMBOL_SIZE * 0.98 * mark.grow} tint={0xfff1c8} alpha={mark.entrance} />
				<!-- the shimmer: the same chrome relit (additive), so only the painted frame brightens -->
				<Sprite key="winFrameArt" anchor={0.5} width={SYMBOL_SIZE * 0.98 * mark.grow} height={SYMBOL_SIZE * 0.98 * mark.grow} blendMode="add"
					alpha={mark.entrance * (0.12 + 0.2 * mark.pulse + 0.3 * mark.flare + 0.07 * mark.heat)} />
				{#if mark.lap < 1}
					{@const b = bead(mark.lap, mark.grow)}
					<Sprite key="fxGlow" anchor={0.5} x={b.x} y={b.y} width={34 + 6 * mark.heat} height={34 + 6 * mark.heat} tint={0xe6cf9a} blendMode="add" alpha={0.8 * mark.entrance * (1 - mark.lap * 0.6)} />
					<Sprite key="fxStar" anchor={0.5} x={b.x} y={b.y} rotation={mark.k * 6} width={26 + 4 * mark.heat} height={26 + 4 * mark.heat} tint={0xfff6dc} blendMode="add" alpha={mark.entrance * (1 - mark.lap * 0.6)} />
				{/if}
			</Container>
		{/each}
		{#each wins as win, index (index)}
			<Container x={getSymbolX(win.overlay.reel)} y={slotY(win.overlay.row)} alpha={amountAlpha}>
				<GoldText text={bookEventAmountToCurrencyString(win.win)} fontSize={SYMBOL_SIZE * 0.36} anchor={0.5} maxWidth={SYMBOL_SIZE * 1.9} />
			</Container>
		{/each}
	</BoardContainer>
{/if}
