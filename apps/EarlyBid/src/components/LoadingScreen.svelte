<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { MainContainer } from 'components-layout';
	import { stateUrlDerived } from 'state-shared';

	import { LOGO_ART } from '../game/artMetrics';
	import { BAR_KIT } from '../game/barKit';
	import { getContext } from '../game/context';
	import { openDoors, shutDoors } from '../game/doors.svelte';
	import { featureTextVars } from '../game/featureRules';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine, gameText, trackingFor } from '../game/i18nText';
	import { BONE, INK_DEEP } from '../game/palette';
	import { say } from '../game/say';
	import BarSlice from './ui/BarSlice.svelte';
	import { isTinyLandscape } from './ui/mummyBarGeometry';
	import { castRigs } from './CastRig.svelte';
	import NineSlice from './NineSlice.svelte';
	import PressToContinue from './PressToContinue.svelte';

	/** Logo, progress, one of the three things to know; the doors close over it and open on the game. */
	const props: { onloaded: () => void } = $props();
	const context = getContext();
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const portrait = $derived(layout.height > layout.width);
	/** pop-out S (400 x 225): one unit is a quarter of a pixel there; the tip could not be read, so it stays away */
	const tiny = $derived(isTinyLandscape(context.stateLayoutDerived.canvasSizes()));
	const ready = $derived(context.stateApp.loaded && castRigs.settled);

	const logoW = $derived(portrait ? layout.width * 0.8 : Math.min(layout.width * 0.4, layout.height * 0.68));
	const logoH = $derived((logoW * LOGO_ART.h) / LOGO_ART.w);
	const logoY = $derived(layout.height * (portrait ? 0.27 : 0.3));
	const barW = $derived(portrait ? layout.width * 0.7 : 460);
	const BAR_H = 20;
	const top = $derived(logoY + logoH / 2 + 34);

	const V = featureTextVars(stateUrlDerived.lang());
	const subtitle = canvasLine(`${V.grid} · ${gameText('loadLines', V)} · ${gameText('introMaxWin', V)}`);
	const TIPS = ([1, 2, 3] as const).map((n) => ({ title: canvasLine(say(`intro.${n}.title`)), body: canvasLine(say(`intro.${n}.body`)) }));
	const TIP_MS = 4200;

	let t = $state(0);
	let progress = $state(0);
	onMount(() => {
		const start = performance.now();
		let last = start;
		let raf = requestAnimationFrame(function tick(now) {
			t = Math.max(0, now - start);
			const goal = ready ? 100 : 80;
			progress = Math.min(goal, progress + (Math.max(0, now - last) / 1000) * 90);
			last = now;
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
	const tip = $derived(TIPS[Math.floor(t / TIP_MS) % TIPS.length]);
	const tipAlpha = $derived(Math.min(1, ((t % TIP_MS) / TIP_MS) * 9, (1 - (t % TIP_MS) / TIP_MS) * 9));

	let leaving = false;
	const go = async () => {
		if (leaving) return;
		leaving = true;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		context.eventEmitter.broadcast({ type: 'soundOnce', name: 'transition' });
		await shutDoors();
		props.onloaded();
		void openDoors();
	};
	const style = { fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, align: 'center' as const };
	const CARD = { w: 620, h: 190 };
	const cardK = $derived(portrait ? Math.min(1.15, (layout.width * 0.94) / CARD.w) : 0.92);
</script>

<Sprite key="fxVignette" width={context.stateLayoutDerived.canvasSizes().width} height={context.stateLayoutDerived.canvasSizes().height} alpha={0.55} />
<FadeContainer show={true}>
	<MainContainer>
		<Sprite key="swLogo" anchor={0.5} x={layout.width / 2} y={logoY + Math.sin(t / 900) * 3} width={logoW} height={logoH} />
		<Container x={layout.width / 2} y={top}>
			<Text text={subtitle} anchor={0.5} style={{ ...style, fontSize: tiny ? 42 : portrait ? 26 : 19, fill: BONE, letterSpacing: trackingFor(2), stroke: { color: INK_DEEP, width: 4 } }} />
			<Container y={tiny ? 58 : 36}>
				<BarSlice part={BAR_KIT.slider.track} x={-barW / 2} y={-BAR_H / 2} width={barW} height={BAR_H} k={BAR_H / BAR_KIT.slider.track.size[1]} />
				<BarSlice part={BAR_KIT.slider.fill} x={-barW / 2} y={-BAR_H / 2} width={Math.max(BAR_H, (barW * progress) / 100)} height={BAR_H} k={BAR_H / BAR_KIT.slider.fill.size[1]} />
			</Container>
			{#if !tiny}
			<Container y={66 + (CARD.h * cardK) / 2} scale={cardK}>
				<NineSlice key="swPanel" x={-CARD.w / 2} y={-CARD.h / 2} width={CARD.w} height={CARD.h} slice={125} k={0.42} />
				<Text text={tip.title} anchor={0.5} y={-48} alpha={tipAlpha} style={{ ...style, fontSize: 28, fill: 0xc53d22 }} />
				<Text text={tip.body} anchor={0.5} y={18} alpha={tipAlpha} style={{ ...style, fontSize: 21, fill: 0x1c4236, wordWrap: true, wordWrapWidth: CARD.w - 100, lineHeight: 27 }} />
			</Container>
			{/if}
		</Container>
	</MainContainer>
</FadeContainer>
{#if ready && progress >= 100}
	<PressToContinue tone="light" onpress={go} />
{/if}
