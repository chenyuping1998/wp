<script lang="ts" module>
	import { blockLandAct, blockLandPose } from '../game/reelLand.svelte';
	import type { MergePlan } from '../game/mergePath';
	import type { RevealBar } from '../game/typesBookEvent';

	export type EmitterEventWideReels =
		/**
		 * the spin just started: run the merge schedule for this reveal's blocks (SPEC §2.2);
		 * `bars` are the blocks as they will land (persons before a conversion), so the
		 * wide strip can spin into exactly what Blocks.svelte draws afterwards
		 */
		| { type: 'mergeShow'; plan: MergePlan; bars: RevealBar[] }
		/**
		 * 12-25: the slides have started, and this is when each block really lands and which beats of the music pass
		 * while it spins on (reelRhythm.plan, performance.now() ms)
		 */
		| { type: 'mergeTiming'; stops: { reel: number; size: number; at: number; beatsAt: number[] }[] }
		| { type: 'mergeHide' };
</script>

<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import { BlurFilter } from 'pixi.js';
	import { Container, Rectangle, Sprite, getContextApp } from 'pixi-svelte';

	import BoardContainer from './BoardContainer.svelte';
	import BoardMask from './BoardMask.svelte';
	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, BOARD_DIMENSIONS, symbolInfoOf } from '../game/constants';
	import { musicClock } from '../game/musicClock';
	import { REF_TIMING } from '../game/refTiming';
	import { createSprayReelBlur } from 'utils-slots';
	import type { RawSymbol } from '../game/types';
	import { createWideStrip, stepWideStrip, type StripCell, type WideStrip } from '../game/wideStrip';
	import NineSlice from './NineSlice.svelte';
	import SymbolArt from './SymbolArt.svelte';

	// block frame art (773 px square): ink 4 px in, the band 39 px wide; drawn
	// with a 7-unit band round a strip of 96-unit cells
	const BLOCK_ART = { margin: 4, slice: 60 };
	const BLOCK_K = 7 / 39;
	const H = SYMBOL_SIZE;
	const ROWS = BOARD_DIMENSIONS.y;

	const context = getContext();
	const app = getContextApp();

	/** a merged block's lit frame: every beat strikes it again (`struck` performance.now, `force` 0..1); `out` = the landing, it goes dark */
	type Frame = { key: string; start: number; width: number; struck: number; force: number; out: number };
	type Panel = { key: string; start: number; width: number };

	let frames = $state<Frame[]>([]);
	let panels = $state<Panel[]>([]);
	let timers: ReturnType<typeof setTimeout>[] = [];
	let clock = $state(0);
	let raf = 0;

	// ── the wide strip ─────────────────────────────────────────────────────────
	//
	// A merged reel used to spin as its separate small reels under a translucent
	// panel, and only became big symbols when Blocks.svelte drew them after the
	// stop: a 2x2 reel read as small art spinning that turned big on landing.
	// Now every block, 2x2 to 6x6, spins as ONE strip of size x size symbols
	// from the start of the spin:
	//
	//   - it rides the first reel of the block: every `size` cells of that reel's
	//     strip form one big cell, drawn at the cells' own positions, so speed,
	//     stop and bounce are the engine's, frame for frame (the block's other
	//     reels already follow the first one, stateGame.spinOptions);
	//   - grouping is stored on the reel symbols themselves, so when the engine
	//     rebuilds its strip (new cells on top, the visible ones kept) nothing on
	//     screen regroups or pops;
	//   - the landing cells (the board's first column) are grouped by the block's
	//     own rows (offset included) as soon as they appear far up the strip, so
	//     the strip lands exactly on the blocks Blocks.svelte then draws over it;
	//   - cells already on screen when the strip takes over stay transparent (the
	//     small reels keep showing through) and big symbols run in from the top.
	let strips: WideStrip[] = [];
	let views = $state<{ key: string; reel: number; size: number; cells: StripCell[] }[]>([]);
	const blurFilter = new BlurFilter({ strengthX: 0, strengthY: 0, quality: 4, kernelSize: 15 });
	const blurFilters = [blurFilter];
	const blur = createSprayReelBlur(H);
	let blurOn = $state(false);

	const updateStrip = (strip: WideStrip): StripCell[] => {
		const reel = context.stateGame.board[strip.reel];
		return reel ? stepWideStrip(strip, reel.reelState.symbols) : [];
	};

	onMount(() => {
		const ticker = app.stateApp.pixiApplication?.ticker;
		const update = () => {
			if (!strips.length) {
				if (views.length) views = [];
				blurOn = false;
				return;
			}
			views = strips.map((strip) => ({ key: strip.key, reel: strip.reel, size: strip.size, cells: updateStrip(strip) }));
			const lead = context.stateGame.board[strips[0].reel];
			const first = lead?.reelState.symbols[0];
			const amount = blur.sample({
				now: performance.now(),
				key: first?.id,
				offset: first ? first.symbolY() - first.symbolIndex * H : 0,
				motion: lead?.reelState.fakeSpin && lead?.reelState.motion !== 'spinning' ? 'fake' : lead?.reelState.motion ?? 'stopped',
				fullSpeed: lead?.reelState.spinOptions().reelSpinSpeed,
			});
			blurFilter.strengthY = amount;
			blurOn = amount > 0.1;
		};
		ticker?.add(update);
		return () => {
			ticker?.remove(update);
			blurFilter.destroy();
		};
	});

	const assetKeyOf = (symbol: RawSymbol) => symbolInfoOf(symbol).static.assetKey;
	// identical to Blocks.svelte, so the hand-over at the stop is invisible
	const fitOf = (symbol: RawSymbol) => ((symbol as { name: string }).name === 'W' ? 1.03 : 0.985);

	const clear = () => {
		for (const t of timers) clearTimeout(t);
		timers = [];
		frames = [];
		panels = [];
		strips = [];
	};
	/** at a wall-clock moment (performance.now); `fn` gets the seconds still left to it, for the sound's own delay */
	const AHEAD_MS = 14;
	const at = (when: number, fn: (left: number) => void) => {
		timers.push(setTimeout(() => fn(Math.max(0, when - performance.now()) / 1000), Math.max(0, when - AHEAD_MS - performance.now())));
	};

	// runs only while a frame is lit
	const tick = (now: number) => {
		clock = now;
		raf = frames.length ? requestAnimationFrame(tick) : 0;
	};
	const strike = (panel: { reel: number; size: number }, force: number) => {
		const key = `frame-${panel.reel}`;
		frames = [
			...frames.filter((f) => f.key !== key),
			{ key, start: panel.reel, width: panel.size, struck: performance.now(), force, out: Infinity },
		];
		if (!raf) raf = requestAnimationFrame(tick);
	};
	/** 0..1: the beat's own light, struck and dying away before the next */
	const glowOf = (frame: Frame) => frame.force * Math.exp(-Math.max(0, clock - frame.struck) / 170);
	const fadeOf = (frame: Frame) => (clock < frame.out ? 1 : Math.max(0, 1 - (clock - frame.out) / 260));
	onDestroy(() => {
		cancelAnimationFrame(raf);
		clear();
	});

	context.eventEmitter.subscribeOnMount({
		mergeShow: ({ plan, bars }) => {
			clear();
			plan.groups.forEach((group, g) => {
				const panelKey = `panel-${g}`;
				const bar = bars.find((b) => b.reel === group.reel && b.size === group.size);
				// Every block, 2x2 to 6x6, spins as one strip of big symbols from the
				// start of the spin (user, 2026-11-22: a 3x3 too should read as a big
				// reel at once, not small reels that merge). The merge schedule still
				// sets WHEN the block stops (planMerge's extra travel); of its frames
				// only the full-width one is shown, as the "merged" beat, since the
				// partial merges would be drawn over a reel that is already whole.
				if (bar) strips = [...strips.filter((s) => s.reel !== bar.reel), createWideStrip(bar, g * 7 + bar.reel, ROWS, H)];
				panels = [...panels.filter((p) => p.key !== panelKey), { key: panelKey, start: group.reel, width: group.size }];
			});
		},
		// 12-25 (user: a stronger rhythm in the reels): the frame used to light on a fixed clock from the press and
		// shimmer on a fast sine until another fixed moment, neither of them where the block landed. Now it is
		// struck on every beat of the music the block spins through — a drum with it, harder and brighter each
		// time — and the landing is the next beat after them: the wait is counted out, and the hit arrives on time.
		mergeTiming: ({ stops }) => {
			for (const t of timers) clearTimeout(t);
			timers = [];
			for (const stop of stops) {
				const framed = stop.size >= REF_TIMING.mergeFrameMinSize;
				// a block that lands on the very first beat still gets its one warning, half a beat ahead
				const beats = stop.beatsAt.length || !framed ? stop.beatsAt : [stop.at - 1000 * (musicClock.beat() ?? 0.7) * 0.5];
				beats.forEach((when, k) => {
					if (!framed || when < performance.now()) return;
					const force = 0.55 + 0.45 * ((k + 1) / beats.length);
					at(when, (left) => {
						strike(stop, force);
						context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_merge_beat', delay: left, gain: 0.6 + 0.4 * force });
						context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.07 + 0.09 * force });
					});
				});
				// the stop's own sound comes from the reel engine when the block really lands (stateGame.onReelStopping)
				at(stop.at, () => {
					panels = panels.filter((p) => p.start !== stop.reel);
					const now = performance.now();
					frames = frames.map((f) => (f.start === stop.reel ? { ...f, struck: now, force: 1, out: now + 90 } : f));
				});
			}
		},
		// the whole board has stopped; Blocks.svelte draws the same blocks from here
		mergeHide: () => clear(),
	});
</script>

<BoardContainer>
	<Container filters={blurOn ? blurFilters : []}>
		<BoardMask />
		{#each views as view (view.key)}
			{#each view.cells as cell (cell.key)}
				{@const span = view.size * H}
				<Container x={view.reel * H} y={cell.top}>
					<!-- opaque backing: the block's small reels keep spinning underneath -->
					<Rectangle width={span} height={span} backgroundColor={0x2a2430} />
					<!-- 11-28: Spray Monkey's big cards land heavier the bigger they are (reelLand.blockLandPose) -->
					{@const bl = blockLandPose(view.reel, view.size)}
					{@const act = cell.final ? blockLandAct(view.reel) : -1}
					{#if act >= 0}
						<!-- 12-25: the big card's picture lands with it, like the small ones' (Blocks.svelte carries on from here) -->
						<Container x={span * 0.5 + bl.x} y={span * 0.5 + bl.y} scale={{ x: bl.sx, y: bl.sy }} rotation={bl.r}>
							<SymbolArt symbolInfo={symbolInfoOf(cell.symbol).static} symbolName={(cell.symbol as { name: string }).name} squareSize={span * fitOf(cell.symbol)} mode="land" t={act} />
						</Container>
					{:else}
						<Sprite
							key={assetKeyOf(cell.symbol)}
							anchor={0.5}
							x={span * 0.5 + bl.x}
							y={span * 0.5 + bl.y}
							rotation={bl.r}
							width={span * fitOf(cell.symbol) * bl.sx}
							height={span * fitOf(cell.symbol) * bl.sy}
						/>
					{/if}
				</Container>
			{/each}
		{/each}
	</Container>
	{#each panels as panel (panel.key)}
		<!-- the stopped/silver block frame (frames/block_frame_stopped_silver.png) -->
		<NineSlice
			key="waBlockFrameStopped"
			x={panel.start * H + 3}
			y={3}
			width={panel.width * H - 6}
			height={ROWS * H - 6}
			slice={BLOCK_ART.slice}
			margin={BLOCK_ART.margin}
			k={BLOCK_K}
			alpha={0.9}
		/>
	{/each}
	{#each frames as frame (frame.key)}
		{@const glow = glowOf(frame)}
		{@const fade = fadeOf(frame)}
		{#if fade > 0}
			<!-- the merge frame (frames/block_frame_merge_jade.png), with an additive copy that each beat strikes:
			     the frame jumps out a few px on the beat and closes back on the block -->
			{@const grow = 4 + 7 * glow}
			<Container x={frame.start * H} y={0} alpha={fade}>
				<NineSlice
					key="waBlockFrameMerge"
					x={-grow}
					y={-grow}
					width={frame.width * H + 2 * grow}
					height={ROWS * H + 2 * grow}
					slice={BLOCK_ART.slice}
					margin={BLOCK_ART.margin}
					k={BLOCK_K * (1 + 0.35 * glow)}
				/>
				<NineSlice
					key="waBlockFrameMerge"
					x={-grow}
					y={-grow}
					width={frame.width * H + 2 * grow}
					height={ROWS * H + 2 * grow}
					slice={BLOCK_ART.slice}
					margin={BLOCK_ART.margin}
					k={BLOCK_K * (1 + 0.35 * glow)}
					blendMode="add"
					alpha={0.08 + 0.72 * glow}
				/>
			</Container>
		{/if}
	{/each}
</BoardContainer>
