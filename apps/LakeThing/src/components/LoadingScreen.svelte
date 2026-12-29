<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { MainContainer } from 'components-layout';
	import { stateUrlDerived } from 'state-shared';

	import { LOGO_ART, PANEL_SLICE } from '../game/artMetrics';
	import { BAR_KIT } from '../game/barKit';
	import { getContext } from '../game/context';
	import { featureTextVars } from '../game/featureRules';
	import { fitLines } from '../game/fitText';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { canvasLine, gameText, trackingFor } from '../game/i18nText';
	import { openCover, shutCover } from '../game/sceneCover.svelte';
	import { CONTOUR, ACTION_DEEP } from '../game/palette';
	import { say } from '../game/say';
	import BarSlice from './ui/BarSlice.svelte';
	import { isTinyLandscape } from './ui/mummyBarGeometry';
	import { castRigs } from '../game/castRigLoad.svelte';
	import NineSlice from './NineSlice.svelte';
	import PressToContinue from './PressToContinue.svelte';

	/** Logo, progress, one of the three things to know; the cover closes over it and opens on the game. */
	const props: { onloaded: () => void } = $props();
	const context = getContext();
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const portrait = $derived(layout.height > layout.width);
	/** pop-out S (400 x 225): one unit is a quarter of a pixel there; the tip could not be read, so it stays away */
	const tiny = $derived(isTinyLandscape(context.stateLayoutDerived.canvasSizes()));
	/** a phone on its side: a unit is less than half a px. The logo makes room for letters that can be read */
	const low = $derived(!portrait && !tiny && layout.scale < 0.6);
	const ready = $derived(context.stateApp.loaded && castRigs.settled);
	/** on the foot of the page, on the strip the cards have */
	const press = $derived.by(() => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		return { x: width / 2, y: height * 0.94, size: portrait ? Math.max(16, width * 0.036) : Math.min(28, Math.max(13, height * 0.03)) };
	});

	const logoW = $derived(portrait ? layout.width * 0.8 : Math.min(layout.width * 0.4, layout.height * (low ? 0.46 : 0.68)));
	const logoH = $derived((logoW * LOGO_ART.h) / LOGO_ART.w);
	const logoY = $derived(layout.height * (portrait ? 0.27 : low ? 0.14 : 0.3));
	const barW = $derived(portrait ? layout.width * 0.7 : 460);
	const BAR_H = 20;
	const top = $derived(logoY + logoH / 2 + 34);

	const V = featureTextVars(stateUrlDerived.lang());
	const facts = [`${V.grid} · ${say('ui.ways', { n: V.ways })}`, gameText('introMaxWin', V)];
	const TIPS = ([1, 2, 3] as const).map((n) => ({ title: canvasLine(say(`intro.${n}.title`)), body: canvasLine(say(`intro.${n}.body`, V)) }));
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
		context.eventEmitter.broadcast({ type: 'soundOnce', name: 'cover_shut' });
		await shutCover();
		props.onloaded();
		void openCover();
	};
	const style = { fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, align: 'center' as const };
	/** a tip on its sheet: the words keep to the painted field, and are as large as the longest language leaves them. Upright there is room to
	 *  spare under it, and a phone needs larger letters */
	const card = $derived(portrait ? { w: 620, h: 330, title: 34, body: 29 } : low ? { w: 960, h: 420, title: 38, body: 33 } : { w: 620, h: 236, title: 28, body: 23 });
	const FRAME = 0.42;
	const { side, top: above, foot } = PANEL_SLICE.inset;
	const field = $derived({ width: card.w - (side * FRAME + 8) * 2, height: card.h - (above + foot) * FRAME - 8, y: ((above - foot) / 2) * FRAME });
	const head = $derived(card.title * 1.4);
	const cardK = $derived(portrait ? Math.min(1.15, (layout.width * 0.94) / card.w) : low ? 1 : 0.92);
</script>

<Sprite key="lkVignette" width={context.stateLayoutDerived.canvasSizes().width} height={context.stateLayoutDerived.canvasSizes().height} alpha={0.55} />
<FadeContainer show={true}>
	<MainContainer>
		<Sprite key="lkLogo" anchor={0.5} x={layout.width / 2} y={logoY + Math.sin(t / 900) * 3} width={logoW} height={logoH} />
		<Container x={layout.width / 2} y={top}>
			<!-- upright the most a round can win stands under the other two: in one line they were 10 px on a phone -->
			<Text text={portrait ? facts.map(canvasLine).join('\n') : canvasLine(facts.join(' · '))} anchor={{ x: 0.5, y: portrait ? 0.3 : 0.5 }} style={{ ...style, fontSize: tiny ? 42 : low ? 32 : portrait ? 31 : 22, lineHeight: portrait ? 38 : undefined, fill: CONTOUR, letterSpacing: trackingFor(2) }} />
			<Container y={tiny ? 58 : portrait ? 74 : 36}>
				<BarSlice part={BAR_KIT.slider.track} x={-barW / 2} y={-BAR_H / 2} width={barW} height={BAR_H} k={BAR_H / BAR_KIT.slider.track.size[1]} />
				<BarSlice part={BAR_KIT.slider.fill} x={-barW / 2} y={-BAR_H / 2} width={Math.max(BAR_H, (barW * progress) / 100)} height={BAR_H} k={BAR_H / BAR_KIT.slider.fill.size[1]} />
			</Container>
			{#if !tiny}
			<Container y={(portrait ? 106 : 66) + (card.h * cardK) / 2} scale={cardK}>
				<NineSlice key="lkPanel" x={-card.w / 2} y={-card.h / 2} width={card.w} height={card.h} slice={PANEL_SLICE.slice} k={FRAME} />
				{@const title = fitLines(tip.title, { width: field.width, height: head, size: card.title })}
				{@const body = fitLines(tip.body, { width: field.width, height: field.height - head, size: card.body })}
				<Text text={title.text} anchor={0.5} y={field.y + (head - field.height) / 2} alpha={tipAlpha} style={{ ...title.style, fill: ACTION_DEEP }} />
				<Text text={body.text} anchor={0.5} y={field.y + head / 2} alpha={tipAlpha} style={{ ...body.style, fill: CONTOUR }} />
			</Container>
			{/if}
		</Container>
	</MainContainer>
</FadeContainer>
{#if ready && progress >= 100}
	<PressToContinue at={press} onpress={go} />
{/if}
