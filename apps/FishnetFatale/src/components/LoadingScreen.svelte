<script lang="ts">
	import { Sprite } from 'pixi-svelte';
	import { onMount } from 'svelte';
	import { FadeContainer } from 'components-pixi';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import { TITLE_FONT } from '../game/fonts';
	import TransitionAnimation from './TransitionAnimation.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import FeatureIntro from './FeatureIntro.svelte';
	import WinWarm from './WinWarm.svelte';
	import BarSlice from './ui/BarSlice.svelte';
	import { BAR_KIT } from '../game/barKit';
	import { BACKGROUND_SIZE } from '../game/backgroundMotion';

	type Props = {
		onloaded: () => void;
	};

	const props: Props = $props();
	const context = getContext();

	let loadingType = $state<'start' | 'transition'>('start');
	let ringAngle=$state(0);
	onMount(()=>{let raf=0,last=0;const tick=(now:number)=>{if(last&&!document.hidden)ringAngle+=(now-last)/1000*1.4;last=now;raf=requestAnimationFrame(tick);};raf=requestAnimationFrame(tick);return()=>cancelAnimationFrame(raf);});

	// Animate progress bar smoothly
	let animatedProgress = $state(0);
	$effect(() => {
		const target = context.stateApp.loaded ? 100 : 80;
		const interval = setInterval(() => {
			if (animatedProgress < target) {
				animatedProgress = Math.min(animatedProgress + 1.3, target);
			} else {
				clearInterval(interval);
			}
		}, 16);
		return () => clearInterval(interval);
	});

	// The title wordmark is lettering only, no board behind it (the house style of
	// the recent titles), on a 1600x600 canvas.
	const logoWidth = $derived(Math.min(context.stateLayoutDerived.mainLayout().width * 0.82, 680));
	const LOGO_Y = 0.24;

	// the loading bar: the menu's painted volume slider (barKit.slider: a navy groove in a chrome rim, and its
	// turquoise fill), 3-sliced so the round ends never stretch; the fill never narrower than its two round ends
	const barWidth = $derived(Math.min(400, context.stateLayoutDerived.mainLayout().width * 0.6));
	const barHeight = $derived(Math.max(14, barWidth / 16));
	const barX = $derived(context.stateLayoutDerived.mainLayout().width * 0.5 - barWidth / 2);
	const barY = $derived(context.stateLayoutDerived.mainLayout().height * LOGO_Y + logoWidth * 0.26 - barHeight / 2);
	const fillWidth = $derived((barWidth * animatedProgress) / 100);

	// the 16:9 scene fills the whole CANVAS at its own aspect, cropped about the centre: exactly where Background
	// (backgroundScene.setBounds) and the transition gate draw it. Self-check 12-14: it used to cover only the
	// main layout, so on a 16:10 screen the game's own backdrop showed in a 45 px strip along the top and bottom
	// with a visible seam (the chandeliers cut off at the strip's edge).
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const bgCover = $derived(Math.max(canvas.width / BACKGROUND_SIZE.width, canvas.height / BACKGROUND_SIZE.height));
</script>

<FadeContainer show={loadingType === 'start'}>
	<Sprite
		key="mgBgBase"
		anchor={0.5}
		x={canvas.width * 0.5}
		y={canvas.height * 0.5}
		width={BACKGROUND_SIZE.width * bgCover}
		height={BACKGROUND_SIZE.height * bgCover}
	/>
	<!-- a light wash keeps the busy plaza behind the lettering: the whole canvas (self-check 11-17: a
	     rectangle drawn from the game box left a hard-edged dark block over the top-left as it faded) -->
	<CanvasSizeRectangle backgroundColor={0x1d3051} backgroundAlpha={0.33} />
	<MainContainer>

		{#if !context.stateApp.loaded}
		<Sprite
			key="mgLogo"
			anchor={0.5}
			x={context.stateLayoutDerived.mainLayout().width * 0.5}
			y={context.stateLayoutDerived.mainLayout().height * LOGO_Y}
			width={logoWidth}
			height={logoWidth * 0.375}
		/>
		{/if}
		{#if !context.stateApp.loaded}
			<Sprite key="mgLoader" anchor={0.5} x={context.stateLayoutDerived.mainLayout().width * 0.5}
				y={context.stateLayoutDerived.mainLayout().height * LOGO_Y + logoWidth * 0.48} width={90} height={90} rotation={ringAngle} />
		{/if}
	</MainContainer>
</FadeContainer>

<!--
	Loading bar, house style: one bar under the title and nothing else — no percentage, no tips carousel, no
	strapline. Painted (house-rules A21, 12-13): the menu's volume slider from the bar kit, its turquoise fill
	growing along the navy groove; it was a code-drawn dark rect with a green fill.
-->
<FadeContainer show={loadingType === 'start' && !context.stateApp.loaded}>
	<MainContainer>
		<BarSlice part={BAR_KIT.slider.track} x={barX} y={barY} width={barWidth} height={barHeight} k={barHeight / BAR_KIT.slider.track.size[1]} />
		<BarSlice
			part={BAR_KIT.slider.fill}
			x={barX}
			y={barY}
			width={Math.max(barHeight, fillWidth)}
			height={barHeight}
			k={barHeight / BAR_KIT.slider.fill.size[1]}
			visible={fillWidth > 0}
		/>
	</MainContainer>
</FadeContainer>

<!-- feature cards take the screen (with their own copy of the wordmark) once the bar fills -->
<FadeContainer show={loadingType === 'start' && context.stateApp.loaded}>
	<FeatureIntro />
</FadeContainer>

<!-- 12-15: the first win's GPU setup happens here, on the still intro cards, not 2 s into the first round (WinWarm) -->
{#if loadingType === 'start' && context.stateApp.loaded}
	<WinWarm />
{/if}

<FadeContainer show={loadingType === 'start' && context.stateApp.loaded}>
	<PressToContinue fontFamily={TITLE_FONT} onpress={() => (loadingType = 'transition')} />
</FadeContainer>

<!--
	Transition between the loading screen and the game: the starburst gate opens onto the stage's own backdrop. The
	handover fires on `oncover` — the frame the gate's backdrop fully covers the screen — so the loading screen is
	torn down behind it rather than reappearing for a beat after it.
-->
<FadeContainer show={loadingType === 'transition'}>
	<TransitionAnimation backdrop="mgBgBase" oncover={props.onloaded} oncomplete={props.onloaded} />
</FadeContainer>
