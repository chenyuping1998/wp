<script lang="ts" module>
	export type EmitterEventFreeSpinCounter =
		| { type: 'freeSpinCounterShow' }
		| { type: 'freeSpinCounterHide' }
		| { type: 'freeSpinCounterUpdate'; current?: number; total?: number };
</script>

<script lang="ts">
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';
	// The free-spin ticket: spins used of total, the Rikishi meter towards the next
	// rung, and the multiplier every collection is getting right now.
	//
	// The meter is the feature's whole chase — each rung adds spins and raises
	// the collect multiplier — so it sits on the same ticket as the spin count
	// rather than somewhere the eye has to go looking for it.
	//
	// 11-26: painted, not drawn. The ticket is the Buy Bonus card's wood frame
	// with iron corners around the menus' paper (design/build_fs_ticket_1126.py,
	// one image per ticket shape), and the pips are the bar's medallion discs.
	// It was a code-drawn rounded rect with an ink stroke and a black title
	// band, which the Engine docs call "border effects" (design/qa/review_1126).
	import { GAME_FONT, GAME_FONT_WEIGHT, NUMBER_FONT } from '../game/fonts';
	import InkNumber from './InkNumber.svelte';
	import { MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Container, Sprite, Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { gameText } from '../game/i18nText';
	import config from '../game/config';
	import { removedLabelsAtLevel } from '../game/chefMeter';

	const context = getContext();

	const INK = 0x282828;

	const isPortrait = $derived(context.stateLayoutDerived.layoutType() === 'portrait');
	const W = $derived(isPortrait ? 640 : SYMBOL_SIZE * 2);
	const H = $derived(isPortrait ? context.stateGameDerived.boardLayout().ticketHeight : SYMBOL_SIZE * 1.6);
	// the frame's border in game units, as build_fs_ticket_1126.py paints it (FRAME_MARGIN)
	const FRAME = $derived(isPortrait ? (H < 150 ? 13 : 15) : 23);
	const ticketShape = $derived(isPortrait ? (H < 150 ? 'smFsTicketP124' : 'smFsTicketP164') : 'smFsTicketL');
	const position = $derived(
		isPortrait
			? {
					// portrait: centred above the board (no room at the side)
					x: context.stateGameDerived.boardLayout().x - W * 0.5,
					y: context.stateGameDerived.boardLayout().ticketTop,
				}
			: (() => {
					// LEFT of the board, ABOVE the Buy Bonus plate (which the shared bar
					// keeps on screen, dimmed, through the feature). It was moved right
					// once to clear that plate, and then sat on the Lookout's head —
					// she stands taller in the margin than the Rikishi does.
					//
					// Measured from the HOUSING, not the reels: BoardFrame draws it at
					// 1.28x the board, and clearing only the reels left the ticket's
					// right edge sitting on the frame's corner rivets. Where the margin
					// is too narrow for the full ticket it shrinks rather than overlap.
					const board = context.stateGameDerived.boardLayout();
					const frameLeft = board.x - (board.width * board.scale * 1.28) / 2;
					const gap = SYMBOL_SIZE * 0.2;
					const margin = SYMBOL_SIZE * 0.15;
					const scale = Math.min(1, Math.max(0.5, (frameLeft - gap - margin) / (W + 6)));
					return {
						x: frameLeft - gap - (W + 6) * scale,
						y: context.stateLayoutDerived.mainLayout().height * 0.03,
						scale,
					};
				})(),
	);

	let show = $state(false);
	// `current` = spins USED + 1 (set by the updateFreeSpin handler); `total` = window size
	let current = $state(1);
	let total = $state(0);

	const title = $derived(gameText('freeSpins'));
	const titleSize = $derived(Math.min(W * (isPortrait ? .04 : .095), (W * 1.3) / Math.max(1, title.length)));
	// 11-26: the title sits on paper inside the frame now; a long one (БЕСПЛАТНЫЕ ВРАЩЕНИЯ) ran up to the posts
	const titleFit = $derived(Math.min(1, ((W - 2 * FRAME) * 0.86) / Math.max(1, CanvasTextMetrics.measureText(title,
		new TextStyle({ fontFamily: GAME_FONT, fontSize: titleSize, letterSpacing: 2 })).width)));

	context.eventEmitter.subscribeOnMount({
		freeSpinCounterShow: () => (show = true),
		freeSpinCounterHide: () => (show = false),
		freeSpinCounterUpdate: (emitterEvent) => {
			if (emitterEvent.current !== undefined) current = emitterEvent.current;
			if (emitterEvent.total !== undefined) total = emitterEvent.total;
		},
	});

	// Meter progress within the current rung: from the last threshold passed to
	// the next. At the top rung every pip stays lit.
	const meter = $derived(stateGame.banditMeter);
	const thresholds = config.banditMeter.thresholds as number[];
	const rungFloor = $derived(meter.level === 0 ? 0 : thresholds[meter.level - 1]);
	const rungSize = $derived(meter.nextAt === null ? 4 : meter.nextAt - rungFloor);
	const rungFilled = $derived(meter.nextAt === null ? rungSize : Math.max(0, meter.count - rungFloor));

	const progressLabel = $derived(isPortrait
		? `${gameText('rowsCount', { n: stateGame.rows })} · ` + (meter.nextAt === null ? gameText('maxLevel') : `${rungFilled}/${rungSize} → ${gameText('meterReward', { s: config.banditMeter.spinsAdded })}`)
		: `${gameText('rowsCount', { n: stateGame.rows })} · ` + (meter.level ? removedLabelsAtLevel(meter.level) + ' → P' : gameText('chefMeter')));

	// 11-24: translated, the line can run longer than the ticket (REIHEN … REIHE, ВРАЩЕНИЙ): shrink it to fit
	// (11-26: inside the frame, not the whole ticket)
	const captionSize = $derived(W * (isPortrait ? .036 : .056));
	const progressFit = $derived(Math.min(1, ((W - 2 * FRAME) * 0.9) / Math.max(1, CanvasTextMetrics.measureText(progressLabel,
		new TextStyle({ fontFamily: GAME_FONT, fontSize: captionSize, letterSpacing: 1 })).width)));

	// a lit pip pops when it fills — driven by rAF, only while a pop is running
	let popIndex = $state(-1);
	let popT = $state(1);
	let lastFilled = 0;
	let raf = 0;
	$effect(() => {
		const filled = rungFilled;
		if (show && filled > lastFilled) {
			popIndex = filled - 1;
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

	// top rung: the ticket's paper turns copper (was a code-drawn copper outline)
	const topRung = $derived(meter.level >= config.banditMeter.thresholds.length);

	// the pips are the bar's medallion discs: plain ring = to fill, copper face = filled
	const pips = $derived.by(() => {
		const n = Math.max(1, rungSize);
		const gap = W * (isPortrait ? .075 : .16);
		const startX = W * (isPortrait ? .73 : .5) - ((n - 1) * gap) / 2;
		const y = H * (isPortrait ? .53 : .665);
		const d = W * (isPortrait ? .056 : .122);
		return Array.from({ length: n }, (_, i) => {
			const k = i === popIndex && popT < 1 ? 1 + 0.6 * Math.sin(popT * Math.PI) : 1;
			return { x: startX + i * gap, y, size: d * k, lit: i < rungFilled };
		});
	});
</script>

<MainContainer>
	<FadeContainer {show} {...position}>
		<Sprite key={ticketShape + (topRung ? 'Lit' : '')} width={W} height={H} />
		<Container x={W * 0.5} y={H * (isPortrait ? .27 : .19)} scale={titleFit}>
			<Text
				anchor={0.5}
				text={title}
				style={{
					fontFamily: GAME_FONT,
					fontSize: titleSize,
					fontWeight: GAME_FONT_WEIGHT,
					letterSpacing: 2,
					fill: INK,
					wordWrap: false,
				}}
			/>
		</Container>
		<InkNumber text={`${Math.min(current,total)} / ${total}`} role="fs" x={W*(isPortrait ? .25 : .5)} y={H*(isPortrait ? .58 : .43)} fontSize={W*(isPortrait ? (H < 150 ? .07 : .09) : .17)}/>
		{#each pips as pip, i (i)}
			<Sprite key={pip.lit ? 'smFsPipOn' : 'smFsPip'} anchor={0.5} x={pip.x} y={pip.y} width={pip.size} height={pip.size} />
		{/each}
		<!-- the multiplier every collection is getting now -->
		<Container x={W * 0.5} y={H * (isPortrait ? .8 : .855)} scale={progressFit}>
			<Text
				anchor={0.5}
				text={progressLabel}
				style={{
					fontFamily: GAME_FONT,
					fontSize: captionSize,
					fontWeight: GAME_FONT_WEIGHT,
					letterSpacing: 1,
					fill: INK,
				}}
			/>
		</Container>
	</FadeContainer>
</MainContainer>
