<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { CanvasSource, Sprite, Texture } from 'pixi.js';
	import { Graphics, getContextParent } from 'pixi-svelte';
	import { cutBurn, paintBurn, type Burn } from '../game/filmBurn';

	/**
	 * One use of a burn (game/filmBurn.ts). `part="hole"` is the mask of the container it sits in: the new picture shows
	 * where it has burnt through, or with `outside` the old one where it has not. `part="edge"` is the fire itself and goes
	 * over both. `u` 0..1; at 1 (or without a burn) the mask lets everything through and the fire is out.
	 */
	type Props = { burn: Burn | null; u: number; part: 'hole' | 'edge'; outside?: boolean; seconds?: number; width: number; height: number };
	const props: Props = $props();

	// the fire is painted dot by dot into a small canvas and shown `dot` times its size
	const fire = new Sprite(Texture.EMPTY);
	fire.visible = false;
	let paper: CanvasRenderingContext2D | null = null;
	let made: Burn | null = null;
	const drop = () => {
		const old = fire.destroyed || fire.texture === Texture.EMPTY ? null : fire.texture;
		if (!old) return;
		fire.texture = Texture.EMPTY;
		old.destroy(true);
	};
	if (untrack(() => props.part) === 'edge') {
		onMount(() => drop);
		getContextParent().addToParent(fire);
	}
	$effect(() => {
		const { burn, part, u, seconds = 0.7 } = props;
		if (part !== 'edge') return;
		fire.visible = !!burn && u > 0 && u < 1;
		if (!burn || !fire.visible) return;
		if (burn !== made) {
			drop();
			made = burn;
			const canvas = document.createElement('canvas');
			canvas.width = burn.w;
			canvas.height = burn.h;
			paper = canvas.getContext('2d', { willReadFrequently: true });
			fire.texture = new Texture({ source: new CanvasSource({ resource: canvas, scaleMode: 'nearest' }) });
			fire.scale.set(burn.dot);
		}
		paintBurn(burn, u, seconds);
		paper?.putImageData(burn.image, 0, 0);
		fire.texture.source.update();
	});
</script>

{#if props.part === 'hole'}
	<Graphics
		isMask
		draw={(g) => {
			const { burn, u, outside = false } = props;
			// nothing of the old picture is left at the end, nothing of the new one is there before
			if (!burn || u < 0 || u >= 1) g.rect(0, 0, !burn || u < 0 === outside ? props.width : 0.01, props.height).fill(0xffffff);
			else cutBurn(g, burn, u, outside);
		}}
	/>
{/if}
