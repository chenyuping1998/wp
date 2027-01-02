<script lang="ts" module>
	export type EmitterEventFreeSpinIntro = { type: 'freeSpinIntroShow'; bonusType: 'FG' | 'SFG' | 'MFG'; totalFs: number };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { CanvasSizeRectangle } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Sprite, Text } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import PressToContinue from './PressToContinue.svelte';
	import SkyFx, { type SkyCue } from './SkyFx.svelte';
	import { getContext } from '../game/context';
	import { musicClock, delayTo } from '../game/musicClock';
	import { TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine, gameText } from '../game/i18nText';

	/**
	 * The feature's name over the hangar: a flare goes up on either side, the drawn word drops in and knocks twice, the number of spins under it.
	 * It goes by itself after five beats (Turbo three) or on a tap.
	 */
	const context = getContext();
	const WORDS = { FG: 'msWordCoreRush', SFG: 'msWordTitanProtocol', MFG: 'msWordFinalForm' } as const;
	let show = $state(false);
	let word = $state<string>(WORDS.FG);
	let spins = $state(10);
	let clock = $state(0);
	let beat = $state(476);
	/** the drop (DROP) and the flare's own burst are over its first 160 ms */
	const LANDS_MS = 160;
	let raf = 0;
	let done: () => void = () => {};
	onDestroy(() => cancelAnimationFrame(raf));

	context.eventEmitter.subscribeOnMount({
		freeSpinIntroShow: async ({ bonusType, totalFs }) => {
			word = WORDS[bonusType];
			spins = totalFs;
			show = true;
			context.stateGame.featureSplashShow = true;
			// the doors are still on their way up: the word waits for them
			while (context.stateGame.sceneCovered) await new Promise((resolve) => requestAnimationFrame(resolve));
			// the feature's music is on: the word lands (and the flare bursts) on a beat, the number of spins on the next
			const start = musicClock.next(LANDS_MS, 1) - LANDS_MS;
			beat = musicClock.beatMs();
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'name_hit', volume: 0.8, delay: delayTo(start) });
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'name_stamp', volume: 0.8, delay: delayTo(start + LANDS_MS + beat) });
			const tick = (now: number) => {
				clock = Math.max(0, now - start);
				raf = requestAnimationFrame(tick);
			};
			raf = requestAnimationFrame(tick);
			await new Promise<void>((resolve) => {
				done = resolve;
				setTimeout(resolve, start + LANDS_MS + (stateBet.isTurbo ? 3 : 5) * beat - performance.now());
			});
			cancelAnimationFrame(raf);
			show = false;
			clock = 0;
			context.stateGame.featureSplashShow = false;
		},
	});

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const k = $derived.by(() => {
		const v = portrait ? Math.min(canvas.width / 200, canvas.height / 300) : Math.min(canvas.width / 320, canvas.height / 170);
		return v >= 1 ? Math.floor(v) : v;
	});
	const DROP = [-70, -40, -16, 0, 4, 2, 0, -1, 0];
	const drop = $derived(DROP[Math.min(DROP.length - 1, Math.floor(clock / 40))]);
	const sky = $derived<SkyCue[]>([
		{ name: 'flare', x: canvas.width * (portrait ? 0.14 : 0.13), y: canvas.height * 0.98, at: 0 },
		{ name: 'flare', x: canvas.width * (portrait ? 0.86 : 0.87), y: canvas.height * 0.98, at: beat / 2, flip: true },
		// rivets going home at both ends of the word as it lands, and again under the number of spins
		...[-1, 1].flatMap((side) => [LANDS_MS, LANDS_MS + beat].map((at, i) => ({ name: 'spark' as const, x: canvas.width / 2 + side * (i ? 62 : 88) * k, y: canvas.height * 0.42 + (i ? 50 : 4) * k, at, flip: side > 0 }))),
	]);
	const px = Math.round;
	let wide = $state(0);
</script>

<FadeContainer {show}>
	<CanvasSizeRectangle backgroundColor={0x240a0c} backgroundAlpha={0.6} />
	{#if show && clock > 0}
		<SkyFx cues={sky} age={clock} {k} />
		<Sprite key={word} anchor={0.5} x={px(canvas.width / 2)} y={px(canvas.height * 0.42) + drop * k} scale={k} />
		{#if clock > LANDS_MS + beat}
			<Text
				anchor={0.5}
				x={px(canvas.width / 2)}
				y={px(canvas.height * 0.42) + 50 * k}
				scale={wide > canvas.width * 0.9 ? (canvas.width * 0.9) / wide : 1}
				text={`${spins} ${canvasLine(gameText('freeSpins'))}`}
				style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: 18 * k, fill: 0xfcad13, stroke: { color: 0x240a0c, width: 3 * k, join: 'miter' } }}
				onresize={({ width }) => (wide = Math.max(wide, width))}
			/>
		{/if}
		<PressToContinue showLabel={false} onpress={() => done()} />
	{/if}
</FadeContainer>
