<script lang="ts">
	import MaxPlaque from './MaxPlaque.svelte';
	import config from '../game/config';
	import PickleLogo from './PickleLogo.svelte';
	import { getSocialTerms } from '../game/socialTerms';
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';
	import { stateUrlDerived } from 'state-shared';
	import { gameText } from '../game/i18nText';
	import { removedLabelsAtLevel } from '../game/chefMeter';
	const terms = getSocialTerms();
	const social = stateUrlDerived.social();
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { getContext } from '../game/context';
	import { GAME_FONT } from '../game/fonts';
	const context = getContext();
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const stacked = $derived(layout.width / layout.height < 1.2);
	const cardW = $derived(layout.width * (stacked ? 0.84 : 0.25));
	const cardH = $derived(stacked ? layout.height * 0.195 : Math.min(layout.height * 0.55, cardW * 1.35));
	// 12-29: in the player's language (they were English whatever ?lang= said), each line set to the room its card really
	// has: "…then Q become Jars." ran over the card's bottom rail. Social play stays English with its own word for the bet.
	const spins = config.banditMeter;
	const together = (list: string) => list.replaceAll(' / ', '\u00a0/\u00a0'); // never broken across two lines
	const syms = together(removedLabelsAtLevel(spins.replacements.length));
	const maxWin = config.betModes.base.max_win.toLocaleString('en-US');
	const panels = $derived([
		{ key: 'gbW', title: gameText('cardCookTitle'), body: gameText('cardCookBody') },
		{ key: 'gbS', title: gameText('freeSpins'), body: gameText('cardSpinsBody', { list: together(spins.thresholds.join(' / ')), n: spins.spinsAdded, syms }) },
		{ key: 'gbL1', title: gameText('cardMaxTitle'), body: social ? `The total win is capped at ${maxWin}× your base ${terms.bet}.` : gameText('cardMaxBody', { m: maxWin }) },
	] as const);
	const breakWords = ['ja', 'zh'].includes(stateUrlDerived.lang());
	const measured = (text: string, size: number, width?: number) =>
		CanvasTextMetrics.measureText(text, new TextStyle({ fontFamily: GAME_FONT, fontSize: size, lineHeight: size * 1.18, ...(width ? { wordWrap: true, breakWords, wordWrapWidth: width } : {}) }));
	const titleSize = (text: string, size: number, width: number) => Math.min(size, (size * width) / Math.max(1, measured(text, size).width));
	const bodySize = (text: string, size: number, width: number, height: number) => {
		let s = size;
		for (; s > size * 0.5; s *= 0.96) {
			const m = measured(text, s, width);
			if (m.height <= height && m.maxLineWidth <= width) break;
		}
		return s;
	};
	// Arabic: the canvas lays a line out left to right unless the line itself says otherwise, and "4 / 8 / 12 …: +10 …"
	// came out in the wrong order; each wrapped line opens with the right-to-left mark
	const rtl = stateUrlDerived.lang() === 'ar';
	const lines = (text: string, size: number, width: number) =>
		rtl ? measured(text, size, width).lines.map((line) => `\u202b${line.trim()}\u202c`).join('\n') : text;
	// A WAITING CARD MUST MOVE (review 2026-11-18; Bounty Blade 11-18 lesson):
	// the three cards used to sit dead still until the press. They now drop in
	// one after another with an overshoot, then hang and sway from their pins,
	// and the icon on each bobs on its own beat.
	import { onMount } from 'svelte';
	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		let raf = 0;
		const tick = (now: number) => { t = (now - start) / 1000; raf = requestAnimationFrame(tick); };
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const backOut = (p: number) => 1 + 2.4 * (p - 1) ** 3 + 1.4 * (p - 1) ** 2;
	const cardPose = (i: number) => {
		const p = clamp((t - 0.15 - i * 0.16) / 0.5);
		const k = backOut(p);
		const live = clamp((t - 0.7 - i * 0.16) / 0.6);
		return {
			dy: -layout.height * 0.18 * (1 - k),
			alpha: clamp(p * 3),
			rotation: (1 - k) * (i - 1) * 0.12 + live * 0.022 * Math.sin(t * 1.9 + i * 1.7),
			icon: live * Math.sin(t * 2.6 + i * 2.1),
		};
	};
</script>

<MainContainer>
	<PickleLogo x={layout.width*.5} y={layout.height*.16} width={Math.min(layout.width*.6,650)}/>
	{#each panels as panel, i}
		{@const cx = stacked ? layout.width * 0.5 : layout.width * (0.23 + i * 0.27)}
		{@const cy = stacked ? layout.height * (0.36 + i * 0.21) : layout.height * 0.53}
		{@const pose = cardPose(i)}
		<Container x={cx} y={cy + pose.dy} rotation={pose.rotation} alpha={pose.alpha}>
			<Sprite key="v8MenuFrame" anchor={0.5} width={cardW} height={cardH} />
			{#if i===2}
				<!-- the MAX plaque (both cooks holding the sign) with the cap set on
				     it; bare red type here read as an unfinished card (review 10-17) -->
				{@const pw = stacked ? cardW * 0.4 : cardW * 0.9}
				{@const px = stacked ? -cardW * 0.27 : 0}
				{@const py = stacked ? 0 : -cardH * 0.14}
				<Container x={px} y={py}>
					<MaxPlaque width={pw} height={pw * 0.5625}>
						<Text text={`${config.betModes.base.max_win.toLocaleString("en-US")}×`} anchor={0.5} y={pw * 0.5625 * 0.04} style={{fontFamily:GAME_FONT,fontSize:pw*.105,fill:0xc84a36,stroke:{color:0x20231d,width:pw*.012,join:'round'}}}/>
					</MaxPlaque>
				</Container>
			{:else}<Sprite key={panel.key} anchor={0.5} x={stacked ? -cardW * 0.27 : 0} y={(stacked ? 0 : -cardH * 0.12) - cardH * 0.025 * pose.icon}
				rotation={0.06 * pose.icon * (i === 1 ? 1.6 : 0.6)} scale={1}
				width={(stacked ? cardW * 0.32 : cardW * 0.57) * (1 + 0.03 * Math.max(0, pose.icon))} height={(stacked ? cardW * 0.32 : cardW * 0.57) * (1 + 0.03 * Math.max(0, pose.icon))} />{/if}
			{@const textW = cardW * (stacked ? 0.43 : 0.76)}
			{@const bodyY = stacked ? -cardH * 0.1 : cardH * 0.175}
			{@const size = bodySize(panel.body, cardW * (stacked ? 0.032 : 0.046), textW, (stacked ? cardH * 0.33 : cardH * 0.33) - bodyY)}
			<Text text={panel.title} anchor={0.5} x={stacked ? cardW * 0.175 : 0} y={stacked ? -cardH * 0.24 : cardH * 0.11}
				style={{ fontFamily: GAME_FONT, fontSize: titleSize(panel.title, cardW * (stacked ? 0.042 : 0.065), textW), fill: 0x20231d }} />
			<Text text={lines(panel.body, size, textW)} anchor={{ x: 0.5, y: 0 }} x={stacked ? cardW * 0.175 : 0} y={bodyY}
				style={{ fontFamily: GAME_FONT, fontSize: size, lineHeight: size * 1.18, fill: 0x20231d, align: 'center', wordWrap: true, breakWords, wordWrapWidth: textW }} />
		</Container>
	{/each}
</MainContainer>
