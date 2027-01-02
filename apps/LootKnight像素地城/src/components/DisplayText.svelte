<script lang="ts">
	/** A line in the game's display face (game/displayText.ts): metal letters on the board's dots, centred on `y`. */
	import { getContextParent } from 'pixi-svelte';
	import { DisplayLine, type DisplayLineStyle } from '../game/displayText';

	type Props = DisplayLineStyle & { text: string | number; x?: number; y?: number; alpha?: number };
	const props: Props = $props();

	const line = new DisplayLine();
	getContextParent().addToParent(line);
	$effect.pre(() => {
		line.set(String(props.text), props.x ?? 0, props.y ?? 0, props);
		line.alpha = props.alpha ?? 1;
	});
</script>
