<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import SketchBeast, { type SketchStep } from './SketchBeast.svelte';

	/** A beast that has fallen, crossed out with one stroke: what HEAD COUNT counts. `s` is the size of the scene it stands in;
	 *  `v`: how far its steps have come, `struck` how much of the stroke is there, 0 to 1. */
	const props: { s: number; v?: number; steps?: readonly SketchStep[]; struck?: number } = $props();
	const LYING: readonly SketchStep[] = [{ from: 0, clip: 'ko', look: 'worn' }];
</script>

<SketchBeast who="cat" size={props.s * 0.62} v={props.v ?? 1} steps={props.steps ?? LYING} />
<Container x={props.s * 0.36} y={-props.s * 0.16} rotation={-0.18} scale={{ x: props.struck ?? 1, y: 1 }}>
	<Sprite key="maStroke" anchor={{ x: 1, y: 0.5 }} width={props.s * 0.74} height={props.s * 0.14} />
</Container>
