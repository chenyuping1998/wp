<script lang="ts" module>
	export type EmitterEventFreeSpinCounter =
		| { type: 'freeSpinCounterShow' }
		| { type: 'freeSpinCounterHide' }
		| { type: 'freeSpinCounterUpdate'; current?: number; total?: number };
</script>

<script lang="ts">
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import InkNumber from './InkNumber.svelte';
	import NineSliceArt from './NineSliceArt.svelte';
	import { MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';

	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { gameText } from '../game/i18nText';
	import config from '../game/config';
	import { removedLabelAtLevel } from '../game/chefMeter';
	import { COUNTER, FRAME_INK } from '../game/stageLayout';

	const context = getContext();

	const PAPER = 0xf5e6be;
	const ACTIVE = 0xe5b656;
	const COMPLETE = 0xc1c78c;
	const INK = 0x171c1a;

	const W = SYMBOL_SIZE * 2.0;
	const H = SYMBOL_SIZE * 1.6;
	const isPortrait = $derived(context.stateLayoutDerived.layoutType() === 'portrait');
	const position = $derived(
		isPortrait
			? {
					// left-aligned over the board: the Chef stands waist-up behind the
					// housing on the right half of this band (Mascot.svelte)
					x:
						context.stateGameDerived.boardLayout().x -
						context.stateGameDerived.boardLayout().width * 0.5 * context.stateGameDerived.boardLayout().scale,
					y:
						context.stateGameDerived.boardLayout().y -
						context.stateGameDerived.boardLayout().height * 0.5 * context.stateGameDerived.boardLayout().scale -
						H * 1.05,
				}
			: (() => {
					// LEFT of the board, near its top. It was moved right once to clear
					// the Buy Bonus plate (now a tile in the bar, bar v3 2026-11-10),
					// and then sat on the Lookout's head — she stands taller in the
					// margin than the Cook does.
					//
					// Measured from the HOUSING's drawn edge, not the reels: clearing
					// only the reels left the ticket's right edge sitting on the frame's
					// corner rivets. Where the margin is too narrow for the full ticket
					// it shrinks rather than overlap; the board leaves it COUNTER_MIN of
					// its size (game/stageLayout.ts). The margin runs to the SCREEN's
					// edge, which on a wide or letterboxed screen is past the box's.
					const board = context.stateGameDerived.boardLayout();
					const main = context.stateLayoutDerived.mainLayout();
					const screenLeft = (main.width * main.scale - context.stateLayoutDerived.canvasSizes().width) / 2 / main.scale;
					const frameLeft = board.x + FRAME_INK.left * board.scale;
					const gap = COUNTER.gap;
					const margin = COUNTER.margin;
					const scale = Math.min(1, Math.max(0.5, (frameLeft - gap - margin - screenLeft) / COUNTER.width));
					return {
						x: frameLeft - gap - COUNTER.width * scale,
						// Below the clock-and-name line, not on it: at 0.03 the ticket's
						// top printed over "PICKLE PANIC" (review 2026-10-13).
						y: context.stateLayoutDerived.mainLayout().height * 0.1,
						scale,
					};
				})(),
	);

	let show = $state(false);
	// `current` = spins USED + 1 (set by the updateFreeSpin handler); `total` = window size
	let current = $state(1);
	let total = $state(0);

	const title = $derived(gameText('freeSpins'));
	const titleSize = $derived(Math.min(W * 0.1, (W * 1.3) / Math.max(1, title.length)));

	context.eventEmitter.subscribeOnMount({
		freeSpinCounterShow: () => (show = true),
		freeSpinCounterHide: () => (show = false),
		freeSpinCounterUpdate: (emitterEvent) => {
			if (emitterEvent.current !== undefined) current = emitterEvent.current;
			if (emitterEvent.total !== undefined) total = emitterEvent.total;
		},
	});

	const meter = $derived(stateGame.banditMeter);
	const thresholds = config.banditMeter.thresholds as number[];
	const lastThreshold = thresholds[thresholds.length - 1];
	const pipX = (count: number) => W * (0.12 + 0.76 * (count - 0.5) / lastThreshold);
	const rungX = (index: number) =>
		(pipX((thresholds[index - 1] ?? 0) + 1) + pipX(thresholds[index])) / 2;

	// a lit pip pops when it fills — driven by rAF, only while a pop is running
	let popIndex = $state(-1);
	let popT = $state(1);
	let lastFilled = 0;
	let raf = 0;
	$effect(() => {
		const filled = Math.min(lastThreshold, meter.count);
		if (show && filled > lastFilled) {
			popIndex = filled;
			const start = performance.now();
			cancelAnimationFrame(raf);
			const step = (now: number) => {
				popT = Math.min(1, (now - start) / 420);
				if (popT < 1) raf = requestAnimationFrame(step);
			};
			raf = requestAnimationFrame(step);
		}
		lastFilled = filled;
	});
	$effect(() => () => cancelAnimationFrame(raf));


	const drawPips = (g: PixiGraphics) => {
		g.clear();
		for (const [index, goal] of thresholds.entries()) {
			const start = thresholds[index - 1] ?? 0;
			const x = pipX(start + 1) - W * 0.034;
			const width = pipX(goal) - x + W * 0.034;
			const reached = meter.level > index;
			const currentRung = meter.level === index;
			g.roundRect(x, H * 0.595, width, H * 0.3, 6)
				.fill(reached ? COMPLETE : currentRung ? ACTIVE : 0xd4c2a1)
				.stroke({ width: currentRung ? 3 : 1.5, color: INK });
			for (let count = start + 1; count <= goal; count++) {
				const p = count === popIndex ? Math.sin(popT * Math.PI) : 0;
				const r = W * 0.021 * (1 + 0.4 * p);
				g.circle(pipX(count), H * 0.638, r)
					.fill(count <= meter.count ? INK : PAPER)
					.stroke({ width: 1.5, color: INK });
			}
		}
	};
</script>

<MainContainer>
	<FadeContainer {show} {...position}>
		<Container visible={meter.level >= config.banditMeter.thresholds.length}>
			<NineSliceArt assetKey="gbWinRim1126" x={-7} y={-7} width={W+14} height={H+14} inset={48} top={48} bottom={48}/>
		</Container>
		<NineSliceArt assetKey="gbUiTicketV2" width={W} height={H} inset={64} top={120} bottom={64}/>
		<Text
			anchor={0.5}
			x={W * 0.5}
			y={H * 0.11}
			text={title}
			style={{
				fontFamily: GAME_FONT,
				fontSize: titleSize,
				fontWeight: GAME_FONT_WEIGHT,
				letterSpacing: 2,
				fill: PAPER,
				wordWrap: false,
			}}
		/>
		<InkNumber text={`${Math.min(current,total)} / ${total}`} role="fs" x={W*.5} y={H*.35} fontSize={W*.18}/>
		<Graphics draw={drawPips} />
		{#each thresholds as threshold, i (threshold)}
			<InkNumber text={threshold} x={rungX(i)} y={H * 0.525} fontSize={W * 0.07} />
			<Container x={rungX(i)} y={H * 0.768}>
				<InkNumber text={`${removedLabelAtLevel(i + 1)} →`} x={-W * 0.045} fontSize={W * 0.068} maxWidth={W * 0.14} />
				<Sprite key="gbP" anchor={0.5} x={W * 0.063} width={W * 0.091} height={W * 0.091} />
			</Container>
		{/each}
	</FadeContainer>
</MainContainer>
