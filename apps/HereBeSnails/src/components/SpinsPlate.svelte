<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { overshoot } from '../game/animate';
	import { HUD_ART } from '../game/artMetrics';
	import { featureShow } from '../game/featureShow.svelte';
	import { canvasLine } from '../game/i18nText';
	import type { Rect } from '../game/marginLayout';
	import { VERMILION_DEEP } from '../game/palette';
	import { say } from '../game/say';
	import { sinceChange } from '../game/since.svelte';
	import InkText from './InkText.svelte';

	/** Which spin (or page) is on the table, out of how many. More of them are written on it with a "+3" that stays a moment. */
	const props: { box: Rect; gilt: boolean; /** where the tag for more of them hangs: under the plate, or over it when beasts stand below */ tag: 'under' | 'over' } = $props();
	const art = HUD_ART.freeSpins;
	const tagArt = HUD_ART.spins;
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
	const chip = $derived(props.box.height * 1.2);
	const chipH = $derived((chip * tagArt.h) / tagArt.w);
</script>

<Container x={props.box.x + props.box.width / 2} y={props.box.y + props.box.height / 2}>
	<Sprite key={art.key} anchor={0.5} width={props.box.width} height={props.box.height} />
	<Container>
		{#if titled}
			<InkText y={field.y - field.height * 0.28} text={canvasLine(say(props.gilt ? 'ui.page' : 'ui.spin'))} fontSize={field.height * 0.32} maxWidth={field.width * 0.9} />
		{/if}
	</Container>
	<Container y={field.y + (titled ? field.height * 0.17 : 0)} scale={pop}>
		<InkText
			text={featureShow.spin > 0 ? `${featureShow.spin} / ${featureShow.spins}` : `${featureShow.spins}`}
			fontSize={field.height * (titled ? 0.54 : 0.86)}
			maxWidth={field.width * 0.92}
			fill={featureShow.added ? VERMILION_DEEP : undefined}
		/>
	</Container>
	<Container>
		{#if featureShow.added}
			<Container x={props.box.width / 2 - chip * 0.5} y={props.tag === 'under' ? props.box.height * 0.5 + chipH * 0.4 : -props.box.height * 0.42} rotation={0.05} scale={pop}>
				<Sprite key="maRewardSpins" anchor={0.5} width={chip} height={chipH} />
				<InkText y={chipH * (tagArt.fieldCy - 0.5)} text={`+${featureShow.added}`} fontSize={chipH * 0.4} maxWidth={chip * tagArt.fieldW} />
			</Container>
		{/if}
	</Container>
</Container>
