<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';

	/** Feathers, streamers, blank notes and tokens come down over a big win or a feature's total: painted, turning, never the same two next to each other. */
	const props: { count?: number; on?: boolean; behind?: boolean } = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const unit = $derived(Math.max(canvas.width / 1920, canvas.height / 1080));

	const KINDS = ['swFall_feather', 'swFall_ribbon', 'swFall_note', 'swFall_token'] as const;
	const VARIANTS = [6, 4, 4, 4];
	const hash = (n: number) => {
		const v = Math.sin(n * 127.1 + 311.7) * 43758.5453;
		return v - Math.floor(v);
	};
	const pieces = Array.from({ length: 64 }, (_, i) => {
		const kind = [0, 1, 0, 2, 0, 3, 1, 2][i % 8];
		return {
			key: `${KINDS[kind]}${1 + Math.floor(hash(i * 3.3) * VARIANTS[kind])}`,
			x: hash(i * 1.7),
			delay: hash(i * 2.9) * 2.6,
			/** heavier things fall faster */
			seconds: [4.6, 3.8, 3.4, 2.6][kind] * (0.85 + 0.4 * hash(i * 5.1)),
			sway: 30 + 60 * hash(i * 7.7),
			turn: (hash(i * 9.1) - 0.5) * 5,
			size: 60 + 44 * hash(i * 4.3),
			phase: hash(i * 6.1) * Math.PI * 2,
		};
	});
	const shown = $derived(pieces.slice(0, Math.min(pieces.length, props.count ?? 28)));

	let t = $state(0);
	/** when the last piece may enter; those in the air still come down */
	let stoppedAt = $state(Infinity);
	$effect(() => {
		if (props.on === false && stoppedAt === Infinity) stoppedAt = t;
	});
	onMount(() => {
		const start = performance.now();
		let raf = requestAnimationFrame(function tick(now) {
			t = Math.max(0, now - start) / 1000;
			raf = requestAnimationFrame(tick);
		});
		return () => cancelAnimationFrame(raf);
	});
</script>

<Container>
	{#each shown as piece, i (i)}
		{@const age = t - piece.delay}
		{@const round = Math.floor(age / piece.seconds)}
		{@const u = age / piece.seconds - round}
		{#if age > 0 && piece.delay + round * piece.seconds < stoppedAt}
			<Sprite
				key={piece.key}
				anchor={0.5}
				x={((piece.x + round * 0.37) % 1) * canvas.width + Math.sin(age * 1.8 + piece.phase) * piece.sway * unit}
				y={(-0.08 + 1.18 * u) * canvas.height}
				width={piece.size * unit}
				height={piece.size * unit * Math.max(0.25, Math.abs(Math.cos(age * 1.3 + piece.phase)))}
				rotation={piece.turn * age * 0.5}
				alpha={Math.min(1, u * 12, (1 - u) * 6)}
			/>
		{/if}
	{/each}
</Container>
