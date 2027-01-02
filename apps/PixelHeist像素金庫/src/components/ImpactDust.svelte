<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics } from 'pixi-svelte';
	import type { Graphics as Pen } from 'pixi.js';
	import { BOARD_ART_DOT as U, BOARD_SIZES } from '../game/constants';
	import { pixelPen } from '../game/heistFx';

	type Props = {
		x: number;
		reel: number;
		turbo: boolean;
		heavy: boolean;
		oncomplete: () => void;
	};
	const props: Props = $props();
	const height = BOARD_SIZES.height / U;
	let t = $state(0);

	onMount(() => {
		let raf = 0;
		const duration = props.turbo ? 210 : 340;
		const start = performance.now();
		const tick = (now: number) => {
			t = Math.max(0, Math.min(1, (now - start) / duration));
			if (t >= 1) props.oncomplete();
			else raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const draw = (g: Pen) => {
		g.clear();
		if (t >= 1) return;
		const box = pixelPen(g, U);
		const chrome = props.heavy ? 0xfedd23 : 0xbdc2d9;
		const trim = props.heavy ? 0xfd7c13 : 0x49e7fb;
		const cel = Math.floor(t * 10);
		for (const side of [-1, 1]) {
			// The two end stops kick inward, then the panel sheds a short
			// glint along its rails. Leave the 60-dot artwork clear.
			if (cel < 8) {
				const notch = cel < 2 ? 7 : cel < 4 ? 4 : 2;
				const x = side < 0 ? -31 : 32 - notch;
				for (const y of [0, height - 2]) {
					box(x, y, notch, 2, chrome);
					box(side < 0 ? x : x + notch - 2, y === 0 ? 2 : height - 6, 2, 4, trim);
				}
				const streak = Math.round((height / 2 - 10) * (1 - (1 - t) ** 3));
				const edge = side < 0 ? -32 : 31;
				box(edge, streak + 4, 1, 8, chrome);
				box(edge, height - streak - 12, 1, 8, trim);
			}
			for (let i = 0; i < (props.heavy ? 5 : 3); i++) {
				const seed = (props.reel * 7 + i * 3) % 8;
				const travel = Math.round((1 - (1 - t) ** 2) * (12 + seed * 2));
				const y = height - 3 - Math.round(t * (28 + i * 6) - 24 * t * t);
				const size = cel < 3 ? 3 : cel < 7 ? 2 : 1;
				box(side * (10 + travel) - 1, y, size + 1, size, i % 2 ? chrome : trim);
			}
		}
	};
</script>

<Container label="reel-brake" x={props.x} eventMode="none">
	<Graphics {draw} />
</Container>
