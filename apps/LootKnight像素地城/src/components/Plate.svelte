<script lang="ts">
	/** A plate of the interface's art (game/plates.ts) over the box x, y, width, height, in whole dots of `dot` units. */
	import { onDestroy } from 'svelte';
	import { Sprite, type Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { cutPlate, type PlateName } from '../game/plates';

	type Props = { name: PlateName; x: number; y: number; width: number; height: number; dot: number; tint?: number; alpha?: number; visible?: boolean };
	const props: Props = $props();
	const app = getContextApp();
	const sprite = new Sprite();
	getContextParent().addToParent(sprite);

	const width = $derived(Math.max(1, Math.round(props.width / props.dot)));
	const height = $derived(Math.max(1, Math.round(props.height / props.dot)));
	let cut: Texture | undefined;
	$effect.pre(() => {
		const art = app.stateApp.loadedAssets?.[`ui_${props.name}`] as Texture | undefined;
		if (!art) return;
		const next = cutPlate(art, props.name, width, height);
		sprite.texture = next;
		cut?.destroy(true);
		cut = next;
	});
	$effect.pre(() => {
		sprite.scale.set(props.dot);
		// centred on its box where whole dots do not fill it
		sprite.position.set(props.x + (props.width - width * props.dot) / 2, props.y + (props.height - height * props.dot) / 2);
		sprite.tint = props.tint ?? 0xffffff;
		sprite.alpha = props.alpha ?? 1;
		sprite.visible = props.visible ?? true;
	});
	onDestroy(() => cut?.destroy(true));
</script>
