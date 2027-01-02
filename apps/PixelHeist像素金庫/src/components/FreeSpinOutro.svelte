<script lang="ts" module>
	export type EmitterEventFreeSpinOutro = {
		type: 'freeSpinOutroShow';
		amount: number;
		/** the round ended at the win cap */
		capped?: boolean;
	};
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as Pen } from 'pixi.js';
	import { FadeContainer } from 'components-pixi';
	import { CanvasSizeRectangle } from 'components-layout';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import CashRain from './CashRain.svelte';
	import CrewFigure from './CrewFigure.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { CREW_LIGHT, heroPick } from '../game/heroPick.svelte';
	import { pixelPen } from '../game/heistFx';
	import { canvasLine, gameText } from '../game/i18nText';
	import { featureScaled } from '../game/timeScale';
	import { shouldAutoAdvance } from '../game/autoAdvance';

	/**
	 * Hold & Spin's result: the feature's word, the total counting up on the drawn card and the crew member who is
	 * pleased with it. Waits for BACK; autoplay presses it. A tap during the count ends the count.
	 */
	const context = getContext();
	const lead = canvasLine(gameText('youHaveWon'));
	const COUNT_MS = 1600;

	let show = $state(false);
	let amount = $state(0);
	let shown = $state(0);
	let counting = $state(false);
	let seq = $state(0);
	let clock = $state(0);
	let landedAt = $state(-1);
	let raf = 0;
	let finish: () => void = () => {};
	let resolveBack: () => void = () => {};
	const run = () => {
		cancelAnimationFrame(raf);
		const start = performance.now();
		const tick = (now: number) => {
			clock = Math.max(0, now - start);
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
	};
	onDestroy(() => cancelAnimationFrame(raf));

	context.eventEmitter.subscribeOnMount({
		freeSpinOutroShow: async (event) => {
			amount = event.amount;
			shown = 0;
			landedAt = -1;
			clock = 0;
			counting = true;
			show = true;
			run();
			let done = false;
			finish = () => (done = true);
			await new Promise<void>((resolve) => setTimeout(resolve, featureScaled(450)));
			await new Promise<void>((resolve) => {
				const start = performance.now();
				const frame = (now: number) => {
					const p = done ? 1 : Math.min(1, Math.max(0, now - start) / featureScaled(COUNT_MS));
					shown = amount * (1 - (1 - p) ** 3);
					if (p < 1) requestAnimationFrame(frame);
					else resolve();
				};
				requestAnimationFrame(frame);
			});
			shown = amount;
			counting = false;
			landedAt = clock;
			seq += 1;
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_multiplier_landing' });
			context.eventEmitter.broadcast({ type: 'soundStop', name: 'sfx_bigwin_coinloop' });
			await new Promise<void>((resolve) => {
				resolveBack = resolve;
				if (shouldAutoAdvance()) setTimeout(resolve, featureScaled(1500));
			});
			show = false;
			cancelAnimationFrame(raf);
		},
	});

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const fitTo = $derived(portrait ? Math.min(canvas.width / 1080, canvas.height / 1920) : Math.min(canvas.width / 1920, canvas.height / 1080));
	const whole = (v: number) => (v >= 1 ? Math.floor(v) : v);
	const k = $derived(whole(4 * fitTo + 0.05));
	const place = $derived(
		portrait
			? { x: canvas.width / 2, word: canvas.height * 0.09, card: canvas.height * 0.36, px: canvas.width / 2, foot: canvas.height * 0.86, person: whole(4 * fitTo + 0.05) }
			: { x: canvas.width * 0.56, word: canvas.height * 0.1, card: canvas.height * 0.54, px: canvas.width * 0.28, foot: canvas.height * 0.9, person: whole(4.6 * fitTo + 0.05) },
	);
	const px = (v: number) => Math.round(v);
	const drop = $derived([-70, -40, -16, 0, 4, 2, 0][Math.min(6, Math.floor(clock / 40))]);
	const knock = $derived(landedAt < 0 ? 0 : ([5, 3, -2, 1, 0][Math.min(4, Math.floor((clock - landedAt) / 40))] ?? 0));
	// the card is 128x204; its writing field starts at (19,21) and is 90x82
	const FIELD = { w: 90, x: 19 + 45 - 64, y: 21 - 102 };
	// Scan only the side rails while counting. On the final number the scan
	// snaps into four brass corners and leaves the writing field unobscured.
	const drawReceipt = (g: Pen) => {
		g.clear();
		const box = pixelPen(g, k);
		if (clock < 120) return;
		const accent = CREW_LIGHT[heroPick.hero];
		const beat = landedAt < 0 ? 0 : (clock - landedAt) / featureScaled(1);
		for (const side of [-1, 1]) {
			const x = side < 0 ? -58 : 56;
			if (landedAt < 0) {
				const y = -77 + Math.floor(((clock - 120) % 520) / 520 * 146);
				for (let i = 0; i < 4; i++) box(x, y - i * 4, 2, 3, i === 0 ? accent.hi : accent.band);
			} else if (beat >= 0 && beat < 500) {
				const n = Math.max(2, 19 - Math.floor(beat / 26));
				for (const edge of [-1, 1]) {
					const y = edge < 0 ? -91 : 85;
					const start = side < 0 ? x : x - n + 2;
					box(start, y, n, 2, beat < 100 ? accent.hi : 0xfedd23);
					box(x, edge < 0 ? y : y - n, 2, n + 2, 0xfdab05);
				}
			}
		}
	};
	let leadW = $state(0);
	let amountW = $state(0);
	const fit = (w: number, room: number) => (w > room ? room / w : 1);
</script>

<FadeContainer {show}>
	<CanvasSizeRectangle backgroundColor={0x0f0212} backgroundAlpha={0.72} />
	{#if show}
		<CashRain k={Math.max(1, k)} count={16} active={clock > 300} />
		<CrewFigure hero={heroPick.hero} x={place.px} y={place.foot} height={place.person * 150} pixelScale={1} cue={seq ? 'winBig' : 'idle'} {seq} repeat={1.4} />
		<Container x={px(place.x)} y={px(place.card) + (drop + knock) * k}>
			<Sprite key="phResult" anchor={0.5} scale={k} />
			<Graphics draw={drawReceipt} />
			<Container x={FIELD.x * k} y={(FIELD.y + 18) * k} scale={fit(leadW, (FIELD.w - 8) * k)}>
				<Text anchor={0.5} text={lead} onresize={({ width }) => (leadW = width)} style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: 11 * k, fill: 0xfee9a6, stroke: { color: 0x0f0212, width: 2 * k, join: 'miter' } }} />
			</Container>
			<Container x={FIELD.x * k} y={(FIELD.y + 48) * k} scale={fit(amountW, (FIELD.w - 6) * k)}>
				<Text anchor={0.5} text={bookEventAmountToCurrencyString(Math.round(shown))} onresize={({ width }) => (amountW = width)} style={{ fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: 26 * k, fill: 0xfedd23, stroke: { color: 0x0f0212, width: 3 * k, join: 'miter' } }} />
			</Container>
		</Container>
		<Sprite key="phWordHoldSpin" anchor={0.5} x={px(place.x)} y={px(place.word) + drop * k} scale={k} />
		<Text anchor={{ x: 0.5, y: 0.5 }} x={px(place.x)} y={px(place.card) + 113 * k} text={gameText('back')} style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: 11 * k, fill: 0xfee9a6, stroke: { color: 0x0f0212, width: 2 * k, join: 'miter' } }} />
		<PressToContinue showLabel={false} onpress={() => (counting ? finish() : resolveBack())} />
	{/if}
</FadeContainer>
