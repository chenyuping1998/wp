<script lang="ts" module>
	export type EmitterEventFreeSpinIntro = { type: 'freeSpinIntroShow'; bonusType: 'FG' | 'SFG' | 'MFG'; totalFs: number };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { CanvasSizeRectangle } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import PressToContinue from './PressToContinue.svelte';
	import SkyFx, { type SkyCue } from './SkyFx.svelte';
	import { getContext } from '../game/context';
	import { musicClock, delayTo } from '../game/musicClock';
	import { TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine, gameText } from '../game/i18nText';

	/**
	 * The feature's name over the night roof: a flare goes up on either side, the drawn word drops in and knocks twice, the number of spins under it.
	 * The flares show who is out there: the horde's heads come up along the bottom edge, one on every half beat, and sway with the music.
	 * It goes by itself after five beats (Turbo three) or on a tap.
	 */
	const context = getContext();
	const WORDS = { FG: 'zsWordHoldTillDawn', SFG: 'zsWordBackupArrives', MFG: 'zsWordAllOutAssault' } as const;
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
			// the night's music is on: the word lands (and the flare bursts) on a beat, the number of spins on the next
			const start = musicClock.next(LANDS_MS, 1) - LANDS_MS;
			beat = musicClock.beatMs();
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'flare', volume: 0.8, delay: delayTo(start) });
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'stamp', volume: 0.8, delay: delayTo(start + LANDS_MS + beat) });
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
	]);
	/** the dust the word knocks up, at both its ends */
	const dust = $derived<SkyCue[]>([-1, 1].map((side) => ({ name: 'land', x: canvas.width / 2 + side * 62 * k, y: canvas.height * 0.42 + 30 * k, at: LANDS_MS, flip: side < 0 })));
	const LOOKS = ['ZO', 'ZC', 'ZJ'] as const;
	const HEADS = 9;
	const UP = [0, 0.35, 0.7, 1.08, 1.04, 1] as const;
	/** outermost first; art px */
	const heads = $derived(
		Array.from({ length: HEADS }, (_, i) => {
			const from = i % 2 ? HEADS - 1 - (i >> 1) : i >> 1;
			const t = clock - LANDS_MS - (1 + i / 2) * (beat / 2);
			const sway = Math.floor((clock - LANDS_MS) / beat + i * 0.5) % 2;
			const up = t < 0 ? 0 : UP[Math.min(UP.length - 1, Math.floor(t / 40))];
			return { key: `zsKo${LOOKS[i % 3]}f${sway ? 16 : 1}`, x: (canvas.width * (from + 0.5)) / HEADS + ((i * 7) % 5) * k, y: canvas.height + (30 - up * (38 + ((i * 11) % 9)) + (sway ? 1 : 0)) * k, flip: from < HEADS / 2, shown: up > 0 };
		}),
	);
	const shake = $derived(clock > LANDS_MS && clock < LANDS_MS + 200 ? Math.round(3 * (1 - (clock - LANDS_MS) / 200)) * (Math.floor(clock / 40) % 2 ? 1 : -1) : 0);
	/** the number of spins knocks in like a stamp */
	const spinsY = $derived([-6, -2, 2, 0][Math.min(3, Math.floor(Math.max(0, clock - LANDS_MS - beat) / 40))]);
	const px = Math.round;
	let wide = $state(0);
</script>

<FadeContainer {show}>
	<CanvasSizeRectangle backgroundColor={0x1c0618} backgroundAlpha={0.6} />
	{#if show && clock > 0}
		<SkyFx cues={sky} age={clock} {k} />
		{#each heads as head, i (i)}
			<Sprite key={head.key} anchor={0.5} x={px(head.x)} y={px(head.y)} scale={{ x: head.flip ? -k : k, y: k }} tint={0x3a2450} alpha={head.shown ? 1 : 0} />
		{/each}
		<SkyFx cues={dust} age={clock} {k} />
		<Container x={shake * k}>
		<Sprite key={word} anchor={0.5} x={px(canvas.width / 2)} y={px(canvas.height * 0.42) + drop * k} scale={k} />
		{#if clock > LANDS_MS + beat}
			<Text
				anchor={0.5}
				x={px(canvas.width / 2)}
				y={px(canvas.height * 0.42) + (50 + spinsY) * k}
				scale={wide > canvas.width * 0.9 ? (canvas.width * 0.9) / wide : 1}
				text={`${spins} ${canvasLine(gameText('freeSpins'))}`}
				style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: 18 * k, fill: 0xfeef6f, stroke: { color: 0x1c0618, width: 3 * k, join: 'miter' } }}
				onresize={({ width }) => (wide = Math.max(wide, width))}
			/>
		{/if}
		</Container>
		<PressToContinue showLabel={false} onpress={() => done()} />
	{/if}
</FadeContainer>
