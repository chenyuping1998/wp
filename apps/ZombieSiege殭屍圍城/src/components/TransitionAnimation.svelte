<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { featureScaled } from '../game/timeScale';
	import { outputLagMs } from '../game/audioClock';
	import { TRANSITION_MS } from '../game/transitionFlag';

	/**
	 * The shop's roller shutter: it rattles down over the screen, slat by slat, bounces once on the ground, and is hauled
	 * up again. Everything steps on one pixel grid. `onblack` when it is down, `onclear` as it starts to go up.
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
		// down: gathering, then a bounce of three px; up: hauled in even pulls
		const shut = ms < enter ? (ms / enter) ** 2 : ms < clear ? 1 : 1 - Math.min(1, Math.floor(((ms - clear) / (end - clear)) * 14) / 14);
		const knock = ms >= enter && ms < enter + 45 ? 3 : ms >= enter + 45 && ms < enter + 90 ? 1 : 0;
		const bottom = Math.round(tall * shut) - knock;
		if (bottom <= 0) return;
		const box = (x: number, y: number, w: number, h: number, color: number) => {
			const top = Math.max(0, y);
			const end = Math.min(tall + 4, y + h);
			if (end > top) g.rect(x * k, top * k, w * k, (end - top) * k).fill(color);
		};
		if (knock) box(0, bottom, wide, knock, 0x1c0618);
		// slats, counted from the bottom rail so they ride with it
		for (let y = bottom - 14; y > -12; y -= 12) {
			box(0, y, wide, 12, 0x4a4556);
			box(0, y, wide, 2, 0x596b83);
			box(0, y + 9, wide, 2, 0x2e2436);
			box(0, y + 11, wide, 1, 0x1c0618);
		}
		// the painted warning band, and the bottom rail
		for (let x = -12; x < wide; x += 24) for (let i = 0; i < 12; i++) box(x + i, bottom - 26 + i, 12, 1, 0xfdcb25);
		box(0, bottom - 27, wide, 1, 0x1c0618);
		box(0, bottom - 14, wide, 1, 0x1c0618);
		box(0, bottom - 13, wide, 13, 0x596b83);
		box(0, bottom - 13, wide, 2, 0xa3b0cd);
		box(0, bottom - 1, wide, 1, 0x1c0618);
		for (let x = Math.round(wide / 2) - 12; x < Math.round(wide / 2) + 12; x++) box(x, bottom - 8, 1, 4, 0x1c0618);
	};

	onMount(() => {
		let black = false;
		let clearSent = false;
		let raf = 0;
		// that much quicker, and the slam is heard as the shutter is down
		context.eventEmitter.broadcast({ type: 'soundNeonZap', rate: TRANSITION_MS.in / Math.max(enter * 0.7, enter - outputLagMs()) });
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
