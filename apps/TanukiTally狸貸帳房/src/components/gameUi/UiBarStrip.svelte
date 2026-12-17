<script lang="ts">
	// The shared bar's strip, grey interim: a flat rounded strip in place of the
	// sliced plate art (the shared bar is only drawn in a bare replay; the game's
	// own bar is ui/MummyBar.svelte).
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	const props: { assetKey: string; x: number; y: number; width: number; height: number; slice: number } = $props();
</script>

<Graphics
	x={props.x}
	y={props.y}
	draw={(g: PixiGraphics) => {
		g.clear();
		g.roundRect(0, 0, props.width, props.height, Math.min(18, props.height / 2));
		g.fill({ color: 0x4a4a4a });
		g.roundRect(0, 0, props.width, props.height, Math.min(18, props.height / 2));
		g.stroke({ width: 3, color: 0x262626 });
	}}
/>
