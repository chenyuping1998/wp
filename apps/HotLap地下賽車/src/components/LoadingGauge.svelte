<script lang="ts">
	/** The loader as a rev counter (HOT LAP, 2026-12-22): the needle climbs with the load and shivers near the red. */
	import { onMount } from 'svelte';
	import { Container, Graphics, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BODY_FONT, GAME_FONT } from '../game/fonts';

	const props: { progress: number; label: string; reducedMotion?: boolean; x: number; y: number; scale?: number } = $props();
	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		const id = setInterval(() => { if (!document.hidden) t = (performance.now() - start) / 1000; }, 33);
		return () => clearInterval(id);
	});
	const p = $derived(Math.max(0, Math.min(1, props.progress / 100)));
	const R = 66, A0 = Math.PI * .8, SWEEP = Math.PI * 1.4;
	function dial(g: PixiGraphics) {
		g.clear();
		g.circle(0, 0, R + 9).fill({ color: 0x15171b }).stroke({ color: 0xaab2ba, width: 4 });
		g.circle(0, 0, R + 3).stroke({ color: 0x3c424b, width: 2 });
		// the band: orange to 80 %, red beyond, dark ahead of the needle
		for (let i = 0; i < 40; i++) {
			const a = A0 + SWEEP * (i / 40), lit = i / 40 < p;
			g.moveTo(Math.cos(a) * (R - 5), Math.sin(a) * (R - 5)).arc(0, 0, R - 5, a, a + (SWEEP / 40) * .72)
				.stroke({ color: lit ? (i >= 32 ? 0xff2a1f : 0xff8a26) : i >= 32 ? 0x57201c : 0x343a42, width: 9 });
		}
		for (let i = 0; i <= 8; i++) {
			const a = A0 + SWEEP * (i / 8);
			g.moveTo(Math.cos(a) * (R - 14), Math.sin(a) * (R - 14)).lineTo(Math.cos(a) * (R - 24), Math.sin(a) * (R - 24)).stroke({ color: 0xe8ecef, width: 2.5 });
		}
		const shiver = props.reducedMotion ? 0 : Math.sin(t * 31) * .012 * (p > .7 ? 2 : 1);
		const a = A0 + SWEEP * p + shiver, c = Math.cos(a), s = Math.sin(a);
		g.poly([c * (R - 9), s * (R - 9), -s * 4 - c * 12, c * 4 - s * 12, s * 4 - c * 12, -c * 4 - s * 12]).fill({ color: 0xff4a1c });
		g.circle(0, 0, 9).fill({ color: 0xd5dbe0 }).stroke({ color: 0x15171b, width: 3 });
	}
</script>

<Container x={props.x} y={props.y} scale={props.scale ?? 1}>
	<Graphics draw={dial} />
	<Text anchor={0.5} y={R * .58} text={`${Math.round(props.progress)}`} style={{ fontFamily: GAME_FONT, fontSize: 24, fill: 0xffffff }} />
	<Text anchor={0.5} y={R + 32} text={props.label}
		style={{ fontFamily: BODY_FONT, fontSize: 15, fontWeight: '800', letterSpacing: 2.5, fill: 0xffb066, dropShadow: { color: 0x000000, alpha: 0.8, blur: 4, angle: Math.PI / 2, distance: 2 } }} />
</Container>
