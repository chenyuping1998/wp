<script lang="ts" module>
	import type { RevealBar } from '../game/typesBookEvent';
	import type { MergePlan, MergeGroup } from '../game/mergePath';
	import type { RawSymbol } from '../game/types';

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
		/**
		 * This spin's blocks spin IN as big symbols (Stone 2026-11-12: 「大格圖騰看起來
		 * 像小格跳成大格，但應該是轉出來就是大格」). `board` is the exact board handed
		 * to the reel engine, every cell tagged `_cell` so the layer can find the
		 * block's cells on the moving strip; `plan` says when each merge widens the
		 * wide reel. Until blocksSet, every block column that has merged spins as
		 * one strip of big cards, and the final blocks ride in on it and land.
		 */
		| { type: 'blocksArrive'; bars: RevealBar[]; board: RawSymbol[][]; plan: MergePlan; tag: string }
		/**
		 * The RGS refused the play (ERR_IPB, ERR_GLE) after blocksLeave: the board that was on screen is settled back
		 * (actor.ts), so the blocks that were riding it off come back where they were.
		 */
		| { type: 'blocksRestore' }
		| { type: 'blocksClear' };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { BlurFilter } from 'pixi.js';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import BoardContainer from './BoardContainer.svelte';
	import { cardKey } from '../game/symbolCards';
	import BoardMask from './BoardMask.svelte';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS, symbolInfoOf } from '../game/constants';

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

	const assetKeyOf = (symbol: RawSymbol) => symbolInfoOf(symbol).static.assetKey;
	// a big WILD overflows its block a little, like the 1x1 WILD overflows its cell
	const fitOf = (symbol: RawSymbol) => (symbol.name === 'W' ? 1.03 : 0.985);
	// 12-17 (C7): a big low (a bare letter) or Scatter sits on the painted low card, as its 1x1 does. Always mounted and
	// switched by `visible` so it can never be appended above the letter.
	const blockCard = (symbol: RawSymbol) => cardKey(symbol.name);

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

	// ── arriving: the wide reel ─────────────────────────────────────────────
	type Arrive = { bars: RevealBar[]; groups: MergeGroup[]; tag: string; t0: number };
	let arrive = $state.raw<Arrive | null>(null);
	let now = $state(0);
	let raf = 0;
	const tick = (t: number) => {
		now = t;
		raf = requestAnimationFrame(tick);
	};
	const stopTicker = () => cancelAnimationFrame(raf);
	onDestroy(stopTicker);

	// the strip's cards: persons and tablets, never a Scatter or a WILD
	const STRIP = ['H1', 'L1', 'H3', 'L3', 'H2', 'L2', 'H4', 'L4'];
	const stripSymbol = (seed: number) => {
		let h = Math.imul(seed, 2654435761) >>> 0;
		h = (h ^ (h >>> 15)) >>> 0;
		return { name: STRIP[h % STRIP.length] } as RawSymbol;
	};

	/**
	 * Where the block reel's strip is: `dy` is how far the reel's board rows sit
	 * below their landed place (0 once it has landed), `pad` how many padding rows
	 * follow the board on the strip ([board 6, padding, previous 6] while it
	 * spins). Null until the engine has put this spin's board on the strip.
	 */
	const stripOf = (reelIndex: number, tag: string) => {
		const reel = context.stateGame.board[reelIndex];
		if (!reel) return null;
		const symbols = reel.reelState.symbols;
		const head = symbols.find((x) => (x.rawSymbol as RawSymbol & { _cell?: string })._cell === `${tag}:${reelIndex}:0`);
		if (!head) return null;
		const dy = head.symbolY() - (head.symbolIndex + 0.5) * SYMBOL_SIZE;
		const pad = symbols.length > BOARD_DIMENSIONS.y ? symbols.length - 2 * BOARD_DIMENSIONS.y : 0;
		return { dy, pad, motion: reel.reelState.motion };
	};

	/** The merged column ranges of a block at `t` seconds: widest first, no overlaps. */
	const spansAt = (group: MergeGroup, t: number) => {
		const live = group.spans.filter((span) => span.at <= t).sort((a, b) => b.cols[1] - a.cols[1]);
		const out: [number, number][] = [];
		for (const span of live) {
			const [c, w] = span.cols;
			if (out.some(([oc, ow]) => c < oc + ow && oc < c + w)) continue;
			out.push([c, w]);
		}
		return out;
	};

	type Card = { key: string; x: number; y: number; size: number; symbol: RawSymbol };
	type Band = { key: string; x: number; y: number; width: number; height: number };
	const boardH = BOARD_DIMENSIONS.y * SYMBOL_SIZE;

	const arriving = $derived.by(() => {
		void now;
		if (!arrive) return null;
		const t = (now - arrive.t0) / 1000;
		const cards: Card[] = [];
		const bands: Band[] = [];
		let motion: string | null = null;
		let lead: number | null = null;
		for (const bar of arrive.bars) {
			if (bar.size < 2) continue;
			const strip = stripOf(bar.reel, arrive.tag);
			if (!strip) continue;
			motion ??= strip.motion;
			lead ??= strip.dy;
			const group = arrive.groups.find((g) => g.reel === bar.reel);
			// padding region of the strip, in board px. It starts under the bar's last
			// block, which often runs past the board's bottom edge (the engine's strip
			// knows only the six board rows, the block does not end there)
			const lastRow = (bar.symbols.length - 1) * bar.size - bar.offset;
			const padTop = Math.max(BOARD_DIMENSIONS.y, lastRow + bar.size) * SYMBOL_SIZE + strip.dy;
			const padEnd = (BOARD_DIMENSIONS.y + strip.pad) * SYMBOL_SIZE + strip.dy;
			if (group && strip.pad > 0) {
				for (const [c, w] of spansAt(group, t)) {
					const size = w * SYMBOL_SIZE;
					const top = Math.max(0, padTop);
					const bottom = Math.min(boardH, padEnd);
					if (bottom > top) bands.push({ key: `b${c}:${w}`, x: c * SYMBOL_SIZE, y: top, width: size, height: bottom - top });
					const j0 = Math.max(0, Math.floor((0 - padTop) / size));
					for (let j = j0; padTop + j * size < Math.min(boardH, padEnd); j++) {
						cards.push({
							key: `s${c}:${w}:${j}`,
							x: c * SYMBOL_SIZE,
							y: padTop + j * size,
							size,
							symbol: stripSymbol(bar.reel * 97 + c * 13 + w * 7 + j),
						});
					}
				}
			}
			// the landing blocks themselves, riding at the head of the strip
			bar.symbols.forEach((symbol, k) => {
				const row = k * bar.size - bar.offset;
				const y = row * SYMBOL_SIZE + strip.dy;
				const size = bar.size * SYMBOL_SIZE;
				if (y + size <= 0 || y >= boardH) return;
				bands.push({ key: `t${bar.reel}:${k}`, x: bar.reel * SYMBOL_SIZE, y: Math.max(0, y), width: size, height: Math.min(boardH, y + size) - Math.max(0, y) });
				cards.push({ key: `t${bar.reel}:${k}`, x: bar.reel * SYMBOL_SIZE, y, size, symbol });
			});
		}
		return { cards, bands, motion, lead };
	});

	if (typeof window !== 'undefined' && /[?&]hmdebug=1(&|$)/.test(window.location.search)) {
		(window as unknown as { __WA_ARRIVE__: () => unknown }).__WA_ARRIVE__ = () => ({
			arriving,
			strips: arrive?.bars.filter((b) => b.size > 1).map((b) => ({ reel: b.reel, strip: stripOf(b.reel, arrive!.tag) })),
			t: arrive ? (performance.now() - arrive.t0) / 1000 : null,
			spans: arrive?.groups.map((g) => g.spans),
		});
	}

	// the cards blur like the reels they replace (ReelMotion.svelte)
	const blurFilter = new BlurFilter({ strengthX: 0, strengthY: 0, quality: 4, kernelSize: 15 });
	const blurFilters = [blurFilter];
	// Same strength the reels reach at full speed (createReelBlur: 0.036 x the
	// reel's px/ms, capped), set from the reel's motion rather than sampled per
	// frame: the strip and the reels next to it must read as one machine.
	const SPIN_BLUR = SYMBOL_SIZE * Math.min(0.14, ((SYMBOL_SIZE * 27) / 1000) * 0.036);
	let blurOn = $state(false);
	$effect(() => {
		const motion = arriving?.motion ?? 'stopped';
		const amount = motion === 'spinning' ? SPIN_BLUR : motion === 'bouncing' ? SYMBOL_SIZE * 0.018 : 0;
		blurFilter.strengthY = amount;
		blurOn = amount > 0.1;
	});
	onDestroy(() => blurFilter.destroy());

	context.eventEmitter.subscribeOnMount({
		blocksSet: ({ bars }) => {
			arrive = null;
			stopTicker();
			blocks = toBlocks(bars);
			show = true;
		},
		blocksArrive: ({ bars, plan, tag }) => {
			if (!bars.some((bar) => bar.size > 1)) return;
			arrive = { bars, groups: plan.groups, tag, t0: performance.now() };
			show = true;
			stopTicker();
			raf = requestAnimationFrame(tick);
		},
		blocksSwap: ({ bars }) => {
			blocks = toBlocks(bars);
		},
		blocksLeave: () => {
			if (!show || blocks.length === 0 || leaving) return;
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
		blocksRestore: () => {
			arrive = null;
			stopTicker();
			blocks = blocks.map(({ anchor: _anchor, ...block }) => block);
			show = blocks.length > 0;
		},
		blocksClear: () => {
			arrive = null;
			stopTicker();
			show = false;
			blocks = [];
		},
	});
</script>

<!-- Always mounted, shown by `visible`: an {#if} here re-attached the layer
     as the parent's LAST child every time blocks appeared, which put it above
     WildTransfer — the conversion fog never covered a 2x2 person. -->
<!-- Always mounted, shown by `visible`, and every list in its OWN container:
     pixi-svelte appends a newly created child at the end of its parent, so an
     {#if} or a keyed list sharing a parent reorders the layers as items come
     and go (the {#if} once put this layer above WildTransfer, so a 2x2 person
     was never fogged; a strip backing created after a card covered the card). -->
<BoardContainer>
	<Container visible={show}>
		<BoardMask />
		<Container label="blocks-landed">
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
					<Container x={block.reel * SYMBOL_SIZE} y={block.row * SYMBOL_SIZE + dy}>
						<Sprite
							key={blockCard(block.symbol) ?? 'tlCardLow'}
							visible={!!blockCard(block.symbol)}
							anchor={0.5}
							x={span * 0.5}
							y={span * 0.5}
							width={span * 0.985}
							height={span * 0.985}
						/>
						<Sprite
							key={assetKeyOf(block.symbol)}
							anchor={0.5}
							x={span * 0.5}
							y={span * 0.5}
							width={span * fitOf(block.symbol)}
							height={span * fitOf(block.symbol)}
						/>
					</Container>
				{/if}
			{/each}
		</Container>
		<Container label="blocks-wide-reel" filters={blurOn ? blurFilters : []}>
			<Container label="wide-reel-backing">
				{#each arriving?.bands ?? [] as band (band.key)}
					<Rectangle x={band.x} y={band.y} width={band.width} height={band.height} backgroundColor={0x2a2430} />
				{/each}
			</Container>
			<Container label="wide-reel-cards">
				{#each arriving?.cards ?? [] as card (card.key)}
					<Sprite
						key={blockCard(card.symbol) ?? 'tlCardLow'}
						visible={!!blockCard(card.symbol)}
						anchor={0.5}
						x={card.x + card.size * 0.5}
						y={card.y + card.size * 0.5}
						width={card.size * 0.985}
						height={card.size * 0.985}
					/>
					<Sprite
						key={assetKeyOf(card.symbol)}
						anchor={0.5}
						x={card.x + card.size * 0.5}
						y={card.y + card.size * 0.5}
						width={card.size * fitOf(card.symbol)}
						height={card.size * fitOf(card.symbol)}
					/>
				{/each}
			</Container>
		</Container>
	</Container>
</BoardContainer>
