<script lang="ts">
	import type { Texture } from 'pixi.js';
	import { BaseSprite, getContextApp } from 'pixi-svelte';

	type Props = {
		effect: 'mrOreDust' | 'mrOreSpark' | 'mrOreReward';
		progress: number;
		width: number;
		x?: number;
		y?: number;
		alpha?: number;
		flip?: boolean;
	};

	const props: Props = $props();
	const app = getContextApp();
	const frames = $derived(app.stateApp.loadedAssets?.[props.effect] as Texture[] | undefined);
	const frame = $derived(props.progress >= 0 && props.progress < 1
		? frames?.[Math.floor(props.progress * frames.length)] : undefined);
</script>

{#if frame}
	<BaseSprite
		label={props.effect}
		texture={frame}
		anchor={frame.defaultAnchor}
		x={props.x ?? 0}
		y={props.y ?? 0}
		scale={{ x: (props.flip ? -1 : 1) * props.width / frame.width, y: props.width / frame.width }}
		alpha={props.alpha ?? 1}
		roundPixels
	/>
{/if}
