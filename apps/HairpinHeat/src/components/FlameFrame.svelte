<script lang="ts">
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { createFlameFrame } from '../game/flameFrame';

	/** The kerb warning frame (game/flameFrame.ts: red-and-white kerb + sparks) round `rect`, in the parent's units. */
	type Props = { rect: { x: number; y: number; width: number; height: number }; t: number; alpha?: number; strength?: number; zIndex?: number };
	const props: Props = $props();
	const app = getContextApp();
	const frame = createFlameFrame((app.stateApp.loadedAssets ?? {}) as Record<string, unknown>);
	frame.view.zIndex = props.zIndex ?? 30;
	getContextParent().addToParent(frame.view);
	$effect(() => frame.draw(props.rect, props.t, props.alpha ?? 1, props.strength ?? 1));
</script>
