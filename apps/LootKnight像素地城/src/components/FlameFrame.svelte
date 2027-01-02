<script lang="ts">
	import { Graphics } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';

	import { drawRunningLight } from '../game/runningLight';

	/** The warning frame with the running lights (game/runningLight.ts) round `rect`, in the parent's units; `t` in seconds. */
	type Props = { rect: { x: number; y: number; width: number; height: number }; t: number; alpha?: number; thick?: number; dot?: number };
	const props: Props = $props();
	const frame = new Graphics();
	frame.zIndex = 30;
	getContextParent().addToParent(frame);
	$effect(() => drawRunningLight(frame, props.rect, props.t, props.alpha ?? 1, { thick: props.thick, dot: props.dot }));
</script>
