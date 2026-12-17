<script lang="ts">
	// THE LOADING PAGE (2026-11-22, user: 讀取頁參考吸血鬼的形式 — FangFrenzy's
	// LoadingScreen; Jade 2026-11-23): a poster instead of a pale wash
	// (LoadingPoster: the hall, its lanterns glowing, a veil, the Tea Master beside
	// it), the wordmark on top, the grid and the cap under it, a themed loader
	// (LoadingGauge: the teapot pours into the jade cup) and a line of play tips. Once loaded: the feature cards, press to
	// continue, and the game's own transition as before.
	import { onMount } from 'svelte';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { MainContainer } from 'components-layout';
	import { BODY_FONT } from '../game/fonts';
	import { getContext } from '../game/context';
	import config from '../game/config';
	import TransitionAnimation from './TransitionAnimation.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import FeatureIntro from './FeatureIntro.svelte';
	import LoadingPoster from './LoadingPoster.svelte';
	import LoadingGauge from './LoadingGauge.svelte';

	type Props = { onloaded: () => void };
	const props: Props = $props();
	const context = getContext();
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const portrait = $derived(layout.width / layout.height < 1.2);

	let loadingType = $state<'start' | 'transition'>('start');
	const ways = config.numRows.reduce((a, b) => a * b, 1);
	const maxWin = config.betModes.base.max_win;
	const TIPS = [
		'EVERY TEA MASTER ON THE BOARD COLLECTS EVERY JADE CUP',
		'LANTERNS START THE FREE SPINS',
		'IN FREE SPINS, 4 / 8 / 12 TEA MASTERS ADD 10 MORE SPINS',
		'EACH STEP UP TURNS 10, J AND Q INTO JADE CUPS',
		`${ways.toLocaleString()} WAYS, LEFT TO RIGHT`,
	];

	let tick = $state(0), reducedMotion = $state(false), progress = $state(0);
	onMount(() => {
		const media = matchMedia('(prefers-reduced-motion: reduce)');
		reducedMotion = media.matches;
		const change = () => { reducedMotion = media.matches; };
		media.addEventListener('change', change);
		const timer = setInterval(() => { tick += 1; }, 40);
		return () => { clearInterval(timer); media.removeEventListener('change', change); };
	});
	$effect(() => {
		const target = context.stateApp.loaded ? 100 : 80;
		const timer = setInterval(() => {
			progress = Math.min(target, progress + 2);
			if (progress >= target) clearInterval(timer);
		}, 25);
		return () => clearInterval(timer);
	});
	const tipTime = $derived(tick * 40);
	const tipIndex = $derived(Math.floor(tipTime / 3400) % TIPS.length);
	const tipAlpha = $derived(reducedMotion ? 1 : Math.min(1, (tipTime % 3400) / 300, (3400 - (tipTime % 3400)) / 300));
	const logoWidth = $derived(Math.min(layout.width * (portrait ? 0.86 : 0.56), 640));
	const textStyle = (size: number) => ({
		fontFamily: BODY_FONT, fontSize: size, fontWeight: '700' as const, letterSpacing: 2, fill: 0xfff4dc,
		stroke: { color: 0x2a1a0c, width: 4, join: 'round' as const }, align: 'center' as const,
		wordWrap: true, wordWrapWidth: layout.width * 0.75,
	});
</script>

<FadeContainer show={loadingType === 'start'}>
	<LoadingPoster heroAspect={0.5061} showHero={!context.stateApp.loaded} {reducedMotion} />
	{#if !context.stateApp.loaded}
		<MainContainer>
			<Sprite key="v8LogoBoard" anchor={0.5} x={layout.width * 0.5} y={layout.height * (portrait ? 0.14 : 0.15)} width={logoWidth} height={logoWidth * 0.375} />
			<Text text={`${config.numReels}×${config.numRows[0]} · ${ways.toLocaleString()} WAYS · MAX WIN ${maxWin.toLocaleString()}×`} anchor={0.5}
				x={layout.width * 0.5} y={layout.height * (portrait ? 0.14 : 0.15) + logoWidth * 0.21} style={textStyle(portrait ? 17 : 15)} />
		</MainContainer>
	{/if}
</FadeContainer>

<FadeContainer show={loadingType === 'start' && !context.stateApp.loaded}>
	<MainContainer>
		<Container x={layout.width * 0.5} y={layout.height * (portrait ? 0.5 : 0.62)}>
			<LoadingGauge theme="jade" label="BREWING THE TEA" {progress} {reducedMotion} x={0} y={0} />
			<Text text={TIPS[tipIndex]} anchor={0.5} y={124} alpha={tipAlpha} style={textStyle(14)} />
		</Container>
	</MainContainer>
</FadeContainer>

<!-- feature card: takes the screen once loaded -->
<FadeContainer show={loadingType === 'start' && context.stateApp.loaded}>
	<FeatureIntro />
</FadeContainer>

<!-- press to continue -->
<FadeContainer show={loadingType === 'start' && context.stateApp.loaded}>
	<PressToContinue onpress={() => (loadingType = 'transition')} />
</FadeContainer>

<!--
	Transition between the loading screen and the game: the handover fires on
	`oncover` (the frame the blast is fully white) as well as `oncomplete`, so the
	loading screen is never revealed again behind a clearing flash.
-->
<FadeContainer show={loadingType === 'transition'}>
	<TransitionAnimation oncover={props.onloaded} oncomplete={props.onloaded} />
</FadeContainer>
