<script lang="ts">
	// Puts the reel-side character ON the floor of its scene (review: "Blend the character better with the background").
	//   layer="shadow"  mounted BEFORE the Spine object: a soft contact shadow under the feet that follows them
	//                   sideways and thins and shrinks when both feet leave the floor (jumps)
	//   layer="haze"    mounted AFTER it: a faint band of warm floor dust drifting across the ankles, so the feet
	//                   stand in the same air as the floor behind them instead of on top of the picture
	// The feet come from the game's CharacterFx through mascotGround (it is inside the Spine provider; this is not).
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Sprite as PixiSprite, TilingSprite, type Texture } from 'pixi.js';
	import { mascotGround } from '../game/mascotGround';

	const props: { layer: 'shadow' | 'haze'; x: number; y: number; scale: number; zIndex?: number } = $props();
	const app = getContextApp(), parent = getContextParent();
	// delivery canvas ground (y 1515) in rig space
	const GROUND = (1515 - 1456) * 0.5;

	onMount(() => {
		const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, Texture>;
		let node: PixiSprite | TilingSprite | null = null;
		const build = () => {
			const texture = assets[props.layer === 'shadow' ? 'charContactShadow' : 'charFloorHaze'];
			if (!texture) return;
			if (props.layer === 'shadow') { const s = new PixiSprite(texture); s.anchor.set(0.5); node = s; }
			else { const s = new TilingSprite({ texture, width: 512, height: 96 }); s.anchor.set(0.5, 0.6); node = s; }
			node.zIndex = props.zIndex ?? 0;
			parent.addToParent(node);
		};
		build();
		const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const update = () => {
			if (!node) { build(); if (!node) return; }
			const k = props.scale, now = performance.now();
			node.visible = mascotGround.live;
			if (props.layer === 'shadow') {
				const up = Math.min(1, mascotGround.lift / 90);
				node.position.set(props.x + mascotGround.dx * k, props.y + GROUND * k);
				node.width = 330 * k * (1 - 0.35 * up); node.height = 64 * k * (1 - 0.3 * up);
				node.alpha = 0.62 * (1 - 0.55 * up);
			} else {
				const t = node as TilingSprite;
				t.position.set(props.x + mascotGround.dx * k * 0.5, props.y + GROUND * k - 6 * k);
				t.width = 620 * k; t.height = 80 * k;
				t.tileScale.set(k * 1.2, (80 * k) / 96);
				if (!reduced) t.tilePosition.x = (now / 1000) * 9 * k;
				t.alpha = 0.26;
			}
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => { ticker.remove(update); (node as PixiSprite | null)?.destroy(); };
	});
</script>
