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
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { CanvasSizeRectangle } from 'components-layout';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import PaperRain from './PaperRain.svelte';
	import CrewFigure from './CrewFigure.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { heroPick } from '../game/heroPick.svelte';
	import { canvasLine, gameText } from '../game/i18nText';
	import { musicClock, until } from '../game/musicClock';
	import { featureScaled } from '../game/timeScale';
	import { shouldAutoAdvance } from '../game/autoAdvance';

	/**
	 * The free games' result: the feature's word, the total counting up on the drawn card and the pilot who is
	 * pleased with it. Waits for BACK; autoplay presses it. A tap during the count ends the count.
	 */
	const context = getContext();
	const lead = canvasLine(gameText('youHaveWon'));
	/** the haul (design/build_mecha_squad_audio.py) is this screen's clock: its first chord as the card lands, the last on beat 4 */
	const HAUL_BPM = 126;
	const B = 60000 / HAUL_BPM;
	const LANDS_MS = 120;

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
			const landed = performance.now() + LANDS_MS;
			musicClock.solo(HAUL_BPM, landed);
			context.eventEmitter.broadcast({ type: 'soundMusicHush' });
			context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_youwon_panel', delay: LANDS_MS / 1000 });
			await until(landed + featureScaled(2 * B) / 2);
			context.eventEmitter.broadcast({ type: 'soundLoop', name: 'sfx_bigwin_coinloop' });
			await new Promise<void>((resolve) => {
				const start = landed + featureScaled(2 * B) / 2;
				const end = landed + featureScaled(4 * B);
				const frame = (now: number) => {
					const p = done ? 1 : Math.min(1, Math.max(0, now - start) / (end - start));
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
				if (shouldAutoAdvance()) setTimeout(resolve, featureScaled(4 * B));
			});
			musicClock.tutti();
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
			: { x: canvas.width * 0.42, word: canvas.height * 0.17, card: canvas.height * 0.56, px: canvas.width * 0.74, foot: canvas.height * 0.9, person: whole(4.6 * fitTo + 0.05) },
	);
	const px = (v: number) => Math.round(v);
	const drop = $derived([-70, -40, -16, 0, 4, 2, 0][Math.min(6, Math.floor(clock / 40))]);
	const knock = $derived(landedAt < 0 ? 0 : ([5, 3, -2, 1, 0][Math.min(4, Math.floor((clock - landedAt) / 40))] ?? 0));
	// the card is 190x120, its writing field (8,8) 174x104
	const FIELD = { w: 174, x: 0, y: -52 };
	const WORDS = { FG: 'msWordCoreRush', SFG: 'msWordTitanProtocol', MFG: 'msWordFinalForm' } as const;
	let leadW = $state(0);
	let amountW = $state(0);
	const fit = (w: number, room: number) => (w > room ? room / w : 1);
</script>

<FadeContainer {show}>
	<CanvasSizeRectangle backgroundColor={0x240a0c} backgroundAlpha={0.72} />
	{#if show}
		<PaperRain k={Math.max(1, k)} count={16} active={clock > 300} />
		<CrewFigure hero={heroPick.hero} x={place.px} y={place.foot} height={place.person * 150} pixelScale={1} cue={seq ? 'winBig' : 'idle'} {seq} repeat={1.4} />
		<Container x={px(place.x)} y={px(place.card) + (drop + knock) * k}>
			<Sprite key="msResult" anchor={0.5} scale={k} />
			<Container x={FIELD.x * k} y={(FIELD.y + 22) * k} scale={fit(leadW, (FIELD.w - 8) * k)}>
				<Text anchor={0.5} text={lead} onresize={({ width }) => (leadW = width)} style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: 13 * k, fill: 0xfde5c4, stroke: { color: 0x240a0c, width: 2 * k, join: 'miter' } }} />
			</Container>
			<Container x={FIELD.x * k} y={(FIELD.y + 60) * k} scale={fit(amountW, (FIELD.w - 6) * k)}>
				<Text anchor={0.5} text={bookEventAmountToCurrencyString(Math.round(shown))} onresize={({ width }) => (amountW = width)} style={{ fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: 36 * k, fill: 0xfcad13, stroke: { color: 0x240a0c, width: 3 * k, join: 'miter' } }} />
			</Container>
		</Container>
		<Sprite key={WORDS[context.stateGame.bonusType ?? 'FG']} anchor={0.5} x={px(place.x)} y={px(place.word) + drop * k} scale={k} />
		<Text anchor={{ x: 0.5, y: 0.5 }} x={px(place.x)} y={px(place.card) + 76 * k} text={gameText('back')} style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: 13 * k, fill: 0xfde5c4, stroke: { color: 0x240a0c, width: 2 * k, join: 'miter' } }} />
		<PressToContinue showLabel={false} onpress={() => (counting ? finish() : resolveBack())} />
	{/if}
</FadeContainer>
