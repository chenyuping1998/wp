<script lang="ts" module>
	import type { FeatureKey } from '../game/typesBookEvent';

	export type EmitterEventFeatureCard =
		/** `open`: how many reels are up when it begins */
		| { type: 'featureCardShow'; feature: FeatureKey; spins: number; open: number }
		/** resolves on a tap, or after `ms` */
		| { type: 'featureCardWait'; ms: number }
		| { type: 'featureCardHide' };
</script>

<script lang="ts">
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { stateBet, stateUrlDerived } from 'state-shared';

	import { keyframes } from '../game/animate';
	import { HUD_ART } from '../game/artMetrics';
	import { modeOfFeature } from '../game/betModeMeta';
	import { isLow, planRules, rulesHeight, RULES_WIDE, SCENE_WIDE } from '../game/cardRules';
	import { getContext } from '../game/context';
	import { HEADING_FONT_WEIGHT, headingFont } from '../game/fonts';
	import { fullPage } from '../game/fullPage';
	import { fitLines } from '../game/fitText';
	import { canvasLine } from '../game/i18nText';
	import { CONTOUR, ACTION_DEEP } from '../game/palette';
	import { say } from '../game/say';
	import { twoLines } from '../game/twoLines';
	import InkCountdown from './InkCountdown.svelte';
	import InkText from './InkText.svelte';
	import PagePanel from './PagePanel.svelte';
	import PressToContinue from './PressToContinue.svelte';

	/**
	 * What has been won, before it starts: its name, how many spins, and the three rules that are different, each as a small
	 * picture with a line under it. It goes on by itself; the line at its foot shows when.
	 */
	const context = getContext();
	/** a tap counts from here on: the first one is often the end of a double tap */
	const TAP_AFTER_MS = 600;
	const RULES = [1, 2, 3] as const;

	type Card = { feature: FeatureKey; spins: number; open: number };
	let card = $state<Card | null>(null);
	let goOn = $state<(() => void) | null>(null);
	/** seconds the card has, and how many are gone */
	let stays = $state(0);
	let gone = $state(0);

	context.eventEmitter.subscribeOnMount({
		featureCardShow: ({ type: _type, ...rest }) => {
			card = rest;
			stays = 0;
			gone = 0;
		},
		featureCardWait: ({ ms }) =>
			new Promise<void>((resolve) => {
				const start = performance.now();
				stays = ms / 1000;
				let raf = requestAnimationFrame(function tick(now) {
					gone = Math.max(0, now - start) / 1000;
					raf = requestAnimationFrame(tick);
				});
				const done = () => {
					clearTimeout(timer);
					clearTimeout(open);
					cancelAnimationFrame(raf);
					goOn = null;
					resolve();
				};
				const timer = setTimeout(done, ms);
				const open = setTimeout(() => (goOn = done), Math.min(TAP_AFTER_MS, ms));
			}),
		featureCardHide: () => (card = null),
	});

	const title = $derived(card ? canvasLine(say(`mode.${modeOfFeature(card.feature, stateBet.activeBetModeKey)}`)) : '');
	const lead = $derived(card ? canvasLine(say(`feature.${card.feature}.lead`)) : '');
	const LINES = $derived(card ? RULES.map((n) => canvasLine(say(`feature.${card!.feature}.${n}`))) : []);
	const art = $derived(card?.feature === 'big' ? HUD_ART.introBig : HUD_ART.introHold);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const plan = $derived(planRules(canvas, art, LINES));
	const press = $derived.by(() => {
		const { press: at } = fullPage(canvas);
		return plan.sheets.beside ? { ...at, x: canvas.width / 2 } : at;
	});
	const rtl = $derived(stateUrlDerived.lang() === 'ar');
	/** what stands over a line of Devanagari reaches higher than a capital: on a low sheet it would touch the name over it. A share of the sheet's height */
	const hangs = $derived(stateUrlDerived.lang() === 'hi' ? 0.022 : 0);
	const pop = (t: number, at: number) => keyframes(t, [[at, 0], [at + 0.2, 1.12], [at + 0.34, 1]]);
</script>

{#snippet rules(t: number, width: number, height: number, from: number)}
	{@const { way, scene, font, room } = plan}
	{@const side = rtl ? -1 : 1}
	{#each RULES as n, i (n)}
		{@const { text, style } = fitLines(LINES[i], { ...room, size: font })}
		{#if way === 'columns'}
			<Container x={(side * (i - 1) * width) / 3} scale={Math.max(0.001, pop(t, from + 0.16 * i))}>
				<Container y={-height * 0.5 + scene * 0.54}>
					<Sprite key={`lkRule_${card!.feature}_${n}`} anchor={0.5} width={scene * SCENE_WIDE} height={scene} />
				</Container>
				<Text {text} anchor={{ x: 0.5, y: 0 }} y={-height * 0.5 + scene * 1.12} style={{ ...style, fill: CONTOUR }} />
			</Container>
		{:else}
			<!-- the scene stands where the line begins to be read -->
			<Container y={((i - 1) * height) / 3} scale={Math.max(0.001, pop(t, from + 0.16 * i))}>
				<Container x={side * (scene * SCENE_WIDE - width) * 0.5}>
					<Sprite key={`lkRule_${card!.feature}_${n}`} anchor={0.5} width={scene * SCENE_WIDE} height={scene} />
				</Container>
				<Text {text} anchor={{ x: rtl ? 1 : 0, y: 0.5 }} x={side * (width * 0.5 - room.width)} style={{ ...style, align: rtl ? 'right' : 'left', fill: CONTOUR }} />
			</Container>
		{/if}
	{/each}
{/snippet}

{#if card}
	<PagePanel {art} head={lead} plan={plan.sheets} cue={{ kind: 'trigger', seq: 1 }}>
		{#snippet children({ t, width, height, k, alone })}
			{@const low = alone && isLow(height, k)}
			{@const small = !!(plan.sheets.beside || plan.sheets.split)}
			<!-- a long name on a small sheet stands on two lines: on one it would be smaller than the line over it -->
			{@const folded = small && title.length > 13}
			<InkText text={folded ? twoLines(title).join('\n') : title} y={height * (low ? -0.42 : alone ? -0.4 : folded ? -0.24 : small ? -0.3 : -0.31)} fontSize={height * (low ? 0.125 : alone ? 0.155 : folded ? 0.15 : small ? 0.2 : 0.22)} maxWidth={width * 0.9} fill={ACTION_DEEP} edgeWidth={0} fontFamily={headingFont(title, true)} fontWeight={HEADING_FONT_WEIGHT} />
			<Container y={height * (low ? -0.3 + hangs : alone ? -0.235 : folded ? 0.13 : 0.02)} scale={pop(t, 0.5) * (1 + 0.015 * Math.sin(t * 3.1))}>
				<InkText text={canvasLine(say('ui.spins', { n: card!.spins }))} fontSize={height * (low ? 0.115 : alone ? 0.15 : folded ? 0.19 : 0.23)} maxWidth={width * 0.9} edgeWidth={0} />
			</Container>
			<Container y={height * (low ? 0.09 : 0.125)}>
				{#if alone}
					{@render rules(t, width * RULES_WIDE, rulesHeight(height, k), 0.95)}
				{/if}
			</Container>
			<InkCountdown left={stays ? stays - gone : null} of={stays} width={width * 0.62} size={Math.max(height * (alone ? 0.07 : 0.11), (low ? 9.5 : 12) / k)} y={height * (low ? 0.455 : alone ? 0.44 : small ? 0.41 : 0.37)} />
		{/snippet}
		{#snippet below({ t, width, height })}
			{@render rules(t, width, height, 0.95)}
		{/snippet}
	</PagePanel>
	{#if goOn}
		<PressToContinue at={press} onpress={() => goOn?.()} />
	{/if}
{/if}
