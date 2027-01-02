<script lang="ts">
	/** The painted spear with its point at (x, y). `shown` (0..1) is how much of it is out, counted from the point. */
	import { onDestroy } from 'svelte';
	import { Rectangle, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	const props: { x: number; y: number; length: number; rotation?: number; shown?: number; alpha?: number } = $props();
	const app = getContextApp(), parent = getContextParent();
	const SHAFT = .337; // row of the shaft's axis in the picture
	const sprite = new Sprite();
	sprite.eventMode = 'none';
	parent.addToParent(sprite);
	let part: Texture | undefined;
	$effect(() => {
		const full = app.stateApp.loadedAssets?.vkSpear as Texture | undefined, shown = Math.max(0, Math.min(1, props.shown ?? 1));
		sprite.visible = !!full && shown > .01;
		if (!full || !sprite.visible) return;
		const w = full.width * shown;
		if (!part || part.source !== full.source) part = new Texture({ source: full.source, frame: new Rectangle(0, 0, full.width, full.height), dynamic: true });
		part.frame.x = full.width - w;
		part.frame.width = w;
		part.orig.width = w;
		part.update();
		sprite.texture = part;
		sprite.anchor.set(1, SHAFT);
		sprite.position.set(props.x, props.y);
		sprite.scale.set(props.length / full.width);
		sprite.rotation = props.rotation ?? 0;
		sprite.alpha = props.alpha ?? 1;
	});
	onDestroy(() => { if (!sprite.destroyed) sprite.destroy(); part?.destroy(false); });
</script>
