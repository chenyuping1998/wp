<script lang="ts">
	// Seats the Count in the castle hall (review: "Blend the character better with the background"):
	//   shadow  a soft contact shadow under the feet that follows them sideways and shrinks and fades when both
	//           feet leave the floor (zIndex -3: under the Spine object)
	//   haze    a faint band of violet floor haze drifting across the ankles (zIndex 3: over the feet)
	//   grade   the figure a little darker and cooler than its art (it was brighter than the moonlit plate), with
	//           the candelabras' warm flicker breathing on it
	// Ground is y = 0 in the Count's own space (the provider sits at the floor).
	import { onMount } from 'svelte';
	import { getContextApp, getContextSpine, getContextParent } from 'pixi-svelte';
	import { Sprite as PixiSprite, TilingSprite, type Texture } from 'pixi.js';

	const app = getContextApp(), spine = getContextSpine(), parent = getContextParent();
	const GRADE = { r: 0.88, g: 0.86, b: 0.95 };
	const flicker = (t: number) => 0.5 * Math.sin(t * 0.0067) + 0.3 * Math.sin(t * 0.0113 + 1.7) + 0.2 * Math.sin(t * 0.0181 + 2.3);

	onMount(() => {
		const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, Texture>;
		const shadow = new PixiSprite(assets.charContactShadow); shadow.anchor.set(0.5); shadow.zIndex = -3;
		const haze = new TilingSprite({ texture: assets.charFloorHaze, width: 512, height: 96 }); haze.anchor.set(0.5, 0.6); haze.zIndex = 3;
		parent.addToParent(shadow); parent.addToParent(haze);
		const Skeleton = spine.skeleton.constructor as unknown as new (data: typeof spine.skeleton.data) => typeof spine.skeleton;
		const rest = new Skeleton(spine.skeleton.data); rest.setToSetupPose(); rest.updateWorldTransform(0 as never);
		const offset = (bone: string) => {
			const now = spine.skeleton.findBone(bone), home = rest.findBone(bone);
			return now && home ? { x: now.worldX - home.worldX, y: now.worldY - home.worldY } : { x: 0, y: 0 };
		};
		const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const color = spine.skeleton.color;
		const sync = () => {
			const now = performance.now(), fl = offset('footL'), fr = offset('footR');
			// y up in the Count's skeleton space unless the runtime flips it; a lift is distance from the floor either way
			const lift = Math.min(1, Math.max(Math.abs(fl.y), Math.abs(fr.y), Math.abs(spine.skeleton.bones[0].worldY)) / 100);
			const dx = (fl.x + fr.x) / 2;
			shadow.position.set(dx, 4); shadow.width = 300 * (1 - 0.35 * lift); shadow.height = 54 * (1 - 0.3 * lift);
			shadow.alpha = 0.6 * (1 - 0.55 * lift);
			haze.position.set(dx * 0.5, -4); haze.width = 560; haze.height = 72;
			haze.tileScale.set(1.1, 72 / 96); if (!reduced) haze.tilePosition.x = (now / 1000) * 8; haze.alpha = 0.24;
			const warm = 1 + 0.04 * flicker(now);
			color.r = GRADE.r * warm; color.g = GRADE.g * (1 + 0.025 * flicker(now)); color.b = GRADE.b;
		};
		app.stateApp.pixiApplication!.ticker.add(sync, undefined, -2);
		return () => { app.stateApp.pixiApplication!.ticker.remove(sync); color.r = color.g = color.b = 1; shadow.destroy(); haze.destroy(); };
	});
</script>
