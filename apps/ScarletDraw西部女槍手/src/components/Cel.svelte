<script lang="ts" module>
	import { Rectangle, Texture } from 'pixi.js';

	// every effect sheet of SCARLET DRAW is a 4 x 4 grid of 16 frames (design/scarlet/build_fx.py); the frames of one
	// sheet are cut once and shared by everything that plays it
	const CUT = new WeakMap<object, Texture[]>();
	export const celFrames = (sheet: Texture | undefined): Texture[] => {
		if (!sheet || sheet === Texture.EMPTY) return [];
		let frames = CUT.get(sheet.source);
		if (!frames) {
			const w = sheet.width / 4, h = sheet.height / 4;
			frames = Array.from({ length: 16 }, (_, i) =>
				new Texture({ source: sheet.source, frame: new Rectangle((i % 4) * w, Math.floor(i / 4) * h, w, h) }));
			CUT.set(sheet.source, frames);
		}
		return frames;
	};
</script>

<script lang="ts">
	// One frame of an effect sheet. `t` runs 0..1 over the 16 frames (nothing is drawn outside it), or `frame` picks one.
	import { BaseSprite, getContextApp } from 'pixi-svelte';

	const props: {
		key: string; t?: number; frame?: number; x?: number; y?: number; width: number; height?: number;
		anchor?: number | { x: number; y: number }; rotation?: number; flip?: boolean; flipY?: boolean;
		tint?: number; alpha?: number; blendMode?: 'normal' | 'add' | 'screen';
	} = $props();
	const app = getContextApp();
	const frames = $derived(celFrames(app.stateApp.loadedAssets?.[props.key] as Texture | undefined));
	const index = $derived(props.frame ?? (props.t === undefined || props.t < 0 || props.t >= 1 ? -1 : Math.floor(props.t * 16)));
	const texture = $derived(index >= 0 ? frames[index] : undefined);
	const anchor = $derived(typeof props.anchor === 'number' || props.anchor === undefined
		? { x: props.anchor ?? 0.5, y: props.anchor ?? 0.5 } : props.anchor);
</script>

{#if texture}
	<BaseSprite {texture} {anchor} x={props.x ?? 0} y={props.y ?? 0} rotation={props.rotation ?? 0}
		scale={{ x: (props.width / texture.width) * (props.flip ? -1 : 1), y: ((props.height ?? props.width) / texture.height) * (props.flipY ? -1 : 1) }}
		tint={props.tint ?? 0xffffff} alpha={props.alpha ?? 1} blendMode={props.blendMode ?? 'normal'} eventMode="none" />
{/if}
