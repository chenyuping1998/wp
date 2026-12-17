<script lang="ts">
	/*
		The lifted cell's shadow clip (game/frameActLive.svelte.ts, ACT_SHADOW_CLIP): the board window in the cell's
		own frame (SymbolWrap's container: the cell's centre, not moved by the idle pop / shake). Not drawn: a mask.
	*/
	import * as PIXI from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';

	import type { ActShadowClip } from '../game/frameActLive.svelte';

	type Props = { holder: ActShadowClip; x: number; y: number; w: number; h: number };
	const props: Props = $props();

	const g = new PIXI.Graphics();
	getContextParent().addToParent(g);

	$effect(() => {
		g.clear();
		g.rect(props.x, props.y, props.w, props.h).fill(0xffffff);
	});
	$effect(() => {
		props.holder.g = g;
		return () => {
			if (props.holder.g === g) props.holder.g = null;
		};
	});
</script>
