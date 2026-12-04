<script lang="ts">
	import { Container, Graphics, Sprite, type Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import type { FrameCanvas } from '../game/symbolFrameAct';

	type Props = { assetKey: string; canvas?: FrameCanvas; width: number; height: number; progress: number; alpha: number };
	const props: Props = $props();
	const app = getContextApp(), parent = getContextParent();
	const root = new Container(), band = new Graphics(), silhouette = new Sprite();
	root.label = 'Drawn symbol shine';
	root.eventMode = 'none';
	root.addChild(band, silhouette);
	band.mask = silhouette;
	parent.addToParent(root);
	$effect(() => {
		const texture = app.stateApp.loadedAssets?.[props.assetKey] as Texture | undefined;
		if (!texture || root.destroyed) return;
		const c = props.canvas;
		silhouette.texture = texture;
		silhouette.anchor.set(c?.ax ?? .5, c?.ay ?? .5);
		silhouette.width = props.width * (c?.w ?? 1);
		silhouette.height = props.height * (c?.h ?? 1);
		const x = (-.7 + props.progress * 1.4) * props.width;
		const w = props.width, h = props.height;
		// Normal alpha over painted pixels: the mask is an isolated render target,
		// so additive light here would disappear instead of lighting the artwork.
		band.clear().poly([x - w * .08, -h, x + w * .04, -h, x + w * .30, h, x + w * .18, h]).fill(0xfff4d8);
		band.alpha = props.alpha;
	});
	onDestroy(() => { band.mask = null; root.destroy({ children: true }); });
</script>
