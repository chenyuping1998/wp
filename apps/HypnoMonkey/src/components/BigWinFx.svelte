<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import FxBurst from './FxBurst.svelte';

	// Ambient bed under a big-win presentation: the painted red-and-cream ray burst turning slowly (12-09 kit,
	// design/art-1209/install/build_fx.py), painted confetti falling, drifting bokeh and celebration bursts
	// popping around the plaque.
	type Props = {
		x?: number;
		y?: number;
		radius?: number;
		// higher tiers burst more often and glow hotter
		intensity?: number;
	};

	const props: Props = $props();
	const radius = $derived(props.radius ?? 520);
	const intensity = $derived(props.intensity ?? 1);

	let rotation = $state(0);
	let pulse = $state(0);
	let moteDrift = $state(0);
	let bursts = $state<{ id: number; x: number; y: number; scale: number }[]>([]);
	let nextBurstId = 0;

	// soft bokeh reusing the glow texture, tinted per mote
	const BOKEH_COLORS = [0xffd75e, 0xfff7d1, 0xd9e88a, 0xffb04a];
	const motes = Array.from({ length: 14 }, (_, i) => ({
		x: (Math.random() - 0.5) * 1200,
		y: (Math.random() - 0.6) * 880,
		size: 46 + Math.random() * 110,
		color: BOKEH_COLORS[i % BOKEH_COLORS.length],
		phase: Math.random() * Math.PI * 2,
		speed: 0.6 + Math.random() * 0.5,
	}));

	// painted confetti: each piece falls its own lane on a loop, swaying and turning
	let fall = $state(0);
	const confetti = Array.from({ length: 26 }, (_, i) => ({
		key: `fxConfetti${(i % 4) + 1}`,
		lane: ((i * 0.6180339887) % 1) * 2 - 1,
		offset: (i * 0.3819660113) % 1,
		speed: 0.16 + ((i * 7) % 5) * 0.022,
		size: 26 + ((i * 5) % 4) * 7,
		spin: (i % 2 ? 1 : -1) * (1.2 + ((i * 3) % 5) * 0.35),
		sway: 0.5 + ((i * 11) % 7) * 0.1,
	}));

	onMount(() => {
		const media = matchMedia('(prefers-reduced-motion: reduce)');
		let raf = 0, last = performance.now(), elapsed = 0, sinceBurst = 0;
		const tick = (now: number) => {
			const dt = Math.max(0, Math.min(100, now - last)); last = now;
			if (!document.hidden && !media.matches) {
			elapsed += dt; sinceBurst += dt;
			rotation += .0045 * dt / 16;
			moteDrift += .0016 * dt / 16;
			fall = elapsed / 1000;
			pulse = .5 + .5 * Math.sin(elapsed / 420);
			if (sinceBurst >= 700 / intensity) {
				sinceBurst = 0;
			bursts = [
				...bursts.slice(-5),
				{
					id: nextBurstId++,
					x: (Math.random() - 0.5) * radius * 1.1,
					y: (Math.random() - 0.55) * radius * 0.75,
					scale: 0.55 + Math.random() * 0.5,
				},
			];
			}
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

</script>

<Container x={props.x ?? 0} y={props.y ?? 0}>
	<!-- vignette first: deepens the edges so the plaque reads with more depth -->
	<Sprite key="fxVignette" anchor={0.5} width={radius * 3.4} height={radius * 3.4} alpha={0.85} />
	<Container rotation={moteDrift}>
		{#each motes as mote, index (index)}
			<Sprite
				key="fxGlow"
				anchor={0.5}
				x={mote.x}
				y={mote.y}
				tint={mote.color}
				blendMode="add"
				width={mote.size}
				height={mote.size}
				alpha={0.12 + 0.1 * Math.sin(pulse * 6 * mote.speed + mote.phase)}
			/>
		{/each}
	</Container>
	<!-- warm core, then the painted burst turning behind the plaque -->
	<Sprite key="fxGlow" anchor={0.5} tint={0xffe9a8} blendMode="add" width={radius * 2.2} height={radius * 2.2} alpha={Math.min(1, (0.3 + 0.15 * pulse) * intensity)} />
	<Container {rotation} scale={1 + 0.03 * pulse}>
		<Sprite key="fxRayBurst" anchor={0.5} width={radius * 1.45} height={radius * 1.45} alpha={0.92} />
	</Container>
	{#each confetti as piece, index (index)}
		{@const t = (fall * piece.speed + piece.offset) % 1}
		<Sprite
			key={piece.key}
			anchor={0.5}
			x={piece.lane * radius * 1.25 + Math.sin(fall * piece.sway * 2 + index) * 26}
			y={(t * 2.3 - 1.15) * radius}
			rotation={fall * piece.spin + index}
			width={piece.size}
			height={piece.size}
			alpha={Math.min(1, t * 8, (1 - t) * 8)}
		/>
	{/each}
	{#each bursts as burst (burst.id)}
		<FxBurst x={burst.x} y={burst.y} scale={burst.scale} />
	{/each}
</Container>
