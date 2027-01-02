<script lang="ts" module>
	import { Rectangle, Texture } from 'pixi.js';
	// 4x4 atlases (design/build_hotlap_fx.py). One texture set per atlas, shared by every sprite that plays it.
	const cut = new Map<Texture, Texture[]>();
	const framesOf = (atlas: Texture) => {
		let out = cut.get(atlas);
		if (!out) {
			const w = atlas.width / 4, h = atlas.height / 4;
			out = Array.from({ length: 16 }, (_, i) => new Texture({ source: atlas.source, frame: new Rectangle((i % 4) * w, Math.floor(i / 4) * h, w, h) }));
			cut.set(atlas, out);
		}
		return out;
	};
	export type CelKey = 'hlFlame' | 'hlNitro' | 'hlSparks' | 'hlSmoke' | 'hlBurnout' | 'hlOverheat' | 'hlExhaust' | 'hlIgnition' | 'hlCoolant';
</script>

<script lang="ts">
	/** One hand-drawn effect cel. The caller owns the clock and passes the frame (0..15); out of range draws nothing. */
	import { onDestroy } from 'svelte';
	import { Sprite, type BLEND_MODES } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	const props: {
		key2: CelKey; frame: number; x: number; y: number; width: number; height?: number;
		anchor?: { x: number; y: number }; rotation?: number; flip?: boolean; tint?: number; alpha?: number; blendMode?: BLEND_MODES;
	} = $props();
	const app = getContextApp(), parent = getContextParent();
	const sprite = new Sprite();
	sprite.eventMode = 'none';
	parent.addToParent(sprite);
	$effect(() => {
		const atlas = app.stateApp.loadedAssets?.[props.key2] as Texture | undefined;
		const n = Math.floor(props.frame);
		sprite.visible = !!atlas && n >= 0 && n < 16;
		if (!atlas || !sprite.visible) return;
		sprite.texture = framesOf(atlas)[n];
		sprite.anchor.set(props.anchor?.x ?? .5, props.anchor?.y ?? .5);
		sprite.position.set(props.x, props.y);
		sprite.width = props.width;
		sprite.height = props.height ?? props.width;
		sprite.scale.x = Math.abs(sprite.scale.x) * (props.flip ? -1 : 1);
		sprite.rotation = props.rotation ?? 0;
		sprite.tint = props.tint ?? 0xffffff;
		sprite.alpha = props.alpha ?? 1;
		sprite.blendMode = props.blendMode ?? 'normal';
	});
	onDestroy(() => { if (!sprite.destroyed) sprite.destroy(); });
</script>
