<script lang="ts">
	/**
	 * The mode's caster standing in the full-screen big win (Stone 11-18, 甲): the sun priest in
	 * the base game, the serpent priestess in free spins, at about the scene's height, on the same
	 * Spine 4.3 rig as the side cast (a second instance; the side cast keeps its silhouette behind
	 * the scene). win_big raises the staff / mirror on the first tier, win_big_loop holds it up
	 * through every tier; the scene fades out with it still raised (win_big_end is not played: its
	 * down-swing bares a few frames of the priestess's sleeve edge, 11-18).
	 */
	import { onDestroy } from 'svelte';
	import { getContextParent } from 'pixi-svelte';
	import type { Texture, Ticker } from 'pixi.js';
	import { getContext } from '../game/context';
	import { createDragonCastScene, type DragonCastKind } from '../game/dragonCastScene';

	type Props = { kind: DragonCastKind; x: number; y: number; scale: number };
	const props: Props = $props();
	const context = getContext();
	const parent = getContextParent();
	let scene = $state.raw<ReturnType<typeof createDragonCastScene>>();
	let ticker: Ticker | undefined;
	let last = 0;
	let disposed = false;
	const tick = () => {
		const now = performance.now();
		if (!last || document.hidden) { last = now; return; }
		const dt = (now - last) / 1000;
		last = now;
		scene?.update(dt);
	};
	$effect(() => {
		const texture = context.stateApp.loadedAssets?.[props.kind === 'fg' ? 'dragonPrincessAtlas' : 'dragonKingAtlas'] as Texture | undefined;
		const app = context.stateApp.pixiApplication;
		if (disposed || scene || !texture || !app) return;
		const made = createDragonCastScene(texture, props.kind, { devHandle: false, drawnTexture: (key) => context.stateApp.loadedAssets?.[key] as Texture | undefined });
		made.setReducedMotion(matchMedia('(prefers-reduced-motion: reduce)').matches);
		parent.parent.addChild(made.root);
		made.celebrate();
		scene = made;
		ticker = app.ticker;
		ticker.add(tick);
	});
	$effect(() => {
		if (!scene) return;
		scene.root.position.set(props.x, props.y);
		scene.root.scale.set(props.scale);
	});
	onDestroy(() => {
		disposed = true;
		ticker?.remove(tick);
		scene?.destroy();
		scene = undefined;
	});
</script>
