<script lang="ts" module>
	import type { RevealBar } from '../game/typesBookEvent';

	export type EmitterEventBlocks =
		/** the settled board's wide reels: draw every block of 2x2 and up as one symbol */
		| { type: 'blocksSet'; bars: RevealBar[] }
		/** swap block art after the conversion reveal (WILD cards) */
		| { type: 'blocksSwap'; bars: RevealBar[] }
		/**
		 * The next spin is starting: the blocks stay drawn and ride the reel strip
		 * off the board in one piece, then disappear on their own (抄錄 §3.2 "下一手
		 * 開轉時大格被整塊推走").
		 */
		| { type: 'blocksLeave' }
		| { type: 'blocksClear' };
</script>

<script lang="ts">
	import { onDestroy, untrack } from 'svelte';
	import { Container, Rectangle } from 'pixi-svelte';

	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS, symbolInfoOf } from '../game/constants';
	import type { RawSymbol } from '../game/types';
	import { kickOffset } from '../game/boardKick.svelte';
	import { pulseScaleBlock } from '../game/symbolPulse.svelte';
	import { wavePose } from '../game/boardWave.svelte';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';
	import { framedIdleProgress } from '../game/symbolIdleMotion';
	import { blockLandAct, blockLandPose } from '../game/reelLand.svelte';

	const context = getContext();

	type ReelSymbolRef = (typeof context.stateGame.board)[number]['reelState']['symbols'][number];

	type Block = {
		key: string;
		reel: number;
		/** top row, may be negative when cut by the board's top edge */
		row: number;
		size: number;
		symbol: RawSymbol;
		/**
		 * While leaving: one landed cell of the block on its first reel, and where
		 * that cell sat when the spin started. The block moves exactly as that
		 * cell moves, and is gone once the strip no longer carries it.
		 */
		anchor?: { symbol: ReelSymbolRef; y0: number };
	};

	let blocks = $state<Block[]>([]);
	let show = $state(false);

	// A 2x2 block in the reveal is `size` x `size` cells of the same symbol; the
	// reel engine has already landed those cells one by one. This layer draws the
	// block as ONE symbol over them, with an opaque backing so the repeated small
	// art underneath cannot show through the big art's transparency.
	const toBlocks = (bars: RevealBar[]): Block[] => {
		const out: Block[] = [];
		for (const bar of bars) {
			if (bar.size < 2) continue;
			bar.symbols.forEach((symbol, k) => {
				const row = k * bar.size - bar.offset;
				// a block entirely above the board is never drawn
				if (row + bar.size <= 0 || row >= BOARD_DIMENSIONS.y) return;
				out.push({ key: `${bar.reel}:${row}:${bar.size}`, reel: bar.reel, row, size: bar.size, symbol });
			});
		}
		return out;
	};

	// a big WILD overflows its block a little, like the 1x1 WILD overflows its cell
	const fitOf = (symbol: RawSymbol) => (symbol.name === 'W' ? 1.03 : 0.985);

	const reelsAtRest = (list: Block[]) =>
		list.every((block) =>
			Array.from({ length: block.size }, (_, k) => context.stateGame.board[block.reel + k]).every(
				(reel) => !reel || reel.reelState.motion === 'stopped',
			),
		);

	/**
	 * Pin every block to the landed cell under its first visible row. A settled
	 * reel holds exactly the board, top row first, so the cell is
	 * `symbols[row]`. Only valid while the reels are still at rest — once the
	 * strip has been rebuilt for the spin the indices no longer mean rows.
	 */
	const anchorBlocks = (list: Block[]): Block[] | null => {
		if (!reelsAtRest(list)) return null;
		const out: Block[] = [];
		for (const block of list) {
			const symbols = context.stateGame.board[block.reel]?.reelState.symbols ?? [];
			const symbol = symbols[Math.max(0, block.row)];
			if (!symbol) return null;
			out.push({ ...block, anchor: { symbol, y0: symbol.symbolY() } });
		}
		return out;
	};

	/** How far the block's cell has travelled, or null once it has left the strip. */
	const offsetOf = (block: Block): number | null => {
		if (!block.anchor) return 0;
		const reel = context.stateGame.board[block.reel];
		if (!reel || !reel.reelState.symbols.includes(block.anchor.symbol)) return null;
		const dy = block.anchor.symbol.symbolY() - block.anchor.y0;
		// fully below the board: nothing left to draw
		if ((block.row + 0) * SYMBOL_SIZE + dy >= BOARD_DIMENSIONS.y * SYMBOL_SIZE) return null;
		return dy;
	};

	const leaving = $derived(blocks.some((block) => block.anchor));

	// ── 2026-11-26 (user: the big symbols did not jump when they paid): a block whose cells the win
	// reaches plays the cards' beat — a dip, a pop, a smaller second pop, back to rest — with squash on
	// the dip, stretch on the pop and a tilt each way (SymbolWinAnim's card beat, a little smaller: it is big)
	const WIN_MS = 970;
	const BEAT = [[0, 0], [0.1, -0.3], [0.3, 1], [0.48, 0.3], [0.66, 0.75], [0.84, 0.08], [1, 0]];
	const beatAt = (u: number) => {
		if (u <= 0 || u >= 1) return 0;
		for (let i = 1; i < BEAT.length; i++) {
			const [a, x] = BEAT[i - 1], [b, y] = BEAT[i];
			if (u <= b) { const v = (u - a) / (b - a); return x + (y - x) * v * v * (3 - 2 * v); }
		}
		return 0;
	};
	let winAt = $state<Record<string, number>>({});
	let now = $state(0);
	let raf = 0;
	const tick = (t: number) => {
		now = t;
		raf = Object.values(winAt).some((a) => t - a < WIN_MS) ? requestAnimationFrame(tick) : 0;
	};
	const clearWins = () => {
		cancelAnimationFrame(raf);
		raf = 0;
		winAt = {};
	};
	onDestroy(clearWins);
	const resting = $derived(show && blocks.length > 0 && !leaving
		&& context.stateXstateDerived.isIdle() && !context.stateGame.pendingTransfer
		&& !context.stateGame.winCelebrationShow && !context.stateGame.featureSplashShow
		&& context.stateGame.winningCells.length === 0 && context.stateGame.spotCells.length === 0);
	$effect(() => { if (resting) return useIdleClock(); });

	/**
	 * 12-25: a block the paying line does not reach steps back over 140 ms, like the small cards round it
	 * (SymbolSprite DIM_MS). It used to switch, so a big card blinked dark and bright between two lines.
	 */
	const DIM_MS = 140;
	const covers = (block: Block, cells: { reel: number; row: number }[]) =>
		cells.some((c) => c.reel >= block.reel && c.reel < block.reel + block.size && c.row >= block.row && c.row < block.row + block.size);
	const standsBack = (block: Block) => {
		const win = context.stateGame.winningCells;
		const spot = context.stateGame.spotCells;
		return (win.length > 0 && !context.stateGame.winCelebrationShow && !covers(block, win)) || (spot.length > 0 && !covers(block, spot));
	};
	let dims = $state.raw<Record<string, number>>({});
	$effect(() => {
		const to = blocks.map((block) => [block.key, standsBack(block) ? 1 : 0] as const);
		let last = performance.now();
		let frame = 0;
		const step = (t: number) => {
			const move = Math.max(0, t - last) / DIM_MS;
			last = t;
			dims = Object.fromEntries(to.map(([key, goal]) => {
				const from = dims[key] ?? 0;
				return [key, goal > from ? Math.min(goal, from + move) : Math.max(goal, from - move)];
			}));
			frame = to.some(([key, goal]) => dims[key] !== goal) ? requestAnimationFrame(step) : 0;
		};
		if (untrack(() => to.some(([key, goal]) => (dims[key] ?? 0) !== goal))) frame = requestAnimationFrame(step);
		return () => cancelAnimationFrame(frame);
	});
	const dimTint = (d: number) => {
		const channel = (c: number) => Math.round(255 + (c - 255) * d);
		return (channel(0x7a) << 16) | (channel(0x6a) << 8) | channel(0x5e);
	};

	const winTime = (key: string) => {
		const started = winAt[key];
		const elapsed = started === undefined ? -1 : Math.max(0, now - started);
		return elapsed < WIN_MS ? elapsed : -1;
	};
	const poseOf = (key: string) => {
		const a = winAt[key];
		if (a === undefined) return { sx: 1, sy: 1, tilt: 0, lift: 0 };
		const u = (now - a) / WIN_MS;
		const k = beatAt(u);
		const amp = 0.13;
		return {
			sx: k < 0 ? 1 - 0.6 * amp * k : 1 + 0.85 * amp * k,
			sy: 1 + 1.1 * amp * k,
			tilt: (u < 0.48 ? 1 : -1) * 0.035 * Math.max(0, k),
			lift: -0.06 * SYMBOL_SIZE * Math.max(0, k),
		};
	};

	context.eventEmitter.subscribeOnMount({
		blocksSet: ({ bars }) => {
			clearWins();
			blocks = toBlocks(bars);
			show = true;
		},
		blocksSwap: ({ bars }) => {
			clearWins();
			blocks = toBlocks(bars);
		},
		blocksLeave: () => {
			if (!show || blocks.length === 0 || leaving) return;
			clearWins();
			const anchored = anchorBlocks(blocks);
			if (anchored) {
				blocks = anchored;
			} else {
				// the strip is already moving (a resumed round, a feature spin that
				// started without a press): nothing to follow, so just go
				show = false;
				blocks = [];
			}
		},
		blocksClear: () => {
			clearWins();
			show = false;
			blocks = [];
		},
		boardWithAnimateSymbols: ({ symbolPositions }) => {
			if (!show || leaving) return;
			const t = performance.now();
			let started = false;
			for (const b of blocks) {
				if (winAt[b.key] !== undefined && t - winAt[b.key] < WIN_MS) continue;
				if (symbolPositions.some((p) => p.reel >= b.reel && p.reel < b.reel + b.size && p.row >= b.row && p.row < b.row + b.size)) {
					winAt[b.key] = t;
					started = true;
				}
			}
			if (started && !raf) tick(t);
		},
	});
</script>

<!-- Always mounted, shown by `visible`: an {#if} here re-attached the layer
     as the parent's LAST child every time blocks appeared, which put it above
     WildTransfer — the conversion fog never covered a 2x2 person. -->
<BoardContainer>
		<Container visible={show}>
			<BoardMask />
		{#each blocks as block (block.key)}
			{@const dy = offsetOf(block)}
			{#if dy !== null}
				{@const span = block.size * SYMBOL_SIZE}
				<!-- while leaving, the part that was cut off by the board's top edge
				     slides into view with the rest of the block, so back all of it -->
				{@const visibleTop = (block.anchor ? block.row : Math.max(0, block.row)) * SYMBOL_SIZE}
				{@const visibleBottom = (block.anchor ? block.row + block.size : Math.min(BOARD_DIMENSIONS.y, block.row + block.size)) * SYMBOL_SIZE}
				<Container x={block.reel * SYMBOL_SIZE} y={visibleTop + dy}>
					<!-- opaque backing clipped to the visible part of the block; the card
					     art carries its own frame, the same one the 1x1 cards have -->
					<Rectangle width={span} height={visibleBottom - visibleTop} backgroundColor={0x2a2430} />
				</Container>
				<!-- a WILD landing beside the block shoves it too (boardKick); never while it rides the strip out -->
				{@const kick = block.anchor ? { x: 0, y: 0 } : kickOffset(block.reel, block.row, block.size)}
				<Container x={block.reel * SYMBOL_SIZE + kick.x} y={block.row * SYMBOL_SIZE + dy + kick.y}>
					{@const pose = poseOf(block.key)}
					{@const pz = block.anchor ? 1 : pulseScaleBlock(block.reel, block.row, block.size)}
					{@const wv = block.anchor ? { x: 0, y: 0, r: 0, sx: 1, sy: 1 } : wavePose(block.reel, block.row, block.size)}
					<!-- 12-25: this layer takes over a frame after the last reel stops, and the big card used to be at rest from
					     that frame on — its drop and swing (WideReels) were cut off. It goes on with them here. -->
					{@const ld = block.anchor ? { x: 0, y: 0, r: 0, sx: 1, sy: 1 } : blockLandPose(block.reel, block.size)}
					<Container x={span * 0.5 + wv.x + ld.x} y={span * 0.5 + pose.lift + wv.y + ld.y} scale={{ x: pose.sx * pz * wv.sx * ld.sx, y: pose.sy * pz * wv.sy * ld.sy }} rotation={pose.tilt + kick.x * 0.004 + wv.r + ld.r}>
						<!-- round 23: a block the paying line does not reach stands back like the small cards do -->
						{@const dim = dims[block.key] ?? 0}
						{@const win = block.anchor ? -1 : winTime(block.key)}
						{@const land = block.anchor || win >= 0 ? -1 : blockLandAct(block.reel)}
						{@const idle = resting && win < 0 && land < 0
							? framedIdleProgress(idleClock.t, block.reel, block.row, BOARD_DIMENSIONS.x, BOARD_DIMENSIONS.y)
							: -1}
						<Container alpha={1 - 0.4 * dim} tint={dimTint(dim)}>
							<SymbolArt
								symbolInfo={symbolInfoOf(block.symbol).static}
								symbolName={block.symbol.name}
								squareSize={span * fitOf(block.symbol)}
								mode={win >= 0 ? 'win' : land >= 0 ? 'land' : idle >= 0 ? 'idle' : 'none'}
								t={win >= 0 ? win : land >= 0 ? land : Math.max(0, idle)}
							/>
						</Container>
					</Container>
				</Container>
			{/if}
		{/each}
		</Container>
</BoardContainer>
