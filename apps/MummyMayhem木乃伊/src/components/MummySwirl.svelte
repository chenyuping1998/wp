<script lang="ts">
	// Sand whirling round the mummy cat's feet while it ANTICIPATES (the reels are teasing a feature): rendered in
	// Blender (wp/tools/blender-fx/render_swirl.py), 16 frames on twos, seamless. Drawn in two halves so the ring
	// passes behind the legs and in front of them: Mascot mounts half="back" before the Spine object and
	// half="front" after it. It eases in and out, never cuts.
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Rectangle, Sprite as PixiSprite, Texture } from 'pixi.js';

	const props: { active: boolean; half: 'back' | 'front'; x: number; y: number; scale: number; zIndex?: number } = $props();
	const app = getContextApp(), parent = getContextParent();
	const FRAMES = 16, FPS = 12, COLS = 8, W = 240, H = 120;
	// delivery canvas ground (y 1515) in rig space, and how wide the whirl is drawn, in rig units
	const GROUND = (1515 - 1456) * 0.5, WIDTH = 540;

	onMount(() => {
		// the atlas loads after the first screen (preload: false): cut it the first time it is needed
		const base = props.half === 'back' ? 0 : FRAMES;
		let frames: Texture[] = [];
		const cut = () => {
			const atlas = ((app.stateApp.loadedAssets ?? {}) as Record<string, Texture>).mummySwirl;
			if (atlas) frames = Array.from({ length: FRAMES }, (_, i) => new Texture({ source: atlas.source, frame: new Rectangle(((base + i) % COLS) * W, Math.floor((base + i) / COLS) * H, W, H) }));
		};
		const sprite = new PixiSprite();
		sprite.anchor.set(0.5, 0.66); sprite.alpha = 0; sprite.visible = false; sprite.zIndex = props.zIndex ?? 0;
		parent.addToParent(sprite);
		const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		let level = 0, last = performance.now();
		const update = () => {
			const now = performance.now(), dt = Math.min(0.1, (now - last) / 1000); last = now;
			level = Math.max(0, Math.min(1, level + (props.active && !reduced ? dt / 0.35 : -dt / 0.3)));
			if (level > 0 && !frames.length) cut();
			sprite.visible = level > 0.01 && frames.length > 0;
			if (!sprite.visible) return;
			sprite.texture = frames[Math.floor((now / 1000) * FPS) % FRAMES];
			sprite.position.set(props.x, props.y + GROUND * props.scale);
			sprite.width = WIDTH * props.scale; sprite.height = (WIDTH / 2) * props.scale;
			const ease = level * level * (3 - 2 * level);
			sprite.alpha = ease * (props.half === 'back' ? 0.55 : 0.78);
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => { ticker.remove(update); for (const texture of frames) texture.destroy(false); sprite.destroy(); };
	});
</script>
