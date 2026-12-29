<script lang="ts">
	import PaintedPlate from './PaintedPlate.svelte';
	/**
	 * The loading page (greybox: the source app's plates greyed, design/INTERIM.md): the
	 * logo, the progress bar, then the three features on the panel plate: side by side on
	 * landscape screens, stacked on portrait ones, each with its symbol over a title and a
	 * line. Every number comes from config.
	 */
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import { everyFrame } from '../game/frameLoop';
	import { GAME_FONT } from '../game/fonts';
	import { GREY } from '../game/constants';
	import config from '../game/config';
	import { copy } from '../game/copy';
	import PressToContinue from './PressToContinue.svelte';
	import SeaSwell from './SeaSwell.svelte';
	import { swellsFor, swellOn } from '../game/backgroundScene';
	import { onMount } from 'svelte';
	import { holdAfterArt } from '../game/afterArt.svelte';

	type Props = { onloaded: () => void; onstart: () => void };
	const props: Props = $props();
	const context = getContext();

	// 12-08 (package QA): this screen now comes up as soon as its own art is in (stateApp.ts BOOT_KEYS) and the bar
	// follows the real count of the start set (stateApp.loadingProgress, 0-100) from where the page's HTML splash left
	// it (BOOT_SHARE); it was a timed run to 80 % shown only once everything had loaded. The splash fades out as this
	// screen mounts; the after-intro art gets its stand-ins now and starts loading once the start set is in (Game.svelte).
	const BOOT_SHARE = 8;
	let progressValue = $state(BOOT_SHARE);
	const target = $derived(context.stateApp.loaded ? 100 : Math.min(99, BOOT_SHARE + ((100 - BOOT_SHARE) * context.stateApp.loadingProgress) / 100));
	$effect(() => {
		const goal = target;
		const stop = everyFrame(() => {
			if (progressValue < goal) progressValue = Math.min(progressValue + Math.max(0.4, (goal - progressValue) * 0.08), goal);
			else stop();
		});
		return () => stop();
	});
	onMount(() => {
		holdAfterArt();
		(window as unknown as { __ypBootDone?: () => void }).__ypBootDone?.();
	});

	const main = $derived(context.stateLayoutDerived.mainLayout());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(main.height > main.width);
	const platePortrait = $derived(canvas.width / canvas.height < 0.8);
	const plate = $derived(platePortrait ? { key: 'ypBgBasePortrait', w: 1080, h: 1920 } : { key: 'ypBgBase', w: 1920, h: 1080 });
	const cover = $derived(Math.max(canvas.width / plate.w, canvas.height / plate.h));
	/** v23: the sea rolls here too (its painted glints left the plate), left of the pier */
	const seas = $derived(swellsFor('base', platePortrait).map((p) => ({ id: p.id, swell: swellOn(p, { x: (canvas.width - plate.w * cover) / 2, y: (canvas.height - plate.h * cover) / 2, s: cover }, 780) })));

	const fgCounts = Object.keys(config.fgSpins).map(Number);
	const cards = [
		{ key: 'ypIntroFg', title: copy('loadFreeGame'), text: copy('loadFreeGameText', { n: Math.min(...fgCounts), spins: config.fgSpins[String(Math.min(...fgCounts)) as keyof typeof config.fgSpins] }) },
		{ key: 'ypIntroHosts', title: copy('loadHosts'), text: copy('loadHostsText', { max: `×${Math.max(...config.fgMults)}` }) },
		{ key: 'ypIntroBonus', title: copy('loadBonus'), text: copy('loadBonusText', { n: config.scatterTrigger }) },
	];
	/**
	 * 12-13 (review: Low quality assets): each feature has its own painted card (art 2026-12-13-cards-transitions,
	 * 720 x 482): the picture on the top 58 %, an empty cream field below it for the words, measured on the art at
	 * y 0.665..0.94 of the card (the tightest of the three) and x 0.06..0.94. One empty template plate with a symbol
	 * pasted in the middle read as unfinished.
	 */
	const PLATE_RATIO = 482 / 720;
	const FIELD = { top: 0.665 - 0.5, bottom: 0.94 - 0.5, w: 0.84 };
	const logoW = $derived(Math.min(portrait ? 640 : 600, main.width * (portrait ? 0.78 : 0.44)));
	const logoY = $derived(main.height * (portrait ? 0.12 : 0.17));
	const cardsTop = $derived(portrait ? logoY + logoW * 0.19 + 36 : main.height * 0.37);
	/** the top of PRESS ANYWHERE (PressToContinue: 111 units off the screen's bottom). v23: on an upright tablet the sign
	 *  covered the third card's words, so the three cards end above it */
	const signTop = $derived(main.height / 2 + canvas.height / 2 / main.scale - 111);
	const cardW = $derived(portrait ? Math.min(560, main.width * 0.7, (signTop - cardsTop - 28) / 3 / PLATE_RATIO) : Math.min(400, (main.width - 120) / 3));
	const cardH = $derived(cardW * PLATE_RATIO);
	const cardX = (i: number) => (portrait ? main.width / 2 : main.width / 2 + (i - 1) * (cardW + 26));
	const cardY = (i: number) => (portrait ? cardsTop + cardH / 2 + i * (cardH + 14) : cardsTop + cardH / 2);
	const fieldY = (k: number) => cardH * (FIELD.top + (FIELD.bottom - FIELD.top) * k);
	/** one line each, shrunk to the plate's paper when a language runs long */
	const words = (size: number, fill: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill });
	let titleW = $state([1, 1, 1]);
	let textW = $state([1, 1, 1]);
	const s = $derived(cardW / 400);
	const barW = $derived(Math.min(460, main.width * 0.6));
</script>

<Sprite key={plate.key} anchor={0.5} x={canvas.width / 2} y={canvas.height / 2} width={plate.w * cover} height={plate.h * cover} />
<!-- always mounted: the sea comes in after the art has loaded, and straight on the stage it would land on top of the cards -->
<Container>
	{#if context.stateApp.loaded}
		{#each seas as p (`${platePortrait}-${p.id}`)}
			<SeaSwell {...p.swell} screenW={canvas.width} />
		{/each}
	{/if}
</Container>
<MainContainer>
	<Sprite key="ypLogo" anchor={0.5} x={main.width / 2} y={logoY} width={logoW} height={logoW * 0.375} />
	{#if !context.stateApp.loaded}
		<!-- the painted trough and its painted fill (art batch B; gone once loaded) -->
		<PaintedPlate key="ypUiTrough" x={main.width / 2 - barW / 2} y={logoY + logoW * 0.19 + 60 - 18} width={barW} height={36} border={0.3} />
		<PaintedPlate key="ypUiTroughFill" x={main.width / 2 - barW / 2} y={logoY + logoW * 0.19 + 60 - 18} width={Math.max(52, (barW * progressValue) / 100)} height={36} border={0.3} visible={progressValue > 1} />
	{/if}
	<FadeContainer show={context.stateApp.loaded}>
		{#each cards as card, i (card.key)}
			<Container x={cardX(i)} y={cardY(i)}>
				<Sprite key={card.key} anchor={0.5} width={cardW} height={cardH} />
					<Container y={fieldY(0.36)} scale={Math.min(1, (cardW * FIELD.w) / titleW[i])}>
						<Text anchor={0.5} text={card.title} onresize={({ width }) => (titleW[i] = Math.max(1, width))} style={words(24 * s, GREY.ink)} />
					</Container>
					<Container y={fieldY(0.75)} scale={Math.min(1, (cardW * FIELD.w) / textW[i])}>
						<Text anchor={0.5} text={card.text} onresize={({ width }) => (textW[i] = Math.max(1, width))} style={words(16 * s, GREY.mid)} />
					</Container>
			</Container>
		{/each}
	</FadeContainer>
</MainContainer>
<FadeContainer show={context.stateApp.loaded}>
	<PressToContinue
		onpress={() => {
			props.onstart();
			props.onloaded();
		}}
	/>
</FadeContainer>
