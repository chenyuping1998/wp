<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	// One-shot celebration burst: central flash and a spray of additive sparks,
	// with painted show chips (the board's chip art, pearl_t1..t5) tumbling out
	// of the 'paper' bursts. Every element is a painted texture, so it reads as
	// light and props rather than as vector shapes (house-rules A21, 12-13: the
	// chips were code-drawn rects with an ink stroke).
	type Props = {
		x?: number;
		y?: number;
		// overall size multiplier — 1 fits one symbol cell
		scale?: number;
		delay?: number;
		// 'gold' celebration vs 'paper' (show chips mixed in) for blasts
		flavour?: 'gold' | 'paper';
		oncomplete?: () => void;
	};

	const props: Props = $props();

	const DURATION = 850;
	const GOLD = [0xffd75e, 0xfff7d1, 0xffb04a, 0xffe98a];
	// the show's palette for the sparks between the chips: coral, champagne-white, turquoise, champagne
	const PAPER = [0xf2785c, 0xfff3dc, 0x1fb5b0, 0xe6cf9a];
	// the chip art (assets.ts watchT1..watchT5 = dragonArt/pearl_t1..t5.webp): turquoise, coral, navy-and-red, turquoise-and-gold, chrome
	const CHIP_KEYS = ['watchT2', 'watchT3', 'watchT5', 'watchT4', 'watchT1'];
	// the chip's centre in its 512 px texture (the art sits low in the square)
	const CHIP_ANCHOR = { x: 0.5, y: 300 / 512 };

	type Spark = {
		angle: number;
		speed: number;
		size: number;
		life: number;
		color: number;
		spin: number;
		chip: string | null;
		// a chip tumbles end over end: its width follows cos(flip)
		flipRate: number;
		// per-spark stagger breaks the mechanical all-at-once look
		delay: number;
	};

	const sparks: Spark[] = Array.from({ length: 12 }, (_, i) => ({
		angle: (i / 12) * Math.PI * 2 + (Math.random() - 0.5) * 0.5,
		speed: 150 + Math.random() * 130,
		size: 26 + Math.random() * 26,
		life: 0.55 + Math.random() * 0.3,
		color: (props.flavour === 'paper' ? PAPER : GOLD)[i % 4],
		spin: (Math.random() - 0.5) * 6,
		chip: props.flavour === 'paper' && i % 3 === 0 ? CHIP_KEYS[(i / 3) % CHIP_KEYS.length] : null,
		flipRate: (6 + Math.random() * 5) * (Math.random() < 0.5 ? -1 : 1),
		delay: Math.random() * 0.09,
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

	const sparkState = (spark: Spark, time: number) => {
		const s = props.scale ?? 1;
		const seconds = Math.max(0, (time * DURATION) / 1000 - spark.delay);
		const p = seconds / spark.life;
		if (p <= 0 || p >= 1) return null;
		const dist = spark.speed * seconds * s;
		return {
			x: Math.cos(spark.angle) * dist,
			// gravity pulls the spray back down
			y: Math.sin(spark.angle) * dist + 130 * seconds * seconds * s,
			size: spark.size * s * (1 - p * 0.6),
			rot: spark.angle + spark.spin * seconds,
			// edge-on a chip keeps a sliver of its rim, never a hairline
			flip: Math.max(0.16, Math.abs(Math.cos(spark.flipRate * seconds))),
			alpha: p < 0.12 ? p / 0.12 : 1 - (p - 0.12) / 0.88,
		};
	};
</script>

<Container x={props.x ?? 0} y={props.y ?? 0}>
	{#if t >= 0 && t < 1}
		<!-- soft central flash -->
		<Sprite
			key="fxGlow"
			anchor={0.5}
			tint={0xffe9a8}
			blendMode="add"
			width={150 * (props.scale ?? 1) * easeOut(Math.min(1, t * 3))}
			height={150 * (props.scale ?? 1) * easeOut(Math.min(1, t * 3))}
			alpha={(1 - t) ** 1.6}
		/>
		{#each sparks as spark, index (index)}
			{@const state = sparkState(spark, t)}
			{#if state}
				{#if spark.chip}
					<!-- a painted chip, its art 0.72 of the sprite: the same span the old 0.72-wide rect had -->
					<Sprite key={spark.chip} anchor={CHIP_ANCHOR} x={state.x} y={state.y} rotation={state.rot} alpha={state.alpha}
						width={state.size * state.flip} height={state.size} />
				{:else}
					<Sprite key="fxStar" anchor={.5} x={state.x} y={state.y} rotation={state.rot} tint={spark.color} blendMode="add" width={state.size} height={state.size} alpha={state.alpha}/>
				{/if}
			{/if}
		{/each}
	{/if}
</Container>
