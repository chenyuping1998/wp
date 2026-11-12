<script lang="ts" module>
	import type { ScatterWinDatum } from '../game/bookEventHandlerMap';
	export type WinPace = 'normal' | 'freegame' | 'turbo' | 'turboFreegame';
	export type EmitterEventScatterWins = { type: 'scatterWinsShow'; wins: ScatterWinDatum[]; pace?: WinPace } | { type: 'scatterWinsHide' };
</script>
<script lang="ts">
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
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
	const drawFrames = (g: PixiGraphics) => {
		g.clear();
		const k = age / markMs;
		const entrance = smooth(k / 0.08);
		const grow = 1 + 0.14 * (1 - smooth(k / 0.12));
		const flare = Math.max(0, 1 - k / 0.14);
		const pulse = 0.5 + 0.5 * Math.sin(age / 110);
		const heat = Math.min(3, Math.max(0, context.stateGame.tumbleChain - 1));
		const side = SYMBOL_SIZE * 0.94 * grow, r = 12;
		for (const win of wins) for (const pos of win.positions) {
			if (pos.row < 1 || pos.row > BOARD_DIMENSIONS.y) continue;
			const x = getSymbolX(pos.reel) - side / 2;
			const y = slotY(pos.row) - side / 2;
			g.roundRect(x - 3, y - 3, side + 6, side + 6, r + 3).stroke({ color: 0xffd36b, width: 10 + heat * 2, alpha: entrance * (0.28 + 0.22 * pulse + 0.4 * flare) });
			g.roundRect(x, y, side, side, r).stroke({ color: 0xd99a1e, width: 6 + heat, alpha: entrance });
			g.roundRect(x + 1, y + 1, side - 2, side - 2, r - 1).stroke({ color: heat >= 2 ? 0xfff0a8 : 0xfff6dc, width: 2.5, alpha: entrance * (0.75 + 0.25 * pulse) });
			if (flare > 0) g.roundRect(x, y, side, side, r).fill({ color: 0xfff4d0, alpha: 0.35 * flare });
			// the bead: one lap of the frame over the first 70 % of the mark
			const lap = Math.min(1, k / 0.7);
			if (lap < 1) {
				const d = lap * 4, edge = Math.floor(d), f = d - edge;
				const [bx, by] = edge === 0 ? [x + side * f, y] : edge === 1 ? [x + side, y + side * f] : edge === 2 ? [x + side * (1 - f), y + side] : [x, y + side * (1 - f)];
				g.circle(bx, by, 5 + heat).fill({ color: 0xffffff, alpha: entrance * (1 - lap * 0.6) });
				g.circle(bx, by, 11 + heat).fill({ color: 0xffd36b, alpha: entrance * 0.35 * (1 - lap * 0.6) });
			}
		}
	};
</script>
{#if visible}
	<BoardContainer>
		<Graphics draw={(g) => {
			g.clear();
			const winning = new Set(wins.flatMap((win) => win.positions.map((p) => `${p.reel}:${p.row}`)));
			for (let reel = 0; reel < BOARD_DIMENSIONS.x; reel++) for (let row = 1; row <= BOARD_DIMENSIONS.y; row++) {
				if (!winning.has(`${reel}:${row}`)) g.rect(getSymbolX(reel) - SYMBOL_SIZE / 2, slotY(row) - SYMBOL_SIZE / 2, SYMBOL_SIZE, SYMBOL_SIZE).fill({ color: 0x000000, alpha: 0.4 });
			}
		}} />
		<!-- the gold win frame (reference: a gold frame round every winner for the whole mark).
		     Review 2026-11-12 "Poor animations": it was drawn at 20-35 % and read as nothing. Now it
		     snaps in from 1.14x with a white-gold flash, holds solid with a slow shimmer, and a
		     bright bead runs round it once. -->
		<Graphics draw={drawFrames} />
		<!-- the delivered frame art on top: its wave curls in the four corners -->
		{#each wins.flatMap((win) => win.positions).filter((p) => p.row >= 1 && p.row <= BOARD_DIMENSIONS.y) as pos, i (i)}
			<Sprite key="winFrameArt" anchor={0.5} x={getSymbolX(pos.reel)} y={slotY(pos.row)}
				width={SYMBOL_SIZE * 0.98 * (1 + 0.14 * (1 - smooth(age / markMs / 0.12)))} height={SYMBOL_SIZE * 0.98 * (1 + 0.14 * (1 - smooth(age / markMs / 0.12)))}
				tint={0xfff1c8} alpha={smooth(age / markMs / 0.08)} />
		{/each}
		{#each wins as win, index (index)}
			<Container x={getSymbolX(win.overlay.reel)} y={slotY(win.overlay.row)} alpha={amountAlpha}>
				<GoldText text={bookEventAmountToCurrencyString(win.win)} fontSize={SYMBOL_SIZE * 0.36} anchor={0.5} maxWidth={SYMBOL_SIZE * 1.9} />
			</Container>
		{/each}
	</BoardContainer>
{/if}
