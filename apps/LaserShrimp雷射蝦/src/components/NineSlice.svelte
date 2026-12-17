<script lang="ts">
	// A frame texture drawn round an arbitrary box without stretching its
	// corners (pixi NineSliceSprite). x/y/width/height are the box in the
	// parent's units; slices and margins are in texture px; k is texture→parent.
	import { NineSliceSprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	type Props = {
		key: string;
		x: number;
		y: number;
		width: number;
		height: number;
		slice: { left: number; top: number; right: number; bottom: number };
		margin: { x: number; y: number };
		k: number;
		alpha?: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const node = new NineSliceSprite({ texture: Texture.EMPTY, leftWidth: 1, topHeight: 1, rightWidth: 1, bottomHeight: 1 });
	node.label = `nine-${props.key}`;
	parent.addToParent(node);

	$effect(() => {
		const texture = app.stateApp.loadedAssets?.[props.key] as Texture | undefined;
		if (!texture) return;
		node.texture = texture;
		node.leftWidth = props.slice.left;
		node.topHeight = props.slice.top;
		node.rightWidth = props.slice.right;
		node.bottomHeight = props.slice.bottom;
	});

	$effect(() => {
		const k = Math.max(1e-4, props.k);
		node.width = props.width / k + 2 * props.margin.x;
		node.height = props.height / k + 2 * props.margin.y;
		node.scale.set(k);
		node.position.set(props.x - props.margin.x * k, props.y - props.margin.y * k);
		node.alpha = props.alpha ?? 1;
	});

	$effect(() => () => node.destroy());
</script>
