<script lang="ts" module>
	export type EmitterEventFreeSpinCounter =
		| { type: 'freeSpinCounterShow' }
		| { type: 'freeSpinCounterHide' }
		| { type: 'freeSpinCounterUpdate'; current?: number; total?: number };
</script>

<script lang="ts">
	import { FRAME } from '../game/stageLayout';
	// The free-spin ticket: spins used of total, the Relay meter towards the next
	// rung, and the multiplier every collection is getting right now.
	//
	// The meter is the feature's whole chase — each rung adds spins and raises
	// the collect multiplier — so it sits on the same ticket as the spin count
	// rather than somewhere the eye has to go looking for it. Since 2026-12-06 the
	// ticket is the Bonus channel card's own painted console (its tape deck painted
	// out, staticShiftUi1206/fs_ticket) and the pips are its VU lamps — no more
	// code-drawn rounded rects (review tag "border effects", house-rules D8). At the
	// top rung the console metal turns ON-AIR amber (fs_ticket_top).
	import { GAME_FONT, GAME_FONT_WEIGHT, NUMBER_FONT, spaced } from '../game/fonts';
	import { MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Container, Sprite, Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { gameText } from '../game/i18nText';
	import config from '../game/config';

	const context = getContext();

	const INK = 0x15191f;
	const RED = 0xb14436; // the H1 card's red: reads on the lavender paper where the lamp amber would not
	// the console's paper window, in ticket units (fs_ticket is 2x of W x H)
	const PAPER_X0 = 46, PAPER_X1 = 234;
	const PAPER_W = PAPER_X1 - PAPER_X0;

	const W = SYMBOL_SIZE * 2.0;
	const H = SYMBOL_SIZE * 1.6;
	const isPortrait = $derived(context.stateLayoutDerived.layoutType() === 'portrait');
	const position = $derived(
		isPortrait
			? {
					// portrait: above the board's LEFT edge — the host stands waist-up
					// behind the cards on the right (Mascot.svelte), and centred the
					// ticket sat across her chest
					x:
						context.stateGameDerived.boardLayout().x -
						context.stateGameDerived.boardLayout().width * 0.5 * context.stateGameDerived.boardLayout().scale,
					// above the HOUSING's top edge, not the reels': measured from the reels, the painted ticket
					// (12-06) sat on the housing's speaker grille and the WAYS plate
					y:
						context.stateGameDerived.boardLayout().y -
						FRAME.top * context.stateGameDerived.boardLayout().scale -
						H * 1.02,
				}
			: (() => {
					// LEFT of the board, ABOVE the Buy Bonus plate (which the shared bar
					// keeps on screen, dimmed, through the feature). It was moved right
					// once to clear that plate, and then sat on the Lookout's head —
					// she stands taller in the margin than the Relay does.
					//
					// Measured from the HOUSING, not the reels: BoardFrame draws it at
					// 1.28x the board, and clearing only the reels left the ticket's
					// right edge sitting on the frame's corner rivets. Where the margin
					// is too narrow for the full ticket it shrinks rather than overlap.
					const board = context.stateGameDerived.boardLayout();
					const frameLeft = board.x - FRAME.left * board.scale;
					const gap = SYMBOL_SIZE * 0.2;
					const margin = SYMBOL_SIZE * 0.15;
					const main = context.stateLayoutDerived.mainLayout();
					// Below the studio sign, not on it: in free spins the sign turns
					// green and reads ON AIR, the scene's own mode light, and the
					// ticket used to cover it for the whole feature. StudioLife draws
					// the sign at (0.105, 0.19) of the main layout, ±38 tall, whenever
					// the layout is wider than 1.3; below that there is no sign.
					const signShown = main.width / main.height > 1.3;
					const top = signShown ? main.height * 0.19 + 38 + SYMBOL_SIZE * 0.12 : main.height * 0.03;
					// keep the ticket clear of the bar strip on short layouts
					const room = main.height * 0.8 - top;
					const scale = Math.min(1, room / (H + 6), Math.max(0.5, (frameLeft - gap - margin) / (W + 6)));
					return {
						x: frameLeft - gap - (W + 6) * scale,
						y: top,
						scale,
					};
				})(),
	);

	let show = $state(false);
	// `current` = spins USED + 1 (set by the updateFreeSpin handler); `total` = window size
	let current = $state(1);
	let total = $state(0);

	const title = $derived(gameText('freeSpins'));
	const titleSize = $derived(Math.min(22, (PAPER_W * 1.45) / Math.max(1, title.length)));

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

	const pipCount = $derived(Math.max(1, rungSize));
	const PIP_GAP = 34;
	const pipScale = (i: number) => (i === popIndex && popT < 1 ? 1 + 0.45 * Math.sin(popT * Math.PI) : 1);
	const topRung = $derived(meter.mult >= (config.banditMeter.mults as number[]).at(-1)!);
</script>

<MainContainer>
	<FadeContainer {show} {...position}>
		<Sprite key={topRung ? 'ssFsTicketTop' : 'ssFsTicket'} width={W} height={H} />
		<Text
			anchor={0.5}
			x={W * 0.5}
			y={40}
			text={title}
			style={{
				fontFamily: GAME_FONT,
				fontSize: titleSize,
				fontWeight: GAME_FONT_WEIGHT,
				letterSpacing: spaced(2),
				fill: INK,
				wordWrap: false,
			}}
		/>
		<Text
			anchor={0.5}
			x={W * 0.5}
			y={88}
			text={`${Math.min(current, total)} / ${total}`}
			style={{ fontFamily: NUMBER_FONT, fontSize: 42, fontWeight: '400', letterSpacing: spaced(2), fill: INK }}
		/>
		<!-- the Relay meter: the console's own VU lamps, one per collection still needed for the next rung -->
		{#each Array.from({ length: pipCount }, (_, i) => i) as i (i)}
			<Sprite
				key={i < rungFilled ? 'ssVuOn' : 'ssVuOff'}
				anchor={0.5}
				x={W * 0.5 + (i - (pipCount - 1) / 2) * PIP_GAP}
				y={138}
				width={30 * pipScale(i)}
				height={26 * pipScale(i)}
			/>
		{/each}
		<!-- the multiplier every collection is getting now -->
		<Container x={W * 0.5} y={178}>
			<Text
				anchor={0.5}
				text={`${gameText('collect')} ×${meter.mult}`}
				style={{
					fontFamily: GAME_FONT,
					fontSize: Math.min(19, (PAPER_W * 1.5) / Math.max(1, `${gameText('collect')} ×${meter.mult}`.length)),
					fontWeight: GAME_FONT_WEIGHT,
					letterSpacing: spaced(1),
					fill: meter.mult > 1 ? RED : INK,
				}}
			/>
		</Container>
	</FadeContainer>
</MainContainer>
