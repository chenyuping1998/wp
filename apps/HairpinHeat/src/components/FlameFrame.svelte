<script lang="ts">
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { createFlameFrame, type FlameFrameVariant } from '../game/flameFrame';

	/** The kerb warning frame (game/flameFrame.ts: gold-and-cream kerb + sparks; `variant` 'chequer' = the 12-09 B2
	 *  SUPER-chance gold chequered kerb, fixed for the instance) round `rect`, in the parent's units. */
	type Props = {
		rect: { x: number; y: number; width: number; height: number };
		t: number;
		alpha?: number;
		strength?: number;
		zIndex?: number;
		variant?: FlameFrameVariant;
	};
	const props: Props = $props();
	const app = getContextApp();
	const frame = createFlameFrame((app.stateApp.loadedAssets ?? {}) as Record<string, unknown>, props.variant);
	frame.view.zIndex = props.zIndex ?? 30;
	getContextParent().addToParent(frame.view);
	$effect(() => frame.draw(props.rect, props.t, props.alpha ?? 1, props.strength ?? 1));
</script>
