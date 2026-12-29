<script lang="ts">
	import { Rectangle, Texture } from 'pixi.js';
	import { BaseSprite, Container, getContextApp, Sprite } from 'pixi-svelte';

	import { easeInOut } from '../game/animate';
	import { LADDER_ART } from '../game/artMetrics';
	import { featureShow } from '../game/featureShow.svelte';
	import { canvasLine } from '../game/i18nText';
	import type { Rect } from '../game/marginLayout';
	import { CONTOUR, VERMILION_DEEP } from '../game/palette';
	import { say } from '../game/say';
	import { seconds } from '../game/showClock';
	import { GILT } from '../game/showTiming';
	import { sinceChange } from '../game/since.svelte';
	import InkText from './InkText.svelte';

	/**
	 * How far the multiplier can still climb in GILT TRIP: one rung for every page, each twice the one under it. The strip of
	 * leaf lies on the rung in force; what the pages that are left cannot reach any more is faded. Where rungs would be too
	 * small to read there is one strip with the next page's multiplier.
	 */
	const props: { ladder: Rect | null; strip: Rect | null } = $props();
	const app = getContextApp();

	const rungs = $derived(Math.min(LADDER_ART.rungs, Math.max(1, featureShow.spins)));
	const stepOf = (mult: number) => Math.round(Math.log2(mult / featureShow.start));
	const now = $derived(stepOf(featureShow.mult));
	/** the page that is open may still win and double it for the next one: the last page has no next one */
	const reach = $derived(now + Math.max(0, featureShow.spins - Math.max(1, featureShow.spin)));

	const turned = sinceChange(
		() => featureShow.change.seq,
		() => seconds(GILT.double),
	);
	/** the strip slides up with the plate */
	const at = $derived(featureShow.change.kind === 'double' && turned() < Infinity ? now - 1 + easeInOut(Math.min(1, turned() / seconds(GILT.double))) : now);

	/** the picture has twelve rungs: the ones there is no page for are cut out at the seam */
	const cut = $derived((LADDER_ART.rungs - rungs) * LADDER_ART.step);
	const parts = $derived.by(() => {
		const whole = (app.stateApp.loadedAssets as Record<string, Texture | undefined> | undefined)?.[LADDER_ART.key];
		if (!whole) return null;
		const slice = (from: number, height: number) => new Texture({ source: whole.source, frame: new Rectangle(whole.frame.x, whole.frame.y + from, LADDER_ART.w, height) });
		const { seam, h } = LADDER_ART;
		return [slice(0, seam), slice(seam + cut, h - seam - cut)] as const;
	});
	const k = $derived(props.ladder ? Math.min(props.ladder.width / LADDER_ART.w, props.ladder.height / (LADDER_ART.h - cut)) : 1);
	/** middle of a rung, counted from the lowest, from the top of the picture */
	const rungY = (i: number) => (LADDER_ART.first + (rungs - 1 - i) * LADDER_ART.step) * k;
	const width = $derived((LADDER_ART.x1 - LADDER_ART.x0) * k);
	const height = $derived(LADDER_ART.rung * k);

	const next = $derived((featureShow.mult * 2).toLocaleString('en-US'));
	const last = $derived(featureShow.spin >= featureShow.spins);
	/** too low for a line of words: an arrow and the number */
	const terse = $derived(!!props.strip && props.strip.height < 26);
</script>

<Container>
	{#if props.ladder && parts}
		<Container x={props.ladder.x + props.ladder.width / 2} y={props.ladder.y}>
			<BaseSprite texture={parts[0]} anchor={{ x: 0.5, y: 0 }} width={LADDER_ART.w * k} height={LADDER_ART.seam * k} />
			<BaseSprite texture={parts[1]} anchor={{ x: 0.5, y: 0 }} y={LADDER_ART.seam * k} width={LADDER_ART.w * k} height={(LADDER_ART.h - LADDER_ART.seam - cut) * k} />
			<Sprite key="maGiltStrip" anchor={0.5} y={rungY(at)} {width} height={height * 1.06} />
			{#each { length: rungs } as _, i (i)}
				<InkText
					y={rungY(i)}
					text={`×${(featureShow.start * 2 ** i).toLocaleString('en-US')}`}
					fontSize={height * (i === now ? 0.8 : 0.64)}
					maxWidth={width * 0.77}
					alpha={i > reach ? 0.22 : i < now ? 0.45 : 1}
					fill={i === now ? VERMILION_DEEP : CONTOUR}
				/>
			{/each}
		</Container>
	{:else if props.strip && !last}
		{@const { width: w, height: h } = props.strip}
		<Container x={props.strip.x + w / 2} y={props.strip.y + h / 2}>
			<Sprite key="maGiltStrip" anchor={0.5} width={w} height={h} />
			<Container>
				{#if terse}
					<Sprite key="maRewardArrow" anchor={0.5} x={-w * 0.3} width={h * 1.1} height={(h * 1.1 * 90) / 160} />
				{/if}
			</Container>
			<InkText x={terse ? w * 0.12 : 0} text={terse ? `×${next}` : canvasLine(say('ui.nextPage', { n: next }))} fontSize={h * (terse ? 0.78 : 0.56)} maxWidth={w * (terse ? 0.6 : 0.77)} />
		</Container>
	{/if}
</Container>
