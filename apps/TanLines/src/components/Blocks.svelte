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
	import { onDestroy, untrack } from 'svelte';
	import { BlurFilter } from 'pixi.js';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import BoardContainer from './BoardContainer.svelte';
	import { cardKey } from '../game/symbolCards';
	import { frameActAt } from '../game/symbolFrameAct';
	import WarpSprite from './WarpSprite.svelte';
	import { cardBeat, CARD_BEAT_MS } from '../game/cardBeat';
	import { getSymbolWinMotion } from '../game/symbolWinMotion';
	import { getSymbolLandMotion, LAND_MS, LAND_TURBO_PACE } from '../game/symbolLandMotion';
	import { symbolIdleFrame } from '../game/symbolIdleMotion';
	import { idleClock, useIdleClock } from '../game/idleClock.svelte';
	import { idlePhase } from '../game/idleBreathe';
	import { isTurbo } from '../game/timeScale';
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

	// ── a paying block answers (Tan Lines 12-20) ────────────────────────────────
	// The 1x1 cells under a block run their win in SymbolWinAnim, hidden by this layer: the big card on top of them,
	// the picture the whole machine is about, stood dead still through its own win. Now a block with any of its
	// cells in the volley swells once and settles into a slow breath, plays its person's drawn act (the same
	// drawings as the 1x1 card, on the same 512 canvas) and keeps its light; the blocks that are not paying stand
	// down with the cells (ReelSymbol's dim).
	// A block is paying while a cell under it is in the volley (`winningCells`) OR still running its win
	// (`symbolState === 'win'`, the rule ReelSymbol's dim follows): in the idle replay each reel's volley replaces
	// `winningCells` as the runner crosses, so going by the array alone a block lit on reel 3 dropped to the dim and
	// lost its act the moment the runner reached reel 5, 0.2 s into a 0.97 s win.
	const cellsUnder = (block: Block): ReelSymbolRef[] => {
		const out: ReelSymbolRef[] = [];
		for (let reel = block.reel; reel < block.reel + block.size; reel++) {
			const symbols = context.stateGame.board[reel]?.reelState.symbols;
			if (!symbols) continue;
			for (let row = Math.max(0, block.row); row < Math.min(BOARD_DIMENSIONS.y, block.row + block.size); row++) {
				if (symbols[row]) out.push(symbols[row]);
			}
		}
		return out;
	};
	const paying = (block: Block) =>
		context.stateGame.winningCells.some(
			(cell) => cell.reel >= block.reel && cell.reel < block.reel + block.size && cell.row >= block.row && cell.row < block.row + block.size,
		) ||
		(!block.anchor && cellsUnder(block).some((symbol) => symbol.symbolState === 'win'));

	let winNow = $state(0);
	let winRaf = 0;
	const winStart = new Map<string, number>();
	// A block that has just stopped paying lets its swell go over RELEASE_MS instead of snapping back: the breath is
	// wherever it is when the cells' hold ends (filmed 12-21: a 1.3 px jump of every edge on the last frame).
	const RELEASE_MS = 150;
	const winOut = new Map<string, { start: number; end: number }>();
	// The stand-down of the blocks that are NOT paying, the same as a cell's (SymbolSprite: 140 ms ease to alpha 0.38
	// and the violet tint; released at once under a full-screen celebration). It was a one-frame cut to a plain 0.42
	// next to cells that eased and tinted.
	// Each block eases on its OWN value. One shared amount (the first 12-21 build) made a paying block take the whole
	// dim the moment its volley ended, since it stopped being "paying" in the same tick the dim began to lift: filmed
	// as a one-frame drop to dark and a climb back. A cell never does that, because its sprite eases by itself.
	const DIM_MS = 140;
	const DIM_ALPHA = 0.38;
	const DIM_TINT = 0x6a5aa0;
	let dimBy = $state<Record<string, number>>({});
	let stepAt = 0;
	const dimming = () => context.stateGame.winningCells.length > 0 && !context.stateGame.winCelebrationShow;
	const dimTargetOf = (block: Block, on: boolean) => (on && !block.anchor && !paying(block) ? 1 : 0);
	$effect(() => {
		const on = dimming();
		const now = performance.now();
		if (context.stateGame.winCelebrationShow && untrack(() => Object.keys(dimBy).length > 0)) dimBy = {};
		let any = false;
		let moving = false;
		// a block that left the board while still paying (the next spin began inside its hold) would keep the loop
		// below running for good: its key is never visited again
		for (const key of winStart.keys()) if (!blocks.some((block) => block.key === key)) winStart.delete(key);
		for (const block of blocks) {
			if (paying(block)) {
				any = true;
				if (!winStart.has(block.key)) winStart.set(block.key, now);
				winOut.delete(block.key);
			} else if (winStart.has(block.key)) {
				winOut.set(block.key, { start: winStart.get(block.key)!, end: now });
				winStart.delete(block.key);
			}
			if (untrack(() => dimBy[block.key] ?? 0) !== dimTargetOf(block, on)) moving = true;
		}
		if (!any && !moving && !(landAt > 0 && (now - landAt) * landPace < LAND_MS)) return;
		if (winRaf) return;
		const step = (t: number) => {
			const dt = Math.max(0, t - stepAt);
			stepAt = t;
			winNow = t;
			const active = dimming();
			let unsettled = false;
			for (const block of blocks) {
				const target = dimTargetOf(block, active);
				const current = dimBy[block.key] ?? 0;
				if (current === target) continue;
				const next = current < target ? Math.min(target, current + dt / DIM_MS) : Math.max(target, current - dt / DIM_MS);
				dimBy[block.key] = next;
				if (next !== target) unsettled = true;
			}
			for (const [key, out] of winOut) if (t - out.end >= RELEASE_MS) winOut.delete(key);
			for (const key of winStart.keys()) if (!blocks.some((block) => block.key === key)) winStart.delete(key);
			const landing = landAt > 0 && (t - landAt) * landPace < LAND_MS;
			winRaf = winStart.size > 0 || winOut.size > 0 || unsettled || landing ? requestAnimationFrame(step) : 0;
		};
		winNow = now;
		stepAt = now;
		winRaf = requestAnimationFrame(step);
	});
	onDestroy(() => cancelAnimationFrame(winRaf));
	/** ms into this block's win, or -1 */
	const winMs = (block: Block) => {
		// `winNow` is read FIRST, whatever the answer: the Map is not reactive, so a template that found no start on
		// its first pass had read nothing that changes and never asked again. The block stood still through every
		// win (filmed 12-21: its picture identical to the frame for 330 ms of a win it was lit for).
		const at = winNow;
		const start = winStart.get(block.key);
		return start !== undefined && paying(block) ? Math.max(0, at - start) : -1;
	};
	/**
	 * A paying block takes the same beat as a 1x1 card (game/cardBeat.ts), sized so the spring is about as many pixels
	 * proud as it can be without covering its neighbours: a 2x2 gets half a cell card's share, a 6x6 a sixth.
	 */
	const REST_BEAT = { scaleX: 1, scaleY: 1, dy: 0 };
	const beatOf = (block: Block, ms: number) => {
		const at = winNow; // read first, as in winMs: the Maps are not reactive
		const amount = Math.min(0.6, 1.2 / block.size);
		if (ms >= 0) return cardBeat(ms, amount);
		const out = winOut.get(block.key);
		if (!out || out.end - out.start >= CARD_BEAT_MS) return REST_BEAT;
		// cut short: let what is left of the beat go over RELEASE_MS
		return cardBeat(out.end - out.start, amount * (1 - Math.min(1, Math.max(0, at - out.end) / RELEASE_MS)));
	};
	/**
	 * The symbol's own win move (game/symbolWinMotion.ts), which a block never played. A letter has room to move on its
	 * still card and plays it whole; a painted card fills the block, so it only leans into it.
	 */
	let landAt = 0;
	let landPace = 1;
	const REST_MOVE = { scaleX: 1, scaleY: 1, rotation: 0, dx: 0, dy: 0 };
	const moveOf = (block: Block, ms: number) => {
		const letter = block.symbol.name.startsWith('L');
		if (ms < 0) {
			if (block.anchor) return REST_MOVE;
			// just landed: the symbol's own landing, as its 1x1 has (a block used to arrive and freeze)
			const landed = winNow - landAt;
			if (landAt > 0 && landed >= 0 && landed * landPace < LAND_MS)
				return scaled(getSymbolLandMotion(block.symbol.name).frame(landed * landPace), letter ? 0.8 : 1 / block.size);
			// settled: its idle, the same few pixels whatever the block's size (C7), and still while the board is dimmed
			if (!idling || dimOf(block) > 0) return REST_MOVE;
			return scaled(symbolIdleFrame(block.symbol.name, idleClock.t, idlePhase(block.reel, Math.max(0, block.row))), letter ? 0.8 : 1 / block.size);
		}
		return scaled(getSymbolWinMotion(block.symbol.name).frame(ms), letter ? 1 : 0.6 / block.size);
	};
	const scaled = (frame: typeof REST_MOVE, k: number) => {
		return {
			scaleX: 1 + (frame.scaleX - 1) * k,
			scaleY: 1 + (frame.scaleY - 1) * k,
			rotation: frame.rotation * k,
			dx: frame.dx * k,
			dy: frame.dy * k,
		};
	};
	/** how far this block stands down, 0..1 */
	const dimOf = (block: Block) => (block.anchor ? 0 : (dimBy[block.key] ?? 0));
	const dimTint = (d: number) => {
		if (d < 0.01) return 0xffffff;
		const channel = (shift: number) => Math.round(0xff + (((DIM_TINT >> shift) & 0xff) - 0xff) * d);
		return (channel(16) << 16) | (channel(8) << 8) | channel(0);
	};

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
	// settled and nothing arriving or leaving: the blocks idle (moveOf)
	const idling = $derived(show && blocks.length > 0 && !arrive && !blocks.some((block) => block.anchor));
	$effect(() => {
		if (idling) return useIdleClock();
	});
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

	// the cells under these spins' blocks are not drawn (stateGame.coverTags)
	let landedTag: string | undefined;
	const cover = (...tags: (string | undefined)[]) => {
		context.stateGame.coverTags = tags.filter((tag): tag is string => !!tag);
	};

	context.eventEmitter.subscribeOnMount({
		blocksSet: ({ bars }) => {
			// only blocks that spun in land; a restored or resumed board is simply there
			landAt = arrive ? performance.now() : 0;
			landPace = isTurbo() ? LAND_TURBO_PACE : 1;
			landedTag = arrive?.tag;
			cover(landedTag);
			arrive = null;
			stopTicker();
			dimBy = {};
			blocks = toBlocks(bars);
			show = true;
		},
		blocksArrive: ({ bars, plan, tag }) => {
			if (!bars.some((bar) => bar.size > 1)) return;
			arrive = { bars, groups: plan.groups, tag, t0: performance.now() };
			// last spin's block may still be riding off
			cover(blocks.length > 0 ? landedTag : undefined, tag);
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
				cover();
			}
		},
		blocksRestore: () => {
			arrive = null;
			stopTicker();
			blocks = blocks.map(({ anchor: _anchor, ...block }) => block);
			show = blocks.length > 0;
			cover(show ? landedTag : undefined);
		},
		blocksClear: () => {
			arrive = null;
			stopTicker();
			dimBy = {};
			show = false;
			blocks = [];
			cover();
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
					{@const ms = winMs(block)}
					{@const beat = beatOf(block, ms)}
					{@const move = moveOf(block, ms)}
					{@const act = ms >= 0 ? frameActAt(assetKeyOf(block.symbol), ms) : null}
					{@const dim = dimOf(block)}
					<Container x={block.reel * SYMBOL_SIZE} y={block.row * SYMBOL_SIZE + dy + beat.dy * SYMBOL_SIZE} alpha={1 - (1 - DIM_ALPHA) * dim}>
						<Sprite
							key={cardKey(block.symbol.name, ms >= 0) ?? 'tlCardLow'}
							visible={!!blockCard(block.symbol)}
							tint={dimTint(dim)}
							anchor={0.5}
							x={span * 0.5}
							y={span * 0.5}
							width={span * 0.985}
							height={span * 0.985}
						/>
						{@const swapKey = act?.mode === 'swap' ? act.key : null}
						<!-- the art and, on top, the moving part of an 'over' act: bendable meshes on one grid (game/flowWarp.ts),
						     always mounted (a child created later is appended on top) -->
						<WarpSprite
							key={swapKey ?? assetKeyOf(block.symbol)}
							tint={dimTint(dim)}
							x={span * (0.5 + move.dx)}
							y={span * (0.5 + move.dy)}
							rotation={move.rotation}
							width={span * fitOf(block.symbol) * beat.scaleX * move.scaleX * (swapKey ? act!.scale : 1)}
							height={span * fitOf(block.symbol) * beat.scaleY * move.scaleY * (swapKey ? act!.scale : 1)}
							warp={act?.warp ?? null}
						/>
						<WarpSprite
							key={act?.mode === 'over' && act.key ? act.key : 'tlCardLow'}
							visible={act?.mode === 'over' && !!act.key}
							x={span * (0.5 + move.dx)}
							y={span * (0.5 + move.dy)}
							rotation={move.rotation}
							width={span * fitOf(block.symbol) * beat.scaleX * move.scaleX}
							height={span * fitOf(block.symbol) * beat.scaleY * move.scaleY}
							warp={act?.warp ?? null}
						/>
						<!-- the same painted gold frame a paying 1x1 card wears; on the card when the card moves, still when it does not -->
						<Sprite
							key="tlWinFrameBig"
							visible={ms >= 0}
							alpha={Math.min(1, Math.max(0, ms) / 80)}
							anchor={0.5}
							x={span * (0.5 + (blockCard(block.symbol) ? 0 : move.dx))}
							y={span * (0.5 + (blockCard(block.symbol) ? 0 : move.dy))}
							rotation={blockCard(block.symbol) ? 0 : move.rotation}
							width={span * (blockCard(block.symbol) ? 1 : beat.scaleX * move.scaleX)}
							height={span * (blockCard(block.symbol) ? 1 : beat.scaleY * move.scaleY)}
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
