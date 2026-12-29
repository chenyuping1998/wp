<script lang="ts" module>
	export type EmitterEventTransition = { type: 'doorsShut' } | { type: 'doorsOpen' };
</script>

<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { DOOR_ART } from '../game/artMetrics';
	import { getContext } from '../game/context';
	import { doors, openDoors, shutDoors } from '../game/doors.svelte';

	/** The doors themselves (game/doors.svelte.ts moves them). Half of the swan medallion is on each edge: shut, it is whole. */
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const scale = $derived(Math.max(canvas.height / DOOR_ART.h, canvas.width / 2 / DOOR_ART.w) * 1.01);
	const width = $derived(DOOR_ART.w * scale);
	const height = $derived(DOOR_ART.h * scale);
	/** open, a leaf stands just outside the screen */
	const slide = $derived((1 - doors.shut) * (canvas.width / 2 + width * 0.02));

	context.eventEmitter.subscribeOnMount({
		doorsShut: () => shutDoors(),
		doorsOpen: () => openDoors(),
	});
</script>

{#if doors.shut > 0}
	<Container zIndex={100}>
		<Sprite key="swDoorL" anchor={{ x: 1, y: 0.5 }} x={canvas.width / 2 - slide + 0.5} y={canvas.height / 2} {width} {height} />
		<Sprite key="swDoorR" anchor={{ x: 0, y: 0.5 }} x={canvas.width / 2 + slide - 0.5} y={canvas.height / 2} {width} {height} />
	</Container>
{/if}
