<script lang="ts">
	/**
	 * Figures and short words in the game's pixel face (game/pixelText.ts): a solid colour over a hard shadow, every letter
	 * on the board's dots. The capitals stand centred on `y`. Scripts the face has no letters for fall back to the game's
	 * text face at the same size.
	 */
	import { getContextParent } from 'pixi-svelte';
	import { PixelLine, type PixelLineStyle } from '../game/pixelText';

	type Props = PixelLineStyle & { text: string | number; x?: number; y?: number; alpha?: number };
	const props: Props = $props();

	const line = new PixelLine();
	getContextParent().addToParent(line);
	$effect.pre(() => {
		line.set(String(props.text), props.x ?? 0, props.y ?? 0, props);
		line.alpha = props.alpha ?? 1;
	});
</script>
