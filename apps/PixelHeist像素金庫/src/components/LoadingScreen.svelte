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
	 * The loading poster: the roof across from the bank, the logo and the crew of three (English in every language,
	 * wp/AGENTS.md). The loading bar is a combination lock: twelve bolts that shoot one after the other. Every figure
	 * in the words comes from config.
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
			? [{ hero: 'locksmith', x: w * 0.2, y }, { hero: 'demolition', x: w * 0.8, y }, { hero: 'hacker', x: w * 0.5, y: y + 6 * k }]
			: [{ hero: 'locksmith', x: w * 0.23, y }, { hero: 'demolition', x: w * 0.77, y }, { hero: 'hacker', x: w * 0.5, y }];
	});

	const V = featureTextVars('en');
	const line = `${V.grid} · ${V.ways} WAYS — ${gameText('introMaxWin', V)}`;
	const TIPS = [
		`${V.trigger} OR MORE VAULTS OPEN ${FEATURE_NAMES.fg}`,
		`A FULL BOARD OF ${V.cells} ADDS THE GRAND ${V.grand}×`,
		'DYNAMITE DOUBLES THE VAULTS IN ITS ROW',
	];
	const TIP_MS = 3600;
	const tip = $derived(TIPS[Math.floor(now / TIP_MS) % TIPS.length]);

	const BOLTS = 12;
	let shot = $state(0);
	$effect(() => {
		const target = context.stateApp.loaded ? BOLTS : Math.floor(BOLTS * 0.95 * ((context.stateApp.loadingProgress ?? 0) / 100));
		const id = setInterval(() => {
			if (shot < target) shot += 1;
			else clearInterval(id);
		}, 45);
		return () => clearInterval(id);
	});
	const logoY = $derived(canvas.height * (portrait ? 0.2 : 0.25));
	const barY = $derived(logoY + 67 * k + 16 * k);
	const small = $derived(Math.max(11, 9 * k));
</script>

<FadeContainer show={stage === 'start'}>
	<Sprite key={portrait ? 'phSceneLoadPort' : 'phSceneLoad'} anchor={0.5} x={px(canvas.width / 2)} y={px(canvas.height / 2)} width={(portrait ? 292 : 512) * cover} height={(portrait ? 512 : 300) * cover} />
	<Graphics draw={(g) => void g.clear().rect(0, 0, canvas.width, canvas.height).fill({ color: 0x0f0212, alpha: 0.42 })} />
	{#each crew as { hero, x, y } (hero)}
		<CrewFigure {hero} {x} {y} height={150 * k} pixelScale={1} cue="idle" seq={0} />
	{/each}
	<Sprite key="phLogo" anchor={0.5} x={px(canvas.width / 2)} y={px(logoY)} scale={k} />
	<Container x={px(canvas.width / 2)} y={px(barY)}>
		<Graphics
			draw={(g) => {
				g.clear();
				const step = 14;
				const w = BOLTS * step + 4;
				g.rect((-w / 2) * k, -7 * k, w * k, 14 * k).fill(0x0f0212);
				g.rect((-w / 2 + 1) * k, -6 * k, (w - 2) * k, 12 * k).fill(0x322e6c);
				g.rect((-w / 2 + 2) * k, -5 * k, (w - 4) * k, 10 * k).fill(0x20172e);
				for (let i = 0; i < BOLTS; i++) {
					const x = -w / 2 + 3 + i * step;
					g.rect(x * k, -4 * k, 12 * k, 8 * k).fill(0x0f0212);
					if (i < shot) {
						g.rect((x + 1) * k, -3 * k, 10 * k, 6 * k).fill(0xfdab05);
						g.rect((x + 1) * k, -3 * k, 10 * k, 2 * k).fill(0xfedd23);
					}
				}
			}}
		/>
		<Text anchor={0.5} y={18 * k} text={line} style={{ fontFamily: TITLE_FONT, fontWeight: TITLE_FONT_WEIGHT, fontSize: small, fill: 0xfedd23, stroke: { color: 0x0f0212, width: small * 0.3, join: 'miter' } }} />
		<Text
			anchor={{ x: 0.5, y: 0 }}
			y={26 * k}
			text={tip}
			style={{ fontFamily: BODY_FONT, fontWeight: '700', fontSize: small, fill: 0xfdfdfd, stroke: { color: 0x0f0212, width: small * 0.3, join: 'round' }, align: 'center', wordWrap: true, wordWrapWidth: canvas.width * (portrait ? 0.86 : 0.5) }}
		/>
	</Container>
</FadeContainer>

<FadeContainer show={stage === 'start' && context.stateApp.loaded}>
	<PressToContinue tone="light" label={gameText('pressToContinue')} onpress={() => (stage = 'transition')} />
</FadeContainer>
<FadeContainer show={stage === 'transition'}>
	<TransitionAnimation oncomplete={props.onloaded} />
</FadeContainer>
