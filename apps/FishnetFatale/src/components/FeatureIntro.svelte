<script lang="ts">
	import { pearlRules } from '../game/pearlRules';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { onMount } from 'svelte';

	import { getContext } from '../game/context';
	import { GAME_FONT, TITLE_FONT, GAME_FONT_WEIGHT, BODY_FONT } from '../game/fonts';
	import { socialTerms } from '../game/socialTerms';
	import { gameText } from '../game/i18nText';
	import { BAR_KIT } from '../game/barKit';
	import BarSlice from './ui/BarSlice.svelte';
	import config from '../game/config';
	import geometry from '../game/artGeometry.json';
	import { CanvasTextMetrics } from 'pixi.js';

	// CJK line breaking for the card bodies (12-13 self-check, zh/ja at 390x844): never start a line with closing
	// punctuation, a small kana or the long-vowel mark, never end one on an opening bracket, never split a Latin word
	// or number glued into CJK text.
	// Only these bodies wrap with breakWords, so pixi's hook changes no other text in the game.
	const NO_LINE_START = '，。、：；！？）」』〉》】ー・…％ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ', NO_LINE_END = '（「『〈《【', LATIN = /[A-Za-z0-9×]/;
	const CJK = /[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]/;
	CanvasTextMetrics.canBreakChars = (char: string, next: string) =>
		!NO_LINE_START.includes(next) && !NO_LINE_END.includes(char) && !(LATIN.test(char) && LATIN.test(next));

	/**
	 * The loading-screen feature cards: the title wordmark and three illustrated
	 * cards — the tumble, the High-Roller chips, the free-game
	 * running total. Side by side in landscape, stacked in portrait.
	 * The pictures carry no text; every figure on the cards comes from config.
	 * Fishnet 12-13: the card is the show's painted window frame (BAR_KIT.popPanel; was a code-drawn rounded
	 * rectangle, A21), titles and bodies in the 16 languages (game/i18nText; were English only). A long title
	 * shrinks to the card's width, a long body to the room under it.
	 */
	const context = getContext();
	const T = socialTerms();

	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const stacked = $derived(layout.width / layout.height < 1.2);
	const logoWidth = $derived(stacked ? Math.min(layout.width * 0.82, 680) : Math.min(layout.width * 0.6, 520));
	const cardW = $derived(stacked ? layout.width * 0.87 : Math.min(layout.width * 0.25, 490));
	const cardH = $derived(stacked ? layout.height * 0.21 : Math.min(layout.height * 0.57, cardW * 1.38));

	// a short staggered drop-in, then everything holds still
	let introMs = $state(0);
	onMount(() => {
		const start = performance.now();
		let frame = 0;
		const tick = (now: number) => {
			introMs = Math.min(1100, now - start);
			if (introMs < 1100) frame = requestAnimationFrame(tick);
		};
		frame = requestAnimationFrame(tick);
		const fallback = setTimeout(() => (introMs = 1100), 1500);
		return () => {
			cancelAnimationFrame(frame);
			clearTimeout(fallback);
		};
	});
	const entryTail = (index: number) => {
		const progress = Math.max(0, Math.min(1, (introMs - index * 105) / 480));
		return (1 - progress) ** 2;
	};

	const maxFree = pearlRules.max;
	const panels = [
		{
			key: 'mgIntro1',
			title: gameText('introTumbleTitle'),
			body: gameText('introTumbleBody').replace('{pays}', T.pays),
		},
		{
			key: 'mgIntro2',
			title: gameText('introChipsTitle'),
			body: gameText('introChipsBody'),
		},
		{
			key: 'mgIntro3',
			title: gameText('freeSpins'),
			body: gameText('introTotalBody').replace('{n}', String(maxFree)),
		},
	];

	const INK = 0xf8f6f2;
	// the painted frame's corners at about a third of their drawn size on a ~400 px card (popup.png 640x456)
	const cardK = $derived(Math.max(0.3, Math.min(0.55, Math.min(cardW, cardH) / 900)));
	// measured text, for the fits
	let titleW = $state([1, 1, 1]);
	let bodyH = $state([1, 1, 1]);
</script>

<MainContainer>
	<Container x={layout.width * 0.5} y={layout.height * (stacked ? 0.115 : 0.15)}>
		<Sprite key="mgLogo" anchor={0.5} width={logoWidth} height={logoWidth * 0.375} />
	</Container>
	{#each panels as panel, i (panel.key)}
		{@const cx = stacked ? layout.width * 0.5 : layout.width * (0.23 + i * 0.27)}
		{@const cy = stacked ? layout.height * (0.35 + i * 0.225) : layout.height * 0.57}
		{@const tail = entryTail(i)}
		{@const pw = cardW * (stacked ? 0.4 : 0.82)}
		{@const sceneX = stacked ? -cardW * 0.25 : 0}
		{@const sceneY = stacked ? 0 : -cardH * 0.16}
		{@const textX = stacked ? cardW * 0.2 : 0}
		<Container x={cx} y={cy - 34 * tail} rotation={(i - 1) * 0.02 * tail} alpha={1 - tail}>
			<BarSlice part={BAR_KIT.popPanel} x={-cardW / 2} y={-cardH / 2} width={cardW} height={cardH} k={cardK} />
			<Sprite key={panel.key} anchor={0.5} x={sceneX} y={sceneY} width={pw} height={pw * 0.75} />
			{#if i === 1}
				<!-- values on the painting's bulbs (Plumed Altar); Delft card 2 writes none (geometry.card2 = [], house rule E1) -->
				{#each geometry.card2 as pearl (pearl.value)}
					<Text text={`${pearl.value}x`} anchor={0.5} x={sceneX + (pearl.x - 0.5) * pw} y={sceneY + (pearl.y - 0.5) * pw * 0.75}
						style={{fontFamily:GAME_FONT,fontWeight:GAME_FONT_WEIGHT,fontSize:pw*.052,fill:0xffd84a,stroke:{color:0x5a1008,width:Math.max(2,pw*.009)}}} />
				{/each}
			{:else if i === 2 && geometry.card3.total}
				<!-- the painted plaque the chips flow into is the running TOTAL (12-14 AI-feel audit: left blank it read as an
				     empty sign). Written like the game's own TOTAL plate (MedusaThrow): cream TOTAL over a gold value, inside the
				     enamel face with margin (house-rules E1); card3.total is measured by build_fishnet_art.py card3_plaque -->
				{@const total = geometry.card3.total}
				{@const plaqueH = ('h' in total ? total.h : 0.25) * pw * 0.75}
				<!-- stacked (portrait) the picture is ~150 px wide and TOTAL would be ~5 px: the value alone, filling the plate -->
				{#if !stacked}
					<Text text="TOTAL" anchor={0.5} x={sceneX + (total.x - 0.5) * pw} y={sceneY + (total.y - 0.5) * pw * 0.75 - plaqueH * 0.2}
						style={{fontFamily:TITLE_FONT,fontWeight:GAME_FONT_WEIGHT,fontSize:plaqueH*.22,fill:0xfff2d6,letterSpacing:plaqueH*.02}} />
				{/if}
				<Text text="×250" anchor={0.5} x={sceneX + (total.x - 0.5) * pw} y={sceneY + (total.y - 0.5) * pw * 0.75 + (stacked ? 0 : plaqueH * 0.13)}
					style={{fontFamily:GAME_FONT,fontWeight:GAME_FONT_WEIGHT,fontSize:plaqueH*(stacked ? .58 : .36),fill:0xffd84a,stroke:{color:0x1b2546,width:Math.max(2,plaqueH*.03)}}} />
			{/if}
			<!-- a title gets the body's own width: stacked, half the card would reach the picture and the chrome edge -->
			{@const titleRoom = cardW * (stacked ? 0.46 : 0.8)}
			{@const bodyTop = stacked ? -cardH * 0.12 : cardH * 0.25}
			{@const bodyRoom = cardH * 0.5 - cardH * (stacked ? 0.1 : 0.06) - bodyTop}
			<Container x={textX} y={stacked ? -cardH * 0.28 : cardH * 0.17} scale={Math.min(1, titleRoom / titleW[i])}>
				<Text
					text={panel.title}
					anchor={0.5}
					onresize={({ width }) => (titleW[i] = Math.max(1, width))}
					style={{
						fontFamily: TITLE_FONT,
						fontWeight: GAME_FONT_WEIGHT,
						fontSize: stacked ? Math.max(19, cardW * 0.05) : cardW * 0.08,
						fill: 0xe6cf9a,
					}}
				/>
			</Container>
			<Container x={textX} y={bodyTop} scale={Math.min(1, bodyRoom / bodyH[i])}>
			<Text
				text={panel.body}
				anchor={{ x: 0.5, y: 0 }}
				onresize={({ height }) => (bodyH[i] = Math.max(1, height))}
				style={{
					fontFamily: BODY_FONT,
					fontSize: stacked ? Math.max(16, cardW * 0.035) : cardW * 0.052,
					lineHeight: stacked ? Math.max(21, cardW * 0.046) : cardW * 0.067,
					fill: INK,
					align: 'center',
					wordWrap: true,
					// 12-13 self-check: Japanese / Chinese have no spaces, so the whole body was one token and ran out past the
					// card at 390x844; CJK text may break between characters, everything else still breaks between words only
					breakWords: CJK.test(panel.body),
					wordWrapWidth: cardW * (stacked ? 0.46 : 0.8),
				}}
			/>
			</Container>
		</Container>
	{/each}
</MainContainer>
