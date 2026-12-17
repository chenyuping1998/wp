<script lang="ts">
	/**
	 * Kotanuki on the walkway (game/kotanuki.ts): the drawing for this moment of her walk, landing or
	 * collect, else her standing drawing, feet on the container's origin + `footY`.
	 */
	import { BaseSprite, getContextApp } from 'pixi-svelte';
	import type { Texture } from 'pixi.js';
	import { KOTANUKI, KOTANUKI_ASSET, LAND_MS, actTextures, drawingAt } from '../game/kotanuki';
	import type { WalkerState } from '../game/stateGame.svelte';

	type Props = {
		walker: WalkerState;
		now: number;
		/** display size of one 144 px cell */
		size: number;
		/** where her feet stand, below the container's origin */
		footY: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const assets = $derived(app.stateApp.loadedAssets ?? {});

	const pick = $derived.by((): { texture: Texture | undefined; facing: number; rest?: boolean } => {
		const w = props.walker;
		const t = props.now;
		const facing = w.facing ?? 1;
		const tex = (act: 'walk' | 'land' | 'collect') => actTextures(act, assets[KOTANUKI_ASSET[act]] as Texture | undefined);
		if (w.moveStart !== undefined && w.moveEnd !== undefined && t >= w.moveStart && t < w.moveEnd) {
			const list = tex('walk');
			const i = Math.floor(((t - w.moveStart) / Math.max(1, w.moveEnd - w.moveStart)) * list.length) % Math.max(1, list.length);
			return { texture: list[i], facing };
		}
		if (w.landAt !== undefined && t >= w.landAt) {
			const d = drawingAt('land', t - w.landAt, LAND_MS);
			if (d >= 0) return { texture: tex('land')[d], facing };
		}
		if (w.collectAt !== undefined && w.collectEnd !== undefined && t >= w.collectAt) {
			const d = drawingAt('collect', t - w.collectAt, w.collectEnd - w.collectAt);
			if (d >= 0) return { texture: tex('collect')[d], facing };
		}
		return { texture: assets.kotanukiRest as Texture | undefined, facing, rest: true };
	});
	// standing (12-06, Stone: 人物平常都沒動作 太靜): she breathes, feet planted, and every few seconds bobs up on her toes
	// 12-06 review "Poor animations": the squash was cut to a hint (2 % breath, 2.5 % toe bob), a big one read as rubber
	const breath = $derived(pick.rest ? 0.5 - 0.5 * Math.cos(((props.now % 2200) / 2200) * Math.PI * 2) : 0);
	const bob = $derived.by(() => {
		if (!pick.rest) return 0;
		const u = (props.now % 5300) / 5300;
		return u > 0.82 && u < 0.94 ? Math.sin(((u - 0.82) / 0.12) * Math.PI) : 0;
	});
	const [fx, fy] = KOTANUKI.foot;
	const cell = KOTANUKI.walk.cell;
</script>

{#if pick.texture}
	<BaseSprite
		texture={pick.texture}
		anchor={{ x: fx / cell, y: fy / cell }}
		y={props.footY - bob * props.size * 0.03}
		scale={{ x: ((pick.facing * props.size) / cell) * (1 + 0.008 * breath - 0.015 * bob), y: (props.size / cell) * (1 + 0.02 * breath + 0.025 * bob) }}
	/>
{/if}
