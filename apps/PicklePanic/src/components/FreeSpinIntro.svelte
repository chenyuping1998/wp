<script lang="ts" module>
	export type EmitterEventFreeSpinIntro =
		| { type: 'freeSpinIntroShow' }
		| { type: 'freeSpinIntroHide' }
		| { type: 'freeSpinIntroUpdate'; totalFreeSpins: number; extraSpins?: number };
</script>

<script lang="ts">
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { NUMBER_FONT } from '../game/fonts';
	import { Container } from 'pixi-svelte';
	import { CanvasSizeRectangle } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { waitForResolve } from 'utils-shared/wait';
	import { Sprite, Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { gameText } from '../game/i18nText';
	import InkNumber from './InkNumber.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import FreeSpinAnimation from './FreeSpinAnimation.svelte';
	import CardLife from './CardLife.svelte';

	const context = getContext();

	let show = $state(false);
	let freeSpinsFromEvent = $state(0);
	let oncomplete = $state(() => {});

	const title = gameText('freeSpins');
	const subtitle = gameText('spinsAwarded');

	// The count slams onto the plan poster like a rubber stamp once the sign has
	// dropped (FreeSpinAnimation's drop is 700ms), and the title rides in ahead
	// of it. One rAF clock from the moment the intro shows.
	const TITLE_AT = 350;
	const STAMP_AT = 750;
	let t = $state(0);
	let raf = 0;
	const startClock = () => {
		cancelAnimationFrame(raf);
		const start = performance.now();
		const tick = (now: number) => {
			t = now - start;
			// keeps running while the card waits for the press (review 2026-11-18:
			// a waiting card must move — it used to freeze 2 s after the stamp)
			if (show) raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
	};
	$effect(() => () => cancelAnimationFrame(raf));
	const titlePose = $derived.by(() => {
		const k = Math.min(1, Math.max(0, (t - TITLE_AT) / 300));
		return { alpha: k, y: (1 - k) * -40 };
	});
	const stampScale = $derived.by(() => {
		const k = (t - STAMP_AT) / 380;
		if (k <= 0) return 0;
		if (k >= 1) return 1;
		return k < 0.45 ? 2.6 - 1.75 * (k / 0.45) : 0.85 + 0.15 * Math.sin(((k - 0.45) / 0.55) * Math.PI * 0.5);
	});
	// after the stamp: the bells re-ring every 2.4 s, the count beats, the title bobs
	const afterStamp = $derived(Math.max(0, t - STAMP_AT - 400));
	const ring = $derived.by(() => {
		const ph = (t - STAMP_AT) % 2400;
		return Math.sin(ph / 90) * 0.12 * Math.max(0, 1 - ph / 1100);
	});
	const beat = $derived.by(() => {
		if (afterStamp <= 0) return 1;
		const ph = (afterStamp % 1400) / 1400;
		return 1 + 0.07 * Math.max(0, Math.sin(ph * Math.PI * 2)) ** 3;
	});
	const bob = $derived(afterStamp > 0 ? Math.sin(afterStamp / 520) * 4 : 0);
	let stamped = false;
	$effect(() => {
		if (stampScale > 0 && stampScale <= 1 && !stamped && t > STAMP_AT + 150) {
			stamped = true;
			context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.6 });
			context.eventEmitter.broadcast({ type: 'soundStamp' });
		}
	});

	context.eventEmitter.subscribeOnMount({
		freeSpinIntroShow: () => {
			show = true;
			stamped = false;
			startClock();
		},
		freeSpinIntroHide: () => (show = false),
		freeSpinIntroUpdate: async (emitterEvent) => {
			freeSpinsFromEvent = emitterEvent.extraSpins ?? emitterEvent.totalFreeSpins;
			await waitForResolve((resolve) => (oncomplete = resolve));
		},
	});
</script>

<FadeContainer {show}>
	<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.5} />

	<CardLife layer="back" />
	<FreeSpinAnimation>
		{#snippet children({ sizes })}
			<!-- title slot = top 30% of the paper, sized by title_free.png's INK
			     (214..1385 x 177..322 of 1600x500) so it can never reach the frame -->
			{@const ts = Math.min((sizes.width * 0.9) / 1171, (sizes.height * 0.3 * 0.9) / 145)}
			<Container y={-sizes.height * 0.35 + 0.5 * ts + titlePose.y + bob} alpha={titlePose.alpha}>
				<Text text={title} anchor={0.5} style={{fontFamily:GAME_FONT,fontSize:Math.min(sizes.width*.105,sizes.height*.2),fill:0x171c1a}}/>
			</Container>
			<!-- The bells that won it, either side of the count, so the board's own
			     Scatter is what the player sees again here rather than a bare
			     number on paper (review 2026-10-13). They ring in with the stamp. -->
			{#if stampScale > 0}
				{@const bell = Math.min(sizes.height * 0.8, sizes.width * 0.24)}
				{#each [-1, 1] as side (side)}
					<Container x={side * sizes.width * 0.33} y={sizes.height * 0.04} scale={Math.min(1, stampScale)}
						rotation={side * 0.1 + ring * side}>
						<Sprite key="gbS" anchor={0.5} width={bell} height={bell} />
					</Container>
				{/each}
			{/if}
			{#if stampScale > 0}
				<Container y={sizes.height * 0.025} scale={stampScale * beat} rotation={-0.06}>
					<InkNumber text={freeSpinsFromEvent} fontSize={Math.min(sizes.width * 0.22, sizes.height * 0.42)} role="fs"/>
				</Container>
			{/if}
			<Text
				anchor={0.5}
				y={sizes.height * 0.375}
				text={subtitle}
				style={{
					fontFamily: GAME_FONT,
					fontSize: Math.min(sizes.width * 0.05, sizes.height * 0.14, (sizes.width * 1.1) / subtitle.length),
					fontWeight: GAME_FONT_WEIGHT,
					letterSpacing: 4,
					fill: 0x171c1a,
				}}
			/>
		{/snippet}
	</FreeSpinAnimation>
	<CardLife layer="front" />

	<PressToContinue onpress={() => oncomplete()} />
</FadeContainer>
