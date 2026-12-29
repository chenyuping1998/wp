<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { overshoot } from '../game/animate';
	import { HUD_ART } from '../game/artMetrics';
	import { featureShow } from '../game/featureShow.svelte';
	import { canvasLine } from '../game/i18nText';
	import type { Rect } from '../game/pageLayout';
	import { say } from '../game/say';
	import { sinceChange } from '../game/since.svelte';
	import InkText from './InkText.svelte';

	/** Which spin is on the table, out of how many. */
	const props: { box: Rect } = $props();
	const art = HUD_ART.freeSpins;
	const field = $derived({ y: props.box.height * (art.fieldCy - 0.5), height: props.box.height * art.fieldH, width: props.box.width * art.fieldW });
	/** a small plate has no room for its title: the count says it */
	const titled = $derived(field.height >= 34);

	const POP = 0.22;
	const counted = sinceChange(
		() => `${featureShow.spin}/${featureShow.spins}`,
		() => POP,
	);
	const land = overshoot(2);
	const pop = $derived(counted() === Infinity ? 1 : 1.28 - 0.28 * land(counted() / POP));
</script>

<Container x={props.box.x + props.box.width / 2} y={props.box.y + props.box.height / 2}>
	<Sprite key={art.key} anchor={0.5} width={props.box.width} height={props.box.height} />
	<Container>
		{#if titled}
			<InkText y={field.y - field.height * 0.28} text={canvasLine(say('ui.spin'))} fontSize={field.height * 0.32} maxWidth={field.width * 0.9} edgeWidth={0} />
		{/if}
	</Container>
	<Container y={field.y + (titled ? field.height * 0.17 : 0)} scale={pop}>
		<InkText text={featureShow.spin > 0 ? `${featureShow.spin} / ${featureShow.spins}` : `${featureShow.spins}`} fontSize={field.height * (titled ? 0.54 : 0.86)} maxWidth={field.width * 0.92} edgeWidth={0} />
	</Container>
</Container>
