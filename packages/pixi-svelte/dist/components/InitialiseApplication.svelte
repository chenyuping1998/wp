<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { onMount, onDestroy, type Snippet } from 'svelte';
	import { devicePixelRatio } from 'svelte/reactivity/window';

	import { getContextApp } from '../context.svelte';
	import { preloadFont } from '../utils.svelte';
	import { startTextureMemory, textureMemoryOptions } from '../textureMemory';

	type Props = { children: Snippet };

	const props: Props = $props();
	const context = getContextApp();

	let wrap: HTMLDivElement;
	let initialised = $state(false);

	const initialiseApplication = async () => {
		PIXI.Assets.reset();

		await preloadFont();
		context.stateApp.pixiApplication = new PIXI.Application<PIXI.Renderer<HTMLCanvasElement>>();
		await context.stateApp.pixiApplication.init({
			autoDensity: true,
			backgroundAlpha: 0,
			hello: true,
			multiView: false,
			antialias: true,
			clearBeforeRender: true,
			// localStorage override: WebGPU frame buffers can't be captured by
			// screenshot/recording tools — set pixiPreference=webgl to debug
			preference:
				(typeof localStorage !== 'undefined' &&
					(localStorage.getItem('pixiPreference') as 'webgl' | 'webgpu' | null)) ||
				'webgpu',
			powerPreference: 'high-performance',
			// opt-in cap (setTextureMemory); default unlimited = devicePixelRatio as before
			resolution: Math.min(devicePixelRatio.current ?? 1, textureMemoryOptions().maxResolution),
			resizeTo: window,
		});

		// expose for pixi devtools + headless capture (manual render when rAF is throttled)
		(globalThis as unknown as { __PIXI_APP__: unknown }).__PIXI_APP__ = context.stateApp.pixiApplication;

		wrap.appendChild(context.stateApp.pixiApplication.canvas);

		startTextureMemory(context.stateApp.pixiApplication);

		// to prevent that you can't scroll the page with touch on the canvas. https://github.com/pixijs/pixijs/issues/4824
		context.stateApp.pixiApplication.renderer.events.autoPreventDefault = false;
		context.stateApp.pixiApplication.renderer.canvas.style.touchAction = 'auto';
	};

	onMount(async () => {
		try {
			if (!initialised) await initialiseApplication();
			initialised = true;
		} catch (error) {
			console.error(error);
		}
	});

	onDestroy(() => {
		if (context.stateApp.pixiApplication) {
			context.stateApp.pixiApplication.destroy();
		}
	});
</script>

<div bind:this={wrap}>
	{#if initialised}
		{@render props.children()}
	{/if}
</div>
