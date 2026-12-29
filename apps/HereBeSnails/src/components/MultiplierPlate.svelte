<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { keyframes, overshoot } from '../game/animate';
	import { HUD_ART } from '../game/artMetrics';
	import { featureShow } from '../game/featureShow.svelte';
	import type { Rect } from '../game/marginLayout';
	import { VERMILION_DEEP } from '../game/palette';
	import { seconds } from '../game/showClock';
	import { GILT, MULT, STAMP_AT, TURN_AT } from '../game/showTiming';
	import { sinceChange } from '../game/since.svelte';
	import InkText from './InkText.svelte';

	/**
	 * The multiplier. HEAD COUNT prints "+1" on it and the number grows under the print; GILT TRIP turns the plate over to the
	 * next page's number, or lights it when the page has won nothing: it is never set back.
	 */
	const props: { box: Rect; gilt: boolean } = $props();
	const art = $derived(props.gilt ? HUD_ART.gilt : HUD_ART.headcount);
	const field = $derived({ y: props.box.height * (art.fieldCy - 0.5), height: props.box.height * art.fieldH, width: props.box.width * art.fieldW });

	/** the print stays on the plate for a while after the beat is over */
	const PRINT_STAYS = 0.75;
	const change = $derived(featureShow.change);
	const beat = $derived(seconds(change.kind === 'stamp' ? MULT.stamp : GILT.double));
	const since = sinceChange(
		() => featureShow.change.seq,
		() => beat + PRINT_STAYS,
	);
	const nodded = sinceChange(
		() => featureShow.nods,
		() => seconds(MULT.pulse),
	);
	/** 0 to 1 over the beat; 1 when nothing is going on */
	const u = $derived(Math.min(1, since() / beat));
	const land = overshoot(2.2);
	/** the number that is on it right now: the old one until the print is down or the plate has turned */
	const number = $derived(change.kind === 'double' && u < TURN_AT ? change.from : featureShow.mult);

	const nod = $derived(nodded() === Infinity ? 0 : Math.sin(Math.PI * Math.min(1, nodded() / seconds(MULT.pulse))));
	/** the plate itself grows by no more than this: on a phone it reaches to the edge of the page. The number does the rest */
	const GROWS = 0.04;
	const scale = $derived.by(() => {
		const k = 1 + GROWS * nod;
		if (u >= 1) return { x: k, y: k };
		if (change.kind === 'stamp') {
			const s = u < STAMP_AT ? 1 - 0.05 * (u / STAMP_AT) : 0.86 + 0.14 * land((u - STAMP_AT) / (1 - STAMP_AT));
			return { x: s * k, y: s * k };
		}
		if (change.kind === 'double') return { x: 1 + GROWS * Math.sin(Math.PI * u), y: keyframes(u, [[0, 1], [TURN_AT, 0.04], [0.72, 1.18], [1, 1]]) };
		const s = k + GROWS * Math.sin(Math.PI * u);
		return { x: s, y: s };
	});
	const lit = $derived.by(() => {
		if (nodded() < Infinity) return 0.8;
		if (since() === Infinity) return 0;
		return change.kind === 'kept' ? Math.sin(Math.PI * u) : change.kind === 'double' && u < TURN_AT ? 0 : 1 - Math.min(1, Math.max(0, since() - beat) / PRINT_STAYS);
	});

	const print = $derived.by(() => {
		const t = since();
		if (change.kind !== 'stamp' || t === Infinity) return null;
		const down = Math.min(1, u / STAMP_AT);
		const gone = Math.max(0, t - beat - PRINT_STAYS * 0.55) / (PRINT_STAYS * 0.45);
		return { scale: 2.3 - 1.3 * down ** 2.4, alpha: Math.min(1, down * 2.2) * (1 - gone), rotation: -0.16 + 0.3 * (1 - down) };
	});
	const size = $derived(props.box.height * 1.02);
</script>

<Container x={props.box.x + props.box.width / 2} y={props.box.y + props.box.height / 2}>
	<Container {scale}>
		<Sprite key={art.key} anchor={0.5} width={props.box.width} height={props.box.height} />
		<Sprite key={`${art.key}Lit`} anchor={0.5} width={props.box.width} height={props.box.height} alpha={lit} />
		<Container y={field.y} scale={1 + 0.16 * nod}>
			<InkText text={`×${number.toLocaleString('en-US')}`} fontSize={field.height * 0.92} maxWidth={field.width * 0.86} fill={VERMILION_DEEP} />
		</Container>
	</Container>
	<Container>
		{#if print}
			<!-- on the plate's end, clear of the number -->
			<Container x={props.box.width / 2 - size * 0.36} y={-props.box.height * 0.1} scale={print.scale} alpha={print.alpha} rotation={print.rotation}>
				<Sprite key="maHeadcountPrint" anchor={0.5} width={size} height={size} />
				<InkText text={`+${change.add}`} fontSize={size * 0.44} maxWidth={size * 0.62} />
			</Container>
		{/if}
	</Container>
</Container>
