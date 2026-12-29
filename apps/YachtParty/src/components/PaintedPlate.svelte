<script lang="ts">
	/**
	 * A painted plate from the UI kit, stretched as a nine-slice (pixi v8 NineSliceSprite): corners and end caps
	 * keep their drawn shape, the timber between them stretches. `border` scales the drawn corners (1 = the
	 * texture's own size) so one plate reads right from a small tag to the whole bet bar. `blendMode` 'add' lays a
	 * plate over itself as its light (art batch C: the lit frames and lamps are the same drawing added, not a stroke).
	 * The sprite goes with the component (a plate inside an {#if} used to stay behind on its parent).
	 */
	import * as PIXI from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import { UI_SLICE, type UiPart } from '../game/uiParts';

	type Props = { key: UiPart; x?: number; y?: number; width: number; height: number; border?: number; alpha?: number; tint?: number; visible?: boolean; centred?: boolean; blendMode?: PIXI.BLEND_MODES };
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();
	const [l, t, r, b] = UI_SLICE[props.key];
	const sprite = new PIXI.NineSliceSprite({ texture: PIXI.Texture.EMPTY, leftWidth: l, topHeight: t, rightWidth: r, bottomHeight: b });
	parent.addToParent(sprite);
	$effect(() => {
		const tex = app.stateApp.loadedAssets?.[props.key] as PIXI.Texture | undefined;
		if (!sprite.destroyed) sprite.texture = tex ?? PIXI.Texture.EMPTY;
	});
	$effect(() => {
		// corners at `border` of their drawn size, but never more than the plate can hold
		const k = Math.max(0.05, Math.min(props.border ?? 1, props.width / Math.max(1, l + r + 2), (t + b) > 0 ? props.height / (t + b + 2) : Infinity));
		sprite.scale.set(k);
		sprite.width = props.width / k;
		sprite.height = props.height / k;
		sprite.x = (props.x ?? 0) - (props.centred ? props.width / 2 : 0);
		sprite.y = (props.y ?? 0) - (props.centred ? props.height / 2 : 0);
		sprite.alpha = props.alpha ?? 1;
		sprite.tint = props.tint ?? 0xffffff;
		sprite.visible = props.visible ?? true;
		sprite.blendMode = props.blendMode ?? 'normal';
	});
	onDestroy(() => {
		if (sprite.destroyed) return;
		sprite.removeFromParent();
		sprite.destroy();
	});
</script>
