<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import symbolManifest from '../game/artBriefSymbols.json';

	// One-shot celebration burst (big win, scatter trigger, free-game intro, entry reveal).
	//
	// Round 38 (11-27): each game throws its OWN matter (user: no two games the same effect; and no little
	// star particles or hard rings — the old burst was additive fxStar sparks round two vector rings, the same
	// in all three). A soft central flash in the theme's light, then:
	//   spray    wet paint drops in the three paint colours, a gloss on each, falling hard
	//   gallery  gold-leaf flakes (Effekseer CC0 Glass chip, tinted) that tumble and flutter down
	//   fjord    ice shards (Effekseer CC0 Crystal) flung out and spinning, a cold additive glint
	type Props = {
		x?: number;
		y?: number;
		// overall size multiplier — 1 fits one symbol cell
		scale?: number;
		delay?: number;
		// kept for callers; the theme now decides the matter
		flavour?: 'gold' | 'neon';
		oncomplete?: () => void;
	};

	const props: Props = $props();
	const THEME = (symbolManifest as { theme?: string }).theme ?? 'spray';

	const DURATION = 900;
	const FLASH = ({ spray: 0xffb0d0, gallery: 0xffe9a8, fjord: 0xcfefff } as Record<string, number>)[THEME] ?? 0xffe9a8;
	const COLORS: Record<string, number[]> = {
		spray: [0xff4f8b, 0x2ec4e6, 0xffd23f],
		gallery: [0xf2c45a, 0xffe08a, 0xd9a43a, 0xfff0c0],
		fjord: [0xe4f6ff, 0xbfe6ff, 0x9fd0ff],
	};
	const palette = COLORS[THEME] ?? COLORS.spray;

	type Bit = { angle: number; speed: number; size: number; life: number; color: number; spin: number; delay: number; flutter: number };

	const COUNT = THEME === 'gallery' ? 16 : 13;
	const bits: Bit[] = Array.from({ length: COUNT }, (_, i) => ({
		angle: (i / COUNT) * Math.PI * 2 + (Math.random() - 0.5) * 0.5,
		speed: (THEME === 'gallery' ? 110 : 160) + Math.random() * 120,
		size: (THEME === 'spray' ? 14 : THEME === 'gallery' ? 26 : 30) + Math.random() * 14,
		life: (THEME === 'gallery' ? 0.75 : 0.55) + Math.random() * 0.3,
		color: palette[i % palette.length],
		spin: (Math.random() - 0.5) * (THEME === 'fjord' ? 9 : 6),
		delay: Math.random() * 0.09,
		flutter: 5 + Math.random() * 6,
	}));

	let t = $state(-1); // -1 = waiting out the delay

	onMount(() => {
		let raf = 0;
		let start = 0;
		const tick = (now: number) => {
			if (!start) start = now + (props.delay ?? 0);
			const elapsed = now - start;
			t = elapsed < 0 ? -1 : Math.min(1, elapsed / DURATION);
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

	const bitState = (bit: Bit, time: number) => {
		const s = props.scale ?? 1;
		const seconds = Math.max(0, (time * DURATION) / 1000 - bit.delay);
		const p = seconds / bit.life;
		if (p <= 0 || p >= 1) return null;
		// paint is heavy, leaf drifts (air drag), ice flies straight and drops
		const drag = THEME === 'gallery' ? 1 - Math.exp(-seconds * 3.2) : 1;
		const dist = THEME === 'gallery' ? (bit.speed / 3.2) * drag * s : bit.speed * seconds * s;
		const gravity = THEME === 'spray' ? 300 : THEME === 'gallery' ? 70 : 160;
		return {
			x: Math.cos(bit.angle) * dist + (THEME === 'gallery' ? Math.sin(seconds * bit.flutter) * 10 * s : 0),
			y: Math.sin(bit.angle) * dist + gravity * seconds * seconds * s,
			size: bit.size * s * (1 - p * (THEME === 'spray' ? 0.45 : 0.3)),
			rot: bit.angle + bit.spin * seconds,
			// a gold leaf turns over as it falls: its width breathes through zero
			flip: THEME === 'gallery' ? Math.max(0.15, Math.abs(Math.cos(seconds * bit.flutter))) : 1,
			alpha: p < 0.1 ? p / 0.1 : 1 - ((p - 0.1) / 0.9) ** 1.4,
		};
	};

	// paint drops: a round drop with a little wet gloss on its upper left
	const drawDrops = (g: PixiGraphics) => {
		g.clear();
		if (t < 0 || t >= 1 || THEME !== 'spray') return;
		for (const bit of bits) {
			const st = bitState(bit, t);
			if (!st) continue;
			const r = st.size * 0.5;
			g.circle(st.x, st.y, r);
			g.fill({ color: bit.color, alpha: st.alpha });
			g.circle(st.x - r * 0.3, st.y - r * 0.32, r * 0.28);
			g.fill({ color: 0xffffff, alpha: 0.55 * st.alpha });
		}
	};
</script>

<Container x={props.x ?? 0} y={props.y ?? 0}>
	{#if t >= 0 && t < 1}
		<!-- soft central flash in the theme's light (no rings) -->
		<Sprite
			key="fxGlow"
			anchor={0.5}
			tint={FLASH}
			blendMode="add"
			width={150 * (props.scale ?? 1) * easeOut(Math.min(1, t * 3))}
			height={150 * (props.scale ?? 1) * easeOut(Math.min(1, t * 3))}
			alpha={(1 - t) ** 1.6}
		/>
		{#if THEME === 'spray'}
			<Graphics draw={drawDrops} />
		{:else}
			{#each bits as bit, index (index)}
				{@const st = bitState(bit, t)}
				{#if st}
					<Sprite
						key={THEME === 'gallery' ? 'efkFlake' : 'efkCrystal'}
						anchor={0.5}
						x={st.x}
						y={st.y}
						rotation={st.rot}
						tint={bit.color}
						blendMode={THEME === 'fjord' ? 'add' : 'normal'}
						width={st.size * st.flip}
						height={st.size * (THEME === 'fjord' ? 2 : 0.66)}
						alpha={st.alpha}
					/>
				{/if}
			{/each}
		{/if}
	{/if}
</Container>
