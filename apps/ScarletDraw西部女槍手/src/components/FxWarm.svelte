<script lang="ts">
	// The first time a sheet or a shader is used the card has to take it in, and that showed as a 45-55 ms hitch right on the
	// gunshot and the landing (measured 2027-01-02). This hands the sheets of the showdown over one a frame as soon as they are
	// loaded, and draws one nearly clear blurred dot so the blur of the first slow reel (components/ReelMotion.svelte, same kernel) is already compiled. Then it is gone.
	import { onMount } from 'svelte';
	import { BlurFilter, Container, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	const app = getContextApp();
	const box = new Container();
	box.eventMode = 'none';
	getContextParent().addToParent(box);
	const KEYS = ['sdMuzzle', 'sdSmoke', 'sdChips', 'sdDustLand', 'sdSplit', 'sdHitPaper', 'sdCrumple', 'sdBurst', 'sdLevel', 'sdTracer', 'sdDustWall', 'sdTally', 'sdCasing', 'winFxBloom', 'winFxAmountFlare', 'gbFsSign'] as const;

	onMount(() => {
		const pixi = app.stateApp.pixiApplication!;
		const left: string[] = [...KEYS];
		let frames = 0;
		const dot = new Sprite({ texture: Texture.WHITE, alpha: 0.004, width: 4, height: 4 });
		dot.filters = [new BlurFilter({ strengthX: 6, strengthY: 6, quality: 4, kernelSize: 15 })];
		box.addChild(dot);
		const step = () => {
			frames += 1;
			if (frames === 4) dot.destroy();
			// in order; one that is not loaded yet is waited for, at most ten seconds
			const texture = app.stateApp.loadedAssets?.[left[0]] as Texture | undefined;
			if (texture?.source) {
				(pixi.renderer.texture as { initSource: (s: unknown) => void }).initSource(texture.source);
				left.shift();
			}
			if ((!left.length && frames > 4) || frames > 600) pixi.ticker.remove(step);
		};
		pixi.ticker.add(step);
		return () => { pixi.ticker.remove(step); box.destroy({ children: true }); };
	});
</script>
