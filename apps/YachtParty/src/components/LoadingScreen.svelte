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

	type Props = { onloaded: () => void; onstart: () => void };
	const props: Props = $props();
	const context = getContext();

	let progressValue = $state(0);
	$effect(() => {
		const target = context.stateApp.loaded ? 100 : 80;
		const stop = everyFrame(() => {
			if (progressValue < target) progressValue = Math.min(progressValue + 1.6, target);
			else stop();
		});
		return () => stop();
	});

	const main = $derived(context.stateLayoutDerived.mainLayout());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(main.height > main.width);
	const platePortrait = $derived(canvas.width / canvas.height < 0.8);
	const plate = $derived(platePortrait ? { key: 'ttBgBasePortrait', w: 1080, h: 1920 } : { key: 'ttBgBase', w: 1920, h: 1080 });
	const cover = $derived(Math.max(canvas.width / plate.w, canvas.height / plate.h));

	const fgCounts = Object.keys(config.fgSpins).map(Number);
	const cards = [
		{ key: 'ypS1', title: copy('loadFreeGame'), text: copy('loadFreeGameText', { n: Math.min(...fgCounts), spins: config.fgSpins[String(Math.min(...fgCounts)) as keyof typeof config.fgSpins] }) },
		{ key: 'ypW', title: copy('loadHosts'), text: copy('loadHostsText', { max: `×${Math.max(...config.fgMults)}` }) },
		{ key: 'ypS2', title: copy('loadBonus'), text: copy('loadBonusText', { n: config.scatterTrigger }) },
	];
	/** the painted panel plate is 2000 x 1280 */
	const PLATE_RATIO = 1280 / 2000;
	const cardW = $derived(portrait ? Math.min(560, main.width * 0.7) : Math.min(400, (main.width - 120) / 3));
	const cardH = $derived(cardW * PLATE_RATIO);
	const logoW = $derived(Math.min(portrait ? 640 : 600, main.width * (portrait ? 0.78 : 0.44)));
	const logoY = $derived(main.height * (portrait ? 0.12 : 0.17));
	const cardsTop = $derived(portrait ? logoY + logoW * 0.19 + 36 : main.height * 0.37);
	const cardX = (i: number) => (portrait ? main.width / 2 : main.width / 2 + (i - 1) * (cardW + 26));
	const cardY = (i: number) => (portrait ? cardsTop + cardH / 2 + i * (cardH * 0.88 + 12) : cardsTop + cardH / 2);
	/** one line each, shrunk to the plate's paper when a language runs long */
	const words = (size: number, fill: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill });
	let titleW = $state([1, 1, 1]);
	let textW = $state([1, 1, 1]);
	const s = $derived(cardW / 400);
	const barW = $derived(Math.min(460, main.width * 0.6));
</script>

<Sprite key={plate.key} anchor={0.5} x={canvas.width / 2} y={canvas.height / 2} width={plate.w * cover} height={plate.h * cover} />
<MainContainer>
	<Sprite key="ttLogo" anchor={0.5} x={main.width / 2} y={logoY} width={logoW} height={logoW * 0.375} />
	{#if !context.stateApp.loaded}
		<!-- an ink-framed bar: paper inside, red as it fills (gone once loaded) -->
		<!-- the painted timber trough filling with the ore vein (12-03: was a code-drawn ink bar) -->
		<PaintedPlate key="ttUiTrough" x={main.width / 2 - barW / 2} y={logoY + logoW * 0.19 + 60 - 18} width={barW} height={36} border={0.3} />
		<PaintedPlate key="ttUiTroughFill" x={main.width / 2 - barW / 2} y={logoY + logoW * 0.19 + 60 - 18} width={Math.max(52, (barW * progressValue) / 100)} height={36} border={0.3} visible={progressValue > 1} />
	{/if}
	<FadeContainer show={context.stateApp.loaded}>
		{#each cards as card, i (card.key)}
			<Container x={cardX(i)} y={cardY(i)}>
				<Sprite key="ttPanel" anchor={0.5} width={cardW} height={cardH} />
					<Sprite key={card.key} anchor={0.5} y={-cardH * 0.1} width={cardH * 0.34} height={cardH * 0.34} />
					<Container y={cardH * 0.135} scale={Math.min(1, (cardW * 0.66) / titleW[i])}>
						<Text anchor={0.5} text={card.title} onresize={({ width }) => (titleW[i] = Math.max(1, width))} style={words(24 * s, GREY.ink)} />
					</Container>
					<Container y={cardH * 0.235} scale={Math.min(1, (cardW * 0.66) / textW[i])}>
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
