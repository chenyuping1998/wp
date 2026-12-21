<script lang="ts">
	// THE COUNT'S BAT BURST: a dozen of the game's own bats erupt from his cape, each on its own curving path,
	// wings beating at their own rate, and scatter up and away. Rendered in Blender from bat_body / bat_wing_l /
	// bat_wing_r (wp/tools/blender-fx/render_bats.py; origin in tools/blender-fx/acts/fang_bats.json), played here
	// once whenever one of his big moves starts.
	// Mounted inside the SpineProvider, which adds it NEXT TO the Spine object: every frame it copies that object's
	// transform. The burst follows the chest bone as he moves.
	import { onMount } from 'svelte';
	import { getContext } from '../game/context';
	import { getContextApp, getContextSpine, getContextParent } from 'pixi-svelte';
	import { Container as PixiContainer, Rectangle, Sprite as PixiSprite, Texture } from 'pixi.js';

	const { animationName }: { animationName: string } = $props();
	const app = getContextApp(), spine = getContextSpine(), parent = getContextParent();
	const context = getContext();
	const FRAMES = 32, FPS = 24, COLS = 8, FW = 256, FH = 384;
	// when, from the start of the move, the bats burst out (seconds); each move bursts once
	const BURST: Record<string, number> = { cheer: 0.25, shock: 0.1, flex: 0.34, dance2: 0.05, laugh: 0.3, fistPump: 0.33, wave: 0.4, taDa: 0.36, airGuitar: 0.4, runInPlace: 0.3, muscleKiss: 1.15, bellyLaugh: 0.3, capeReveal: 1.1, batSummon: 0.72 };

	onMount(() => {
		const atlas = ((app.stateApp.loadedAssets ?? {}) as Record<string, Texture>).countBats;
		if (!atlas) return;
		const frames = Array.from({ length: FRAMES }, (_, i) => new Texture({ source: atlas.source, frame: new Rectangle((i % COLS) * FW, Math.floor(i / COLS) * FH, FW, FH) }));
		const root = new PixiContainer(); root.label = 'count bat burst';
		const sprite = new PixiSprite(); sprite.visible = false; root.addChild(sprite);
		parent.addToParent(root);
		const Skeleton = spine.skeleton.constructor as unknown as new (data: typeof spine.skeleton.data) => typeof spine.skeleton;
		const rest = new Skeleton(spine.skeleton.data); rest.setToSetupPose(); rest.updateWorldTransform(0 as never);
		const body = spine as unknown as PixiContainer;
		// delivery canvas 1024 x 1536, ground at (512, 1450) -> rig space: half size, y up from the ground
		const corner = { x: -512 * 0.5, y: -1450 * 0.5 };
		let move = '', startedAt = 0, burstAt = -1;
		const update = () => {
			root.position.copyFrom(body.position); root.scale.copyFrom(body.scale); root.rotation = body.rotation; root.zIndex = body.zIndex + 1;
			const now = performance.now();
			if (animationName !== move) { move = animationName; startedAt = now; }
			const at = BURST[move];
			if (at !== undefined && burstAt < startedAt && now - startedAt >= at * 1000) { burstAt = now; context.eventEmitter.broadcast({ type: 'soundCount', cue: 'bats' }); }
			const frame = burstAt < 0 ? -1 : Math.floor(((now - burstAt) / 1000) * FPS);
			sprite.visible = frame >= 0 && frame < FRAMES;
			if (!sprite.visible) return;
			const chest = spine.skeleton.findBone('chest'), home = rest.findBone('chest');
			const dx = chest && home ? chest.worldX - home.worldX : 0, dy = chest && home ? chest.worldY - home.worldY : 0;
			sprite.texture = frames[frame];
			sprite.position.set(corner.x + dx, corner.y + dy); sprite.width = 512; sprite.height = 768;
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => { ticker.remove(update); for (const texture of frames) texture.destroy(false); root.destroy({ children: true }); };
	});
</script>
