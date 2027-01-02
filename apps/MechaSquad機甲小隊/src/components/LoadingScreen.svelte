<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';

	import CrewFigure from './CrewFigure.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import TransitionAnimation from './TransitionAnimation.svelte';
	import { getContext } from '../game/context';
	import { BODY_FONT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { FEATURE_NAMES, featureTextVars, type HeroId } from '../game/featureRules';
	import { gameTextEn as gameText } from '../game/i18nText';

	/**
	 * The loading poster: the hangar, the logo and the three pilots (English in every language, wp/AGENTS.md). The bar
	 * is a rack of ten core cells: they fill one after the other. Every figure comes from config.
	 */
	const props: { onloaded: () => void } = $props();
	const context = getContext();

	let stage = $state<'start' | 'transition'>('start');
	let now = $state(0);
	onMount(() => {
		let raf = 0;
		const start = performance.now();
		const tick = (t: number) => {
			now = Math.max(0, t - start);
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const fit = $derived(portrait ? Math.min(canvas.width / 1080, canvas.height / 1920) : Math.min(canvas.width / 1920, canvas.height / 1080));
	const whole = (v: number) => (v >= 1 ? Math.floor(v) : v);
	const k = $derived(whole((portrait ? 3.6 : 3) * fit + 0.05));
	const cover = $derived(portrait ? Math.max(canvas.width / 292, canvas.height / 512) : Math.max(canvas.width / 512, canvas.height / 300));
	const px = Math.round;
	const crew = $derived.by((): { hero: HeroId; x: number; y: number }[] => {
		const { width: w, height: h } = canvas;
		const y = px(h * (portrait ? 0.9 : 0.975));
		return portrait
			? [{ hero: 'scout', x: w * 0.2, y }, { hero: 'mechanic', x: w * 0.8, y }, { hero: 'striker', x: w * 0.5, y: y + 6 * k }]
			: [{ hero: 'scout', x: w * 0.2, y }, { hero: 'mechanic', x: w * 0.79, y }, { hero: 'striker', x: w * 0.48, y }];
	});

	const V = featureTextVars('en');
	const line = `${V.grid} · ${V.lines} LINES — ${gameText('introMaxWin', V)}`;
	const TIPS = [
		`${V.sc} OR MORE SCATTERS START ${FEATURE_NAMES.fg}`,
		'THE MECH WALKS TO EVERY CORE AND LEAVES WILDS BEHIND IT',
		'FEED IT CORES: IT GROWS UP TO 3×3, THEN ITS MULTIPLIER CLIMBS',
	];
	const TIP_MS = 3600;
	const tip = $derived(TIPS[Math.floor(now / TIP_MS) % TIPS.length]);

	const BULBS = 10;
	const BULB_IDS = [...Array(BULBS).keys()];
	let shot = $state(0);
	$effect(() => {
		const target = context.stateApp.loaded ? BULBS : Math.floor(BULBS * 0.95 * ((context.stateApp.loadingProgress ?? 0) / 100));
		const id = setInterval(() => {
			if (shot < target) shot += 1;
			else clearInterval(id);
		}, 70);
		return () => clearInterval(id);
	});
	const logoY = $derived(canvas.height * (portrait ? 0.2 : 0.25));
	const barY = $derived(logoY + 55 * k + 18 * k);
	const small = $derived(Math.max(11, 9 * k));
</script>

<FadeContainer show={stage === 'start'}>
	<Sprite key={portrait ? 'msSceneLoadPort' : 'msSceneLoad'} anchor={0.5} x={px(canvas.width / 2)} y={px(canvas.height / 2)} width={(portrait ? 292 : 512) * cover} height={(portrait ? 512 : 300) * cover} />
	<Graphics draw={(g) => void g.clear().rect(0, 0, canvas.width, canvas.height).fill({ color: 0x240a0c, alpha: 0.42 })} />
	{#each crew as { hero, x, y } (hero)}
		<CrewFigure {hero} {x} {y} height={150 * k} pixelScale={1} cue="idle" seq={0} />
	{/each}
	<Sprite key="msLogo" anchor={0.5} x={px(canvas.width / 2)} y={px(logoY)} scale={k} />
	<Container x={px(canvas.width / 2)} y={px(barY)}>
		<!-- the rack and its cells -->
		<Graphics
			draw={(g) => {
				g.clear();
				g.rect(-103 * k, -10 * k, 206 * k, 20 * k).fill(0x240a0c);
				g.rect(-102 * k, -9 * k, 204 * k, 18 * k).fill(0x8b8f94);
				g.rect(-101 * k, -7 * k, 202 * k, 15 * k).fill(0x3b5349);
				for (const i of BULB_IDS) {
					const x = -99 + i * 20;
					g.rect(x * k, -6 * k, 18 * k, 12 * k).fill(0x240a0c);
					g.rect((x + 1) * k, -5 * k, 16 * k, 10 * k).fill(i < shot ? 0xd0389c : 0x1f2530);
					if (i < shot) g.rect((x + 2) * k, -4 * k, 14 * k, 3 * k).fill(0xff94d4).rect((x + 2) * k, -4 * k, 3 * k, 2 * k).fill(0xfdfdfd);
				}
			}}
		/>
		<Text anchor={0.5} y={24 * k} text={line} style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: small, fill: 0xfcad13, stroke: { color: 0x240a0c, width: small * 0.3, join: 'miter' } }} />
		<Text
			anchor={{ x: 0.5, y: 0 }}
			y={32 * k}
			text={tip}
			style={{ fontFamily: BODY_FONT, fontWeight: '700', fontSize: small, fill: 0xfdfdfd, stroke: { color: 0x240a0c, width: small * 0.3, join: 'round' }, align: 'center', wordWrap: true, wordWrapWidth: canvas.width * (portrait ? 0.86 : 0.5) }}
		/>
	</Container>
</FadeContainer>

<FadeContainer show={stage === 'start' && context.stateApp.loaded}>
	<PressToContinue tone="light" label={gameText('pressToContinue')} onpress={() => (stage = 'transition')} />
</FadeContainer>
<FadeContainer show={stage === 'transition'}>
	<TransitionAnimation oncomplete={props.onloaded} />
</FadeContainer>
