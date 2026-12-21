<script lang="ts" module>
	import type { RevealBar } from '../game/typesBookEvent';
	import type { Position } from '../game/types';

	export type EmitterEventBlocks =
		/** the settled board's wide reels: draw every block of 2x2 and up as one symbol */
		| { type: 'blocksSet'; bars: RevealBar[] }
		/** swap block art after the conversion reveal (WILD cards) */
		| { type: 'blocksSwap'; bars: RevealBar[] }
		| { type: 'blocksPaylineHit'; pass: number; cells: Position[] }
		/**
		 * The next spin is starting: the blocks stay drawn and ride the reel strip
		 * off the board in one piece, then disappear on their own (抄錄 §3.2 "下一手
		 * 開轉時大格被整塊推走").
		 */
		| { type: 'blocksLeave' }
		| { type: 'blocksClear' };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Container, Rectangle } from 'pixi-svelte';

	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS, symbolInfoOf } from '../game/constants';
	import type { RawSymbol } from '../game/types';
	import { kickOffset } from '../game/boardKick.svelte';
	import { pulseScaleBlock } from '../game/symbolPulse.svelte';
	import { wavePose } from '../game/boardWave.svelte';
	import SymbolArt from './SymbolArt.svelte';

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

	const infoOf = (symbol: RawSymbol) => symbolInfoOf(symbol).static;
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

	// Match the small cards' timing: compress on contact, jump early, then settle.
	const WIN_MS = 470;
	const BEAT = [[0, 0], [0.075, -0.46], [0.26, 1], [0.46, 0.36], [0.62, -0.13], [0.79, 0.18], [1, 0]];
	const beatAt = (u: number) => {
		if (u <= 0 || u >= 1) return 0;
		for (let i = 1; i < BEAT.length; i++) {
			const [a, x] = BEAT[i - 1], [b, y] = BEAT[i];
			if (u <= b) { const v = (u - a) / (b - a); return x + (y - x) * v * v * (3 - 2 * v); }
		}
		return 0;
	};
	// 2026-12-20: a block plays the SAME Spine act as its 1x1 card (design/qa_symbols/spray_acts.mjs), drawn at the
	// block's size — its own win gag on a hit, its own landing when the board settles. The squash above stays, lighter,
	// as the body under the act.
	const ACT_WIN_MS = 970;
	const ACT_LAND_MS = 700;
	type BlockHit = { at: number; pass?: number; carry: number };
	let winAt = $state<Record<string, BlockHit>>({});
	let landAt = $state(-1);
	let now = $state(0);
	let raf = 0;
	const busy = (t: number) =>
		(landAt >= 0 && t - landAt < ACT_LAND_MS) || Object.values(winAt).some(({ at }) => t - at < ACT_WIN_MS);
	const tick = (t: number) => {
		now = t;
		raf = busy(t) ? requestAnimationFrame(tick) : 0;
	};
	const actOf = (block: Block): { mode: 'win' | 'land' | 'none'; t: number } => {
		if (block.anchor) return { mode: 'none', t: 0 };
		const hit = winAt[block.key];
		if (hit && now - hit.at < ACT_WIN_MS) return { mode: 'win', t: Math.max(0, now - hit.at) };
		if (landAt >= 0 && now - landAt < ACT_LAND_MS) return { mode: 'land', t: Math.max(0, now - landAt) };
		return { mode: 'none', t: 0 };
	};
	const startLand = () => {
		landAt = performance.now();
		now = landAt;
		if (!raf) raf = requestAnimationFrame(tick);
	};
	const motionAt = (hit: BlockHit, at: number) => {
		const elapsed = Math.max(0, at - hit.at);
		return beatAt(elapsed / WIN_MS) + hit.carry * Math.max(0, 1 - elapsed / 95) ** 2;
	};
	const poseOf = (block: Block) => {
		const hit = block.anchor ? undefined : winAt[block.key];
		const k = hit ? motionAt(hit, now) : 0;
		// Reduce scaling on larger blocks so the art stays legible against the board mask.
		const amp = 0.55 * Math.sqrt(2 / block.size);
		return {
			active: !!hit && now - hit.at < WIN_MS,
			sx: 1 + (k < 0 ? -0.14 : 0.08) * amp * k,
			sy: 1 + 0.19 * amp * k,
			tilt: 0.036 * amp * k,
			lift: -0.16 * SYMBOL_SIZE * k,
		};
	};
	const hitsBlock = (b: Block, { reel, row }: Position) =>
		reel >= b.reel && reel < b.reel + b.size && row >= b.row && row < b.row + b.size;
	const animateHits = (cells: Position[], pass?: number) => {
		if (!show || leaving) return;
		const at = performance.now();
		let hit = false;
		for (const block of blocks) {
			const prev = winAt[block.key];
			if (prev && (pass === undefined ? at - prev.at < WIN_MS : prev.pass === pass)) continue;
			if (!cells.some((cell) => hitsBlock(block, cell))) continue;
			winAt[block.key] = { at, pass, carry: prev ? motionAt(prev, at) : 0 };
			hit = true;
		}
		if (!hit) return;
		now = at;
		if (!raf) raf = requestAnimationFrame(tick);
	};
	const clearHits = () => {
		if (raf) cancelAnimationFrame(raf);
		raf = 0;
		winAt = {};
		landAt = -1;
	};
	onDestroy(clearHits);

	context.eventEmitter.subscribeOnMount({
		blocksSet: ({ bars }) => {
			clearHits();
			blocks = toBlocks(bars);
			show = true;
			if (blocks.length) startLand();
		},
		blocksSwap: ({ bars }) => {
			clearHits();
			blocks = toBlocks(bars);
		},
		blocksLeave: () => {
			if (!show || blocks.length === 0 || leaving) return;
			clearHits();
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
			clearHits();
			show = false;
			blocks = [];
		},
		blocksPaylineHit: ({ pass, cells }) => animateHits(cells, pass),
		boardWithAnimateSymbols: ({ symbolPositions, highlight = true }) => {
			if (highlight) animateHits(symbolPositions);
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
					{@const pose = poseOf(block)}
					{@const pz = block.anchor || pose.active ? 1 : pulseScaleBlock(block.reel, block.row, block.size)}
					{@const wv = block.anchor ? { x: 0, y: 0, r: 0, sx: 1, sy: 1 } : wavePose(block.reel, block.row, block.size)}
					<Container label={`score-block:${block.key}`} x={span * 0.5 + wv.x} y={span * 0.5 + pose.lift + wv.y} scale={{ x: pose.sx * pz * wv.sx, y: pose.sy * pz * wv.sy }} rotation={pose.tilt + kick.x * 0.004 + wv.r}>
						<!-- round 23: a block the paying line does not reach stands back like the small cards do -->
						{@const sw = context.stateGame.winningCells}
						{@const sp = context.stateGame.spotCells}
						{@const dimmed = (sw.length > 0 && !context.stateGame.winCelebrationShow && !sw.some((c) => c.reel >= block.reel && c.reel < block.reel + block.size && c.row >= block.row && c.row < block.row + block.size)) || (sp.length > 0 && !sp.some((c) => c.reel >= block.reel && c.reel < block.reel + block.size && c.row >= block.row && c.row < block.row + block.size))}
						{@const info = infoOf(block.symbol)}
						{@const act = actOf(block)}
						<Container alpha={dimmed ? 0.6 : 1} tint={dimmed ? 0x6f6696 : 0xffffff}>
							<SymbolArt
								symbolInfo={info}
								symbolName={block.symbol.name}
								mode={act.mode}
								t={act.t}
								scale={(span * fitOf(block.symbol)) / (SYMBOL_SIZE * info.sizeRatios.width)}
							/>
						</Container>
					</Container>
				</Container>
			{/if}
		{/each}
		</Container>
</BoardContainer>
