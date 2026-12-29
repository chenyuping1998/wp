<script lang="ts">
	import { Container, Rectangle } from 'pixi-svelte';

	import { CONTOUR, ACTION } from '../game/palette';
	import InkText from './InkText.svelte';

	/** How long a card still stays by itself: a line of ink that runs dry, and the seconds. (0, 0) is the middle of the line. */
	const props: { /** seconds left; null: it has not begun */ left: number | null; of: number; width: number; size: number; y?: number } = $props();
	const share = $derived(props.left === null ? 1 : Math.min(1, Math.max(0, props.left / Math.max(0.01, props.of))));
	const thick = $derived(props.size * 0.2);
</script>

<Container y={props.y ?? 0}>
	<Rectangle x={-props.width / 2} y={-thick / 2} width={props.width} height={thick} backgroundColor={CONTOUR} alpha={0.18} />
	<Rectangle x={-props.width / 2} y={-thick / 2} width={props.width * share} height={thick} backgroundColor={ACTION} />
	<Container>
		{#if props.left !== null}
			<InkText x={props.width / 2 + props.size * 0.75} text={Math.max(1, Math.ceil(props.left))} fontSize={props.size} edgeWidth={0} />
		{/if}
	</Container>
</Container>
