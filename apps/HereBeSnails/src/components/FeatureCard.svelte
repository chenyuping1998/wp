<script lang="ts" module>
	import type { FeatureKey } from '../game/typesBookEvent';

	export type EmitterEventFeatureCard =
		| { type: 'featureCardShow'; feature: FeatureKey; spins: number; mult: number; perKill: number }
		/** resolves on a tap, or after `ms` */
		| { type: 'featureCardWait'; ms: number }
		| { type: 'featureCardHide' };
</script>

<script lang="ts">
	import { Container, Text } from 'pixi-svelte';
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
	import { CONTOUR, VERMILION_DEEP } from '../game/palette';
	import { say } from '../game/say';
	import FeatureSketch, { type SketchKind } from './FeatureSketch.svelte';
	import InkCountdown from './InkCountdown.svelte';
	import InkText from './InkText.svelte';
	import PagePanel from './PagePanel.svelte';
	import PressToContinue from './PressToContinue.svelte';

	/**
	 * What has been won, before it starts: its name, how many spins, what it starts with, and the three rules that are
	 * different, each as a small scene with a line under it. It goes on by itself; the line at its foot shows when.
	 */
	const context = getContext();
	/** a tap counts from here on: the first one is often the end of a double tap */
	const TAP_AFTER_MS = 600;
	const RULES: Record<FeatureKey, readonly SketchKind[]> = { season: ['wounds', 'heads', 'more'], gold: ['whole', 'double', 'kept'] };

	type Card = { feature: FeatureKey; spins: number; mult: number; perKill: number };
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
	const LINES = $derived(card ? ([1, 2, 3] as const).map((n) => canvasLine(say(`feature.${card!.feature}.${n}`, { n: card!.perKill }))) : []);
	const art = $derived(card?.feature === 'gold' ? HUD_ART.introGilt : HUD_ART.introHeadcount);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const plan = $derived(planRules(canvas, art, LINES));
	const press = $derived.by(() => {
		const { press: at } = fullPage(canvas);
		return plan.sheets.beside ? { ...at, x: canvas.width / 2 } : at;
	});
	const rtl = $derived(stateUrlDerived.lang() === 'ar');
	const pop = (t: number, at: number) => keyframes(t, [[at, 0], [at + 0.2, 1.12], [at + 0.34, 1]]);
</script>

{#snippet rules(t: number, width: number, height: number, from: number)}
	{@const { way, scene, font, room } = plan}
	{@const side = rtl ? -1 : 1}
	{#each RULES[card!.feature] as kind, i (kind)}
		{@const style = fitLines(LINES[i], { ...room, size: font })}
		{@const sketch = { kind, t: t - from - 0.16 * i, size: scene, mult: card!.mult, perKill: card!.perKill }}
		{#if way === 'columns'}
			<Container x={(side * (i - 1) * width) / 3} scale={Math.max(0.001, pop(t, from + 0.16 * i))}>
				<Container y={-height * 0.5 + scene * 0.54}>
					<FeatureSketch {...sketch} />
				</Container>
				<Text text={LINES[i]} anchor={{ x: 0.5, y: 0 }} y={-height * 0.5 + scene * 1.12} style={{ ...style, fill: CONTOUR }} />
			</Container>
		{:else}
			<!-- the scene stands where the line begins to be read -->
			<Container y={((i - 1) * height) / 3} scale={Math.max(0.001, pop(t, from + 0.16 * i))}>
				<Container x={side * (scene * SCENE_WIDE - width) * 0.5}>
					<FeatureSketch {...sketch} />
				</Container>
				<Text text={LINES[i]} anchor={{ x: rtl ? 1 : 0, y: 0.5 }} x={side * (width * 0.5 - room.width)} style={{ ...style, align: rtl ? 'right' : 'left', fill: CONTOUR }} />
			</Container>
		{/if}
	{/each}
{/snippet}

{#if card}
	<PagePanel {art} plan={plan.sheets} cue={{ kind: 'trigger', seq: 1 }}>
		{#snippet children({ t, width, height, k, alone })}
			{@const low = alone && isLow(height, k)}
			<!-- alone: the name, the two numbers, the three scenes; with a second sheet the numbers have the room, and on a small one a
			     line each: "10 spins" is twice as long in some languages -->
			{@const small = !!(plan.sheets.beside || plan.sheets.split)}
			{@const line = small ? { x: 0, y: -0.09, size: 0.19, width: 0.92 } : { x: -0.17, y: low ? -0.275 : alone ? -0.2 : 0.06, size: low ? 0.13 : alone ? 0.16 : 0.24, width: 0.5 }}
			{@const mult = small ? { x: 0, y: 0.16, size: 0.3 } : { x: 0.28, y: line.y, size: low ? 0.17 : alone ? 0.21 : 0.34 }}
			<InkText text={title} y={height * (low ? -0.42 : alone ? -0.39 : small ? -0.35 : -0.33)} fontSize={height * (low ? 0.14 : alone ? 0.17 : small ? 0.22 : 0.24)} maxWidth={width * 0.9} fill={VERMILION_DEEP} fontFamily={headingFont(title, true)} fontWeight={HEADING_FONT_WEIGHT} />
			<Container x={width * line.x} y={height * line.y} scale={pop(t, 0.5) * (1 + 0.015 * Math.sin(t * 3.1))}>
				<InkText text={canvasLine(say(card!.feature === 'gold' ? 'ui.pages' : 'ui.spins', { n: card!.spins }))} fontSize={height * line.size} maxWidth={width * line.width} />
			</Container>
			<Container x={width * mult.x} y={height * mult.y} scale={pop(t, 0.75) * (1 + 0.03 * Math.sin(t * 3.1 + 1))}>
				<InkText text={`×${card!.mult}`} fontSize={height * mult.size} maxWidth={width * 0.36} fill={VERMILION_DEEP} />
			</Container>
			<Container y={height * (low ? 0.105 : 0.165)}>
				{#if alone}
					{@render rules(t, width * RULES_WIDE, rulesHeight(height, k), 0.95)}
				{/if}
			</Container>
			<InkCountdown left={stays ? stays - gone : null} of={stays} width={width * 0.62} size={Math.max(height * (alone ? 0.07 : 0.11), 9.5 / k)} y={height * (low ? 0.455 : alone ? 0.44 : small ? 0.41 : 0.37)} />
		{/snippet}
		{#snippet below({ t, width, height })}
			{@render rules(t, width, height, 0.95)}
		{/snippet}
	</PagePanel>
	{#if goOn}
		<PressToContinue tone="light" at={press} onpress={() => goOn?.()} />
	{/if}
{/if}
