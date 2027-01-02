<script lang="ts" module>
	export type SheenCell = { key: string; x: number; y: number; startedAt: number };
</script>

<script lang="ts">
	// The highlight that crosses a tile: 24 frames rendered in Blender from a glossy, bevelled tile under a moving
	// strip light (wp/tools/blender-fx/render_light.py). It bends round the bevel and catches the far edge, which a
	// flat gradient band cannot do. Source of truth: wp/tools/blender-fx/runtime/.
	// The parent says which cells and when each started; a cell plays once and then shows nothing.
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container as PixiContainer, Sprite as PixiSprite, type Texture } from 'pixi.js';
	import { FLIPBOOKS, cutFrames } from '../game/flipbook';

	const props: { cells: SheenCell[]; size: number; tint: number; strength?: number } = $props();
	const app = getContextApp(), parent = getContextParent();

	onMount(() => {
		const frames = cutFrames(((app.stateApp.loadedAssets ?? {}) as Record<string, Texture>).fxSheen, FLIPBOOKS.sheen);
		if (!frames.length) return;
		const root = new PixiContainer();
		root.label = 'tile sheen';
		parent.addToParent(root);
		const pool = new Map<string, PixiSprite>();
		const update = () => {
			const now = performance.now(), live = new Set<string>();
			for (const cell of props.cells) {
				const frame = Math.floor(((now - cell.startedAt) / 1000) * FLIPBOOKS.sheen.fps);
				if (frame < 0 || frame >= frames.length) continue;
				live.add(cell.key);
				let s = pool.get(cell.key);
				if (!s) { s = new PixiSprite(); s.anchor.set(0.5); s.blendMode = 'add'; root.addChild(s); pool.set(cell.key, s); }
				s.texture = frames[frame];
				s.position.set(cell.x, cell.y);
				s.setSize(props.size / 0.92);          // the rendered tile fills 92 % of its frame
				s.tint = props.tint; s.alpha = props.strength ?? 0.55;
			}
			for (const [key, s] of pool) if (!live.has(key)) { s.destroy(); pool.delete(key); }
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(update);
		return () => { ticker.remove(update); for (const texture of frames) texture.destroy(false); root.destroy({ children: true }); };
	});
</script>
