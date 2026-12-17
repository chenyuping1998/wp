<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { seededRandom } from '../game/seeded';

	const props: { tier: number; clock: number; sinceTier: number; alpha: number } = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const unit = $derived(Math.max(canvas.width, canvas.height) / 1920);
	const ore = ['bbH1', 'bbL1', 'bbL2', 'bbL3', 'bbL4'];
	const specs = [
		{ count: 14, fall: 5.9, size: 22, opacity: 0.62 },
		{ count: 14, fall: 4.6, size: 30, opacity: 0.72 },
		{ count: 18, fall: 3.8, size: 39, opacity: 0.83 },
		{ count: 22, fall: 3.1, size: 47, opacity: 0.95 },
	];
	const random = seededRandom(6587);
	const layers = specs.map((spec) => ({
		...spec,
		pieces: Array.from({ length: spec.count }, (_, i) => ({
			key: ore[Math.floor(random() * ore.length)],
			lane: (i + random()) / spec.count,
			phase: random(),
			width: spec.size * (0.74 + random() * 0.51),
			fall: spec.fall * (0.82 + random() * 0.36),
			drift: (random() - 0.5) * 0.15,
			spin: (random() - 0.5) * 2.4,
		})),
	}));
	const wrap = (n: number) => ((n % 1) + 1) % 1;
</script>

<Container label="mine-ore-rain" alpha={props.alpha}>
	{#each layers.slice(0, props.tier + 1) as layer, depth (depth)}
		<Container label={'mine-ore-layer-' + depth} alpha={layer.opacity * (depth === props.tier ? Math.min(1, props.sinceTier * 4) : 1)}>
			{#each layer.pieces as piece, i (i)}
				{@const u = wrap(props.clock / piece.fall + piece.phase)}
				{@const lane = piece.lane + piece.drift * u}
				{@const turn = Math.round((piece.phase * 6.28 + u * piece.spin) / (Math.PI / 2)) * Math.PI / 2}
				<Sprite
					key={piece.key}
					anchor={0.5}
					x={Math.round(lane * canvas.width)}
					y={Math.round((u * 1.16 - 0.08) * canvas.height)}
					width={Math.round(piece.width * unit)}
					height={Math.round(piece.width * unit)}
					rotation={turn}
					roundPixels
				/>
			{/each}
		</Container>
	{/each}
</Container>
