<script lang="ts" module>
	import { GraphicsContext } from 'pixi.js';

	/** 100 long: a curve that is 1 px long would be drawn as three straight lines */
	const LONG = 100;
	/** one for every room and the whole game: it is never taken away under a room that is still fading out */
	const almond = new GraphicsContext().moveTo(0, 0).bezierCurveTo(22, -62, 68, -58, LONG, 0).bezierCurveTo(74, 46, 26, 40, 0, 0).fill(0xffffff);
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import type { Scene } from '../game/pageLayout';
	import { TREE_SHADE } from '../game/palette';
	import { shade } from '../game/sceneSignals';
	import { nowTime, showTime, useShowTime } from '../game/showTime.svelte';
	import { shadeAt } from '../game/treeShade';

	/**
	 * What falls on the wall from outside: a tree in the wind (game/treeShade.ts). By day and at dawn its shadow, in the night the moon through its leaves.
	 * It lies on the room's picture and under everything that is in the room. Plain nodes, set once a frame; one shape for all of them.
	 */
	type Props = { scene: Scene; /** TALLER THAN THE DOOR: px the wall has come down */ down?: number };
	const props: Props = $props();
	onMount(() => useShowTime());

	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const root = new Container<Graphics>();
	root.eventMode = 'none';
	getContextParent().addToParent(root);
	const place = (t: number) => {
		const { colour, alpha } = TREE_SHADE[props.scene];
		const down = props.down ?? 0;
		root.alpha = alpha;
		root.y = down;
		root.visible = !shade.off && down < canvas.height;
		if (!root.visible) return;
		const blades = shadeAt(canvas, t);
		while (root.children.length > blades.length) root.children[root.children.length - 1].destroy();
		while (root.children.length < blades.length) root.addChild(new Graphics(almond));
		blades.forEach(({ x, y, rotation, long, thick }, i) => {
			const node = root.children[i];
			node.position.set(x, y);
			node.rotation = rotation;
			node.scale.set(long / LONG, thick / LONG);
			node.tint = colour;
		});
	};
	$effect(() => place(showTime.t || nowTime()));
</script>
