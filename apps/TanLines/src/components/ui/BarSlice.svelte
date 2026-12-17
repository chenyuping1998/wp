<script lang="ts">
	/**
	 * A plate of the bet bar's kit (console strip, readout plaque) drawn round a box without stretching its
	 * corners: pixi's NineSliceSprite with the four margins from game/barKit.ts (they may all differ).
	 * After Hairpin Heat's HudSlice (12-06), via Fishnet Fatale (12-13), plus the kit's `pad`: a texture with
	 * transparent margins round the drawn shape still fills the box edge to edge, the margins hang outside it.
	 *
	 * `x/y/width/height` are the DRAWN shape's box in the parent's units; `k` is the texture -> parent scale its
	 * corners and bands are drawn at (MummyBar works it out from the texture's own size, so a re-cut PNG of
	 * another size keeps its proportions).
	 */
	import { NineSliceSprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import type { KitPlate } from '../../game/barKit';

	type Props = {
		part: KitPlate;
		x: number;
		y: number;
		width: number;
		height: number;
		k: number;
		alpha?: number;
		tint?: number;
		visible?: boolean;
		/** 'add' lights the painted part up (a flare over the plate itself) */
		blendMode?: 'normal' | 'add';
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const node = new NineSliceSprite({ texture: Texture.EMPTY, leftWidth: 1, topHeight: 1, rightWidth: 1, bottomHeight: 1 });
	node.label = `bar-slice-${props.part.key}`;
	// (pixi-svelte destroys it on unmount)
	parent.addToParent(node);

	$effect(() => {
		const texture = app.stateApp.loadedAssets?.[props.part.key] as Texture | undefined;
		if (!texture) return;
		node.texture = texture;
		node.leftWidth = props.part.slice.l;
		node.rightWidth = props.part.slice.r;
		node.topHeight = props.part.slice.t;
		node.bottomHeight = props.part.slice.b;
	});

	$effect(() => {
		const k = Math.max(1e-4, props.k);
		const p = props.part.pad;
		node.width = Math.max(1, props.width / k + p.l + p.r);
		node.height = Math.max(1, props.height / k + p.t + p.b);
		node.scale.set(k);
		node.position.set(props.x - p.l * k, props.y - p.t * k);
		node.alpha = props.alpha ?? 1;
		node.tint = props.tint ?? 0xffffff;
		node.visible = props.visible ?? true;
		node.blendMode = props.blendMode ?? 'normal';
	});
</script>
