<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import symbolManifest from '../game/artBriefSymbols.json';
	import FxSheet from './FxSheet.svelte';

	// Reel-stop impact: a low, wide cone of sandy dust hugging the floor. Reads
	// as weight landing, not as a celebration — hence the flat fan and the
	// squashed floor flash.
	type Props = {
		x?: number;
		y?: number;
		widthScale?: number;
		heavy?: boolean;
		fast?: boolean;
		oncomplete?: () => void;
	};

	const props: Props = $props();

	// 360 -> 520 ms: the toon puffs (round 42) need the time to burst and erode
	const duration = props.fast ? 290 : props.heavy ? 430 : 680;
	// round 39 (11-27): each game's own floor (it was the template's desert sand in all three) — Spray Monkey:
	// street grit that kicks up and falls back; Gallery Night: marble dust; Fjord Saga: powder snow that lifts
	// and hangs a moment longer
	const THEME = (symbolManifest as { theme?: string }).theme ?? 'gallery';
	const DUST_COLORS = (
		{ spray: [0xa8a0b8, 0x8a8298, 0xc8c0d6], gallery: [0xd9c9a0, 0xe8dcb8, 0xc2ae82], fjord: [0xf2faff, 0xdcefff, 0xffffff] } as Record<string, number[]>
	)[THEME] ?? [0xd9c9a0, 0xe8dcb8, 0xc2ae82];
	const FLOOR = ({ spray: 0xc8c0d6, gallery: 0xe8dcb8, fjord: 0xe4f4ff } as Record<string, number>)[THEME] ?? 0xe8dcb8;

	type Puff = { angle: number; speed: number; size: number; color: number };

	const puffs: Puff[] = Array.from({ length: 8 }, (_, i) => {
		const side = i % 2 === 0 ? 1 : -1;
		return {
			angle: -Math.PI / 2 + side * (0.75 + Math.random() * 0.65),
			speed: 120 + Math.random() * 110,
			size: 14 + Math.random() * 16,
			color: DUST_COLORS[i % DUST_COLORS.length],
		};
	});

	let t = $state(0);

	onMount(() => {
		let raf = 0;
		let start = 0;
		const tick = (now: number) => {
			if (!start) start = now;
			t = Math.min(1, (now - start) / duration);
			if (t >= 1) {
				props.oncomplete?.();
				return;
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const easeOut = (p: number) => 1 - (1 - p) ** 3;

	const puffState = (puff: Puff) => {
		const dist = puff.speed * easeOut(t) * 0.32;
		// grit falls back under its weight (a little past the line); snow keeps lifting
		const lift = THEME === 'spray' ? 55 * t * t : THEME === 'fjord' ? -14 * t : 0;
		return {
			x: Math.cos(puff.angle) * dist,
			// the floor blocks downward motion: clamp above the impact line
			y: Math.min(THEME === 'spray' ? 12 : 0, Math.sin(puff.angle) * dist + lift) - 4,
			size: puff.size * (1 - t * 0.4),
			alpha: (1 - t) ** 1.4 * 0.85,
		};
	};
	// A short kick of colored flecks at the frame lip. Gravity settles the
	// flecks before the paylines get their turn.
	const drawPaint = (g: PixiGraphics) => {
		const age = t * duration / 215;
		if (age >= 1) return;
		for (let i = 0; i < 7; i++) {
			const side = i % 2 ? -1 : 1;
			const x = (i - 3) * 11 + side * age * (24 + i * 3);
			const y = -3 - (40 + (i % 3) * 15) * age + 36 * age * age;
			const trail = 2 + (1 - age) * 6;
			g.moveTo(x - side * trail, y + 2).lineTo(x, y).stroke({
				width: 1.8 + (i % 3) * 0.65,
				cap: 'round',
				color: i % 3 ? 0xff71a5 : 0x74f6e4,
				alpha: (1 - age) ** 1.4 * 0.88,
			});
		}
	};
</script>

<Container label="reel-impact-dust" x={props.x ?? 0} y={props.y ?? 0} scale={{ x: props.widthScale ?? 1, y: 1 }}>
	{#if t < 1}
		<!-- squashed floor flash -->
		<Sprite
			key="fxGlow"
			anchor={0.5}
			y={-6}
			tint={FLOOR}
			blendMode="add"
			width={130 * easeOut(Math.min(1, t * 2.5))}
			height={34 * easeOut(Math.min(1, t * 2.5))}
			alpha={(1 - t) ** 1.5 * 0.7}
		/>
		<!-- round 42 (user: the smoke looked odd): stylized toon puffs — cloud lobes in two cel tones that burst
		     and erode away (Blender, render_cover_reveal.py toonsmoke) — instead of soft glow dots; every other
		     one, at a little under three times the old dot size -->
		{#each puffs.filter((_, i) => i % 2 === 0) as puff, index (index)}
			{@const state = puffState(puff)}
			<!-- each its own beat (staggered 50 ms), turning away from the impact as it rises -->
			{@const lt = Math.min(1, Math.max(0, (t - index * 0.09) / 0.85))}
			{#if lt > 0 && lt < 1}
				<FxSheet stem="toon_smoke" frames={16} px={256} t={lt} size={state.size * (2.4 + 0.9 * lt)} x={state.x * (1 + 0.5 * lt)} y={state.y - state.size * (0.6 + 0.8 * lt)} rotation={(state.x < 0 ? -1 : 1) * 0.8 * lt} tint={puff.color} />
			{/if}
		{/each}
		{#if props.heavy}<Graphics label="reel-impact-paint" draw={drawPaint} />{/if}
	{/if}
</Container>
