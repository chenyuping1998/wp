<script lang="ts">
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container, Sprite, type Texture } from 'pixi.js';
	import { cutFrames, FLIPBOOKS } from '../game/flipbook';
	import { stateGame } from '../game/stateGame.svelte';
	import { SYMBOL_SIZE, REEL_PADDING } from '../game/constants';
	import { winTimeScale } from '../game/timeScale';

	const app = getContextApp();
	const parent = getContextParent();

	onMount(() => {
		const sheet = app.stateApp.loadedAssets?.winFxBloom as Texture | undefined;
		if (!sheet) return;
		const root = new Container();
		parent.addToParent(root);
		// Soft bloom from the animation library (wins/ways/ways.json).
		const frames = cutFrames(sheet, FLIPBOOKS.winBloom);
		const active = new Map<string, { sprite: Sprite; start: number; speed: number }>();
		const ticker = app.stateApp.pixiApplication!.ticker;
		function update() {
			const now = performance.now();
			const lit = stateGame.winLitCells ?? [];
			for (const [key, bloom] of active) {
				if (lit.includes(key)) continue;
				bloom.sprite.destroy();
				active.delete(key);
			}
			for (const key of lit) {
				let bloom = active.get(key);
				if (!bloom) {
					const [reel, row] = key.split(',').map(Number);
					const sprite = new Sprite(frames[0]);
					sprite.anchor.set(.5);
					sprite.position.set(SYMBOL_SIZE * (reel + REEL_PADDING), SYMBOL_SIZE * (row - .5));
					sprite.setSize(SYMBOL_SIZE * 1.32);
					sprite.tint = stateGame.hostess === 'jade' ? 0x68dfff : 0xffad54;
					sprite.blendMode = 'add';
					root.addChild(sprite);
					bloom = { sprite, start: now, speed: winTimeScale() };
					active.set(key, bloom);
				}
				const frame = Math.floor((now - bloom.start) * bloom.speed * FLIPBOOKS.winBloom.fps / 1000);
				bloom.sprite.visible = frame < frames.length;
				if (bloom.sprite.visible) {
					bloom.sprite.texture = frames[frame];
					bloom.sprite.alpha = .39 * Math.sin(Math.PI*(frame+.5)/frames.length);
				}
			}
		}
		ticker.add(update);
		return () => {
			ticker.remove(update);
			root.destroy({ children: true });
			for (const frame of frames) frame.destroy(false);
		};
	});
</script>
