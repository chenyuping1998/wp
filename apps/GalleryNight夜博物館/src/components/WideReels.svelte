<script lang="ts" module>
	import { blockLandPose } from '../game/reelLand.svelte';
	import type { MergePlan } from '../game/mergePath';
	import type { RevealBar } from '../game/typesBookEvent';

	export type EmitterEventWideReels =
		/**
		 * the spin just started: run the merge schedule for this reveal's blocks (SPEC §2.2);
		 * `bars` are the blocks as they will land (persons before a conversion), so the
		 * wide strip can spin into exactly what Blocks.svelte draws afterwards
		 */
		| { type: 'mergeShow'; plan: MergePlan; bars: RevealBar[] }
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
	import { featureScaled } from '../game/timeScale';
	import { createSprayReelBlur } from 'utils-slots';
	import type { RawSymbol } from '../game/types';
	import { createWideStrip, stepWideStrip, type StripCell, type WideStrip } from '../game/wideStrip';
	import NineSlice from './NineSlice.svelte';

	// block frame art (773 px square): ink 4 px in, the band 39 px wide; drawn
	// with a 7-unit band round a strip of 96-unit cells
	const BLOCK_ART = { margin: 4, slice: 60 };
	const BLOCK_K = 7 / 39;
	const H = SYMBOL_SIZE;
	const ROWS = BOARD_DIMENSIONS.y;

	const context = getContext();
	const app = getContextApp();

	type Frame = { key: string; start: number; width: number; size: number; lit: boolean };
	type Panel = { key: string; start: number; width: number };

	let frames = $state<Frame[]>([]);
	let panels = $state<Panel[]>([]);
	let timers: ReturnType<typeof setTimeout>[] = [];
	let pulse = $state(0);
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
	const later = (seconds: number, fn: () => void) => {
		timers.push(setTimeout(fn, featureScaled(seconds * 1000)));
	};

	const tick = (now: number) => {
		pulse = 0.5 + 0.5 * Math.sin(now / 90);
		raf = requestAnimationFrame(tick);
	};
	raf = requestAnimationFrame(tick);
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
				// the stop sound comes from the reel engine when the block really
				// lands (stateGame onSpinFinishing), not from this schedule
				later(group.end, () => {
					panels = panels.filter((p) => p.key !== panelKey);
					frames = frames.filter((f) => !f.key.startsWith(`frame-${g}-`));
				});
				group.frames.forEach((frame, k) => {
					if (frame.size !== group.size) return;
					const key = `frame-${g}-${k}`;
					later(frame.at, () => {
						frames = [...frames.filter((f) => f.key !== key), { key, start: frame.cols[0], width: frame.cols[1], size: frame.size, lit: true }];
						context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_multiplier_landing' });
					});
					later(frame.until, () => {
						frames = frames.map((f) => (f.key === key ? { ...f, lit: false } : f));
					});
				});
			});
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
					<Sprite
						key={assetKeyOf(cell.symbol)}
						anchor={0.5}
						x={span * 0.5 + bl.x}
						y={span * 0.5 + bl.y}
						width={span * fitOf(cell.symbol) * bl.sx}
						height={span * fitOf(cell.symbol) * bl.sy}
					/>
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
		{#if frame.lit}
			<!-- the merge frame (the reference's 60-frame sequence): the jade block
			     frame art (frames/block_frame_merge_jade.png), with an additive copy
			     pulsing over it so it reads as lit -->
			<Container x={frame.start * H} y={0}>
				<NineSlice
					key="waBlockFrameMerge"
					x={-4}
					y={-4}
					width={frame.width * H + 8}
					height={ROWS * H + 8}
					slice={BLOCK_ART.slice}
					margin={BLOCK_ART.margin}
					k={BLOCK_K}
				/>
				<NineSlice
					key="waBlockFrameMerge"
					x={-4}
					y={-4}
					width={frame.width * H + 8}
					height={ROWS * H + 8}
					slice={BLOCK_ART.slice}
					margin={BLOCK_ART.margin}
					k={BLOCK_K}
					blendMode="add"
					alpha={0.15 + 0.45 * pulse}
				/>
			</Container>
		{/if}
	{/each}
</BoardContainer>
