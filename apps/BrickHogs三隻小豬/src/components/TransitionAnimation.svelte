<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { featureScaled } from '../game/timeScale';
	import { TRANSITION_MS } from '../game/transitionFlag';

	/**
	 * The book turns a page: a sheet sweeps in from the right behind its curl, lies over the screen, and is turned away
	 * to the left. Everything steps on one pixel grid. `onblack` when it covers, `onclear` as it starts to go.
	 */
	const props: { onblack?: () => void; onclear?: () => void; oncomplete: () => void } = $props();
	const context = getContext();
	const enter = featureScaled(TRANSITION_MS.in);
	const clear = enter + featureScaled(TRANSITION_MS.hold);
	const end = clear + featureScaled(TRANSITION_MS.out);
	let ms = $state(0);

	const paint = (g: PixiGraphics) => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		g.clear();
		const k = Math.max(2, Math.round(Math.max(width, height) / 512));
		const wide = Math.ceil(width / k);
		const tall = Math.ceil(height / k);
		const ease = (u: number) => u * u * (3 - 2 * u);
		const CURL = 34;
		// the sheet covers [left, right); its leading edge is a curl
		const left = ms < enter ? Math.round((wide + CURL) * (1 - ease(ms / enter))) - CURL : -CURL;
		const right = ms < clear ? wide : Math.round((wide + CURL) * (1 - ease(Math.min(1, (ms - clear) / (end - clear))))) - CURL;
		const box = (x: number, y: number, w: number, h: number, color: number, alpha = 1) => {
			const from = Math.max(0, x);
			const to = Math.min(wide, x + w);
			if (to > from) g.rect(from * k, y * k, (to - from) * k, h * k).fill({ color, alpha });
		};
		const from = left + CURL;
		if (right > from) {
			box(from, 0, right - from, tall, 0xfbeecd);
			// the page is printed: ruled lines and a red margin that ride with it
			const shift = ms < clear ? from : right - wide;
			for (let y = 18; y < tall; y += 14) box(Math.max(from, shift + 12), y, Math.min(right, shift + wide - 12) - Math.max(from, shift + 12), 1, 0xecd3a5);
			if (shift + 30 > from && shift + 30 < right) box(shift + 30, 0, 1, tall, 0xe0705a);
		}
		// the curl: its shadow on the page, the lit roll, the ink line
		const curl = (x: number) => {
			box(x - 9, 0, 9, tall, 0x2b1a1e, 0.28);
			box(x, 0, CURL, tall, 0xfffdf4);
			for (const [at, w, color] of [[0, 1, 0x2b1a1e], [CURL - 14, 8, 0xfbeecd], [CURL - 6, 4, 0xecd3a5], [CURL - 2, 1, 0xc9a97c], [CURL - 1, 1, 0x2b1a1e]] as const) box(x + at, 0, w, tall, color);
		};
		if (ms < enter) curl(left);
		if (ms >= clear) curl(right);
	};

	onMount(() => {
		let black = false;
		let clearSent = false;
		let raf = 0;
		context.eventEmitter.broadcast({ type: 'soundNeonZap', rate: TRANSITION_MS.in / enter });
		const start = performance.now();
		const tick = (now: number) => {
			ms = Math.max(0, now - start);
			if (!black && ms >= enter) {
				black = true;
				props.onblack?.();
			}
			if (!clearSent && ms >= clear) {
				clearSent = true;
				props.onclear?.();
			}
			if (ms >= end) props.oncomplete();
			else raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

<Graphics zIndex={100} draw={paint} />
