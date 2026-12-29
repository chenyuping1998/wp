<script lang="ts">
	import PaintedPlate from './PaintedPlate.svelte';
	/**
	 * The loading page, in the game's own woodcut dress (12-01; it was the grey interim:
	 * a darkened plate, three ink cards and a hairline bar). The mine plate at full
	 * strength, the logo, an ink-framed progress bar in the three inks, then the opening card.
	 *
	 * 12-06 (Stone: 「這太鳥了」): the card now carries what the approved Bounty Blade card does -
	 * four panels (ores, sack WILD, dynamite BONUS, the three buys with prices) each
	 * with its symbol big and a sentence that says what it does, and "lines / max win" on the
	 * prompt sign - and the sign sits wholly on screen (it ran off the bottom edge, and the cards
	 * were one cryptic line each: "× (1 + Ores)").
	 */
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import { everyFrame } from '../game/frameLoop';
	import { GAME_FONT, TITLE_FONT, spacingFor } from '../game/fonts';
	import { stateUrlDerived } from 'state-shared';
	import { GREY } from '../game/constants';
	import config from '../game/config';
	import { copy } from '../game/copy';
	import { MODE_NAMES, getSocialTerms } from '../game/socialTerms';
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

	const T = getSocialTerms();
	const buys = `${MODE_NAMES.BUY_COIN} ${config.betModes.buy_coin.cost}×\n${MODE_NAMES.BONUS} ${config.betModes.bonus.cost}×\n${MODE_NAMES.BONUS_PLUS} ${config.betModes.bonus_plus.cost}×`;
	const cards = [
		{ key: 'ttIcoW', title: copy('ores'), text: copy('introOres', { min: config.coinMults.min, max: config.coinMults.max }) },
		{ key: 'ttIcoPOT', title: copy('sackWild'), text: copy('introSack') },
		{ key: 'ttIcoS', title: copy('bonusGame'), text: copy('introDynamite', { n: config.bonusTrigger, r: config.bonus.respins }) },
		{ key: 'ttUpTELLER', title: T.buyBonusName, text: buys },
	];
	const lineCount = Object.keys(config.paylines).length;
	const footer = `${lineCount} ${copy('lines').toUpperCase()}  /  ${copy('maxWin')} ${config.maxWin.toLocaleString('en-US')}×`;

	// the prompt sign's height, its gap to the screen edge, and the band the cards may use between the logo and the sign
	const SIGN_H = 156;
	const SIGN_GAP = 14;
	const logoW = $derived(Math.min(portrait ? 560 : 500, main.width * (portrait ? 0.7 : 0.34)));
	const logoH = $derived(logoW * 0.375);
	const logoY = $derived(portrait ? main.height * 0.085 : main.height * 0.125);
	/** 12-22: the volatility row under the logo is gone (house-rules D11), the cards take its room */
	const bandTop = $derived(logoY + logoH / 2 + 22);
	const bandBottom = $derived(main.height - SIGN_GAP - SIGN_H - 14);
	/** 2 × 2 on portrait and on the near-square tablet layout (1000 × 1000), where four columns would be 200 wide */
	const stacked = $derived(main.width / main.height < 1.3);
	const cols = $derived(stacked ? 2 : 4);
	const rows = $derived(stacked ? 2 : 1);
	const GAP = 22;
	const cardW = $derived(Math.min(stacked ? 360 : 340, (main.width - 2 * (stacked ? 36 : 60) - (cols - 1) * GAP) / cols));
	const cardH = $derived(Math.min(portrait ? 420 : 380, (bandBottom - bandTop - (rows - 1) * GAP) / rows));
	const bandMid = $derived((bandTop + bandBottom) / 2);
	const cardX = (i: number) => main.width / 2 + ((i % cols) - (cols - 1) / 2) * (cardW + GAP);
	const cardY = (i: number) => bandMid + (Math.floor(i / cols) - (rows - 1) / 2) * (cardH + GAP);
	/** inside the timber frame: its corners take about 13 % of the narrow side */
	const inset = $derived(Math.min(cardW, cardH) * 0.13);
	const iconS = $derived(Math.min(cardW * 0.4, cardH * (portrait ? 0.26 : 0.3)));
	const textW = $derived(cardW - 2 * inset - 6);
	const words = (size: number, fill: number, wrap = 0) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill, align: 'center' as const, ...(wrap ? { wordWrap: true, wordWrapWidth: wrap, lineHeight: size * 1.28, breakWords: true } : {}) });
	let titleW = $state([1, 1, 1, 1]);
	let bodyH = $state([1, 1, 1, 1]);
	/** the body's room: from under the title to the frame's lower edge */
	const bodyTop = $derived(-cardH / 2 + inset + iconS + 50);
	/** a long language (fi 12-06) gives up to 35 % of its icon before its words shrink */
	const iconOf = (i: number) => iconS - Math.min(iconS * 0.35, Math.max(0, bodyH[i] - bodyRoom));
	const topOf = (i: number) => -cardH / 2 + inset + iconOf(i) + 50;
	const roomOf = (i: number) => cardH / 2 - inset - 4 - topOf(i);
	/** type sizes: the portrait layout is drawn at about half size on a phone, so its words start bigger */
	const titleSize = $derived(portrait ? 32 : 26);
	const bodySize = $derived(portrait ? 25 : 21);
	const bodyRoom = $derived(cardH / 2 - inset - 4 - bodyTop);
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
				<PaintedPlate key="ttUiFrame" centred width={cardW} height={cardH} border={0.34} />
				<Sprite key={card.key} anchor={0.5} y={-cardH / 2 + inset + iconOf(i) / 2 + 2} width={iconOf(i)} height={iconOf(i)} />
				<Container y={-cardH / 2 + inset + iconOf(i) + 24} scale={Math.min(1, textW / titleW[i])}>
					<Text anchor={0.5} text={card.title.toUpperCase()} onresize={({ width }) => (titleW[i] = Math.max(1, width))} style={{ ...words(titleSize, GREY.mid), fontFamily: TITLE_FONT, letterSpacing: spacingFor(stateUrlDerived.lang(), 1) }} />
				</Container>
				<Container y={topOf(i)} scale={Math.min(1, roomOf(i) / bodyH[i])}>
					<Text anchor={{ x: 0.5, y: 0 }} text={card.text} onresize={({ height }) => (bodyH[i] = Math.max(1, height))} style={words(bodySize, 0x2a201a, textW)} />
				</Container>
			</Container>
		{/each}
	</FadeContainer>
</MainContainer>
<FadeContainer show={context.stateApp.loaded}>
	<PressToContinue
		info={footer}
		height={SIGN_H}
		gap={SIGN_GAP}
		onpress={() => {
			props.onstart();
			props.onloaded();
		}}
	/>
</FadeContainer>
