<script lang="ts">
	/**
	 * A hud_1206 plate (bet bar console, readout plates, popup frame, option tiles) drawn round a box without
	 * stretching its corners: pixi's NineSliceSprite with the four margins read from hud_1206/slices.json
	 * (components/NineSlice.svelte takes one width and one height for all four; the 12-06 art may need
	 * different ones, and the main thread swaps the art and the JSON together).
	 *
	 * `x/y/width/height` are the box in the parent's units; `k` is the texture -> parent scale the corners and
	 * bands are drawn at (MummyBar works it out from the texture's own size, so a re-sliced PNG of another size
	 * keeps its proportions).
	 */
	import { NineSliceSprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	type Props = {
		key: string;
		x: number;
		y: number;
		width: number;
		height: number;
		slice: { l: number; r: number; t: number; b: number };
		k: number;
		alpha?: number;
		tint?: number;
		visible?: boolean;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const node = new NineSliceSprite({ texture: Texture.EMPTY, leftWidth: 1, topHeight: 1, rightWidth: 1, bottomHeight: 1 });
	node.label = `hh-slice-${props.key}`;
	// (pixi-svelte destroys it on unmount)
	parent.addToParent(node);

	$effect(() => {
		const texture = app.stateApp.loadedAssets?.[props.key] as Texture | undefined;
		if (!texture) return;
		node.texture = texture;
		node.leftWidth = props.slice.l;
		node.rightWidth = props.slice.r;
		node.topHeight = props.slice.t;
		node.bottomHeight = props.slice.b;
	});

	$effect(() => {
		const k = Math.max(1e-4, props.k);
		node.width = Math.max(1, props.width / k);
		node.height = Math.max(1, props.height / k);
		node.scale.set(k);
		node.position.set(props.x, props.y);
		node.alpha = props.alpha ?? 1;
		node.tint = props.tint ?? 0xffffff;
		node.visible = props.visible ?? true;
	});
</script>
