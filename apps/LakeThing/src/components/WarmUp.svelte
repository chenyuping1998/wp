<script lang="ts" module>
	export type EmitterEventWarmUp = /** a feature has been won: its pictures, now */ { type: 'warmUp'; scene: 'hold' | 'big' };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { featureKeys, mainKeys } from '../game/warmUp';

	/** Draws every picture a scene is going to need once, before it does (game/warmUp.ts): a few a frame, next to nothing of them. */
	const context = getContext();
	const app = getContextApp();
	/** pictures a frame, and how many pixels of them: a page of its own takes a frame of its own */
	const A_FRAME = 4;
	const PIXELS = 1_500_000;
	const root = new Container();
	root.label = 'warm-up';
	root.eventMode = 'none';
	root.visible = false;
	// not nothing: what has no alpha at all is not drawn
	root.alpha = 0.004;
	const pictures = Array.from({ length: A_FRAME }, (_, n) => root.addChild(new Sprite({ texture: Texture.EMPTY, x: 2 + n * 4, y: 2, scale: 0.004 })));
	getContextParent().addToParent(root);

	/** still to come, and what has been drawn already */
	const upright = () => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		return height > width;
	};
	let queue: string[] = mainKeys(upright());
	const drawn = new Set<string>();
	const step = () => {
		const loaded = app.stateApp.loadedAssets as Record<string, Texture | undefined> | undefined;
		let room = PIXELS;
		let n = 0;
		const later: string[] = [];
		while (n < A_FRAME && room > 0 && queue.length) {
			const key = queue.shift()!;
			const texture = loaded?.[key];
			if (drawn.has(key)) continue;
			// not here yet: it is asked for again after the others
			if (!texture?.source) {
				later.push(key);
				continue;
			}
			drawn.add(key);
			room -= texture.source.pixelWidth * texture.source.pixelHeight;
			pictures[n].texture = texture;
			pictures[n++].scale.set(0.004);
		}
		if (!app.stateApp.loaded) queue.push(...later);
		pictures.forEach((picture, i) => (picture.visible = i < n));
		root.visible = n > 0;
	};
	onMount(() => {
		let raf = requestAnimationFrame(function tick() {
			if (queue.length || root.visible) step();
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
	context.eventEmitter.subscribeOnMount({
		warmUp: ({ scene }) => {
			// before whatever is still waiting
			queue = [...featureKeys(scene, upright()), ...queue];
		},
	});
</script>
