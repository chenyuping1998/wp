<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { easeOut } from '../game/animate';

	/** Flakes knocked loose by something that lands: out from (0, 0) and down, over `seconds`. `since` = seconds since the blow. */
	const props: { since: number; seconds: number; count: number; /** how far they get, across and up */ reach: { x: number; y: number }; size: number; leaves?: boolean } = $props();
	const FLAKES = Array.from({ length: 48 }, (_, i) => ({
		n: i,
		/** evenly round, whatever the count is */
		off: 0.45 * Math.sin(i * 5.3),
		far: 0.7 + 0.45 * Math.abs(Math.sin(i * 2.1)),
		turn: 4 * Math.sin(i * 3.7),
		big: 0.75 + 0.5 * Math.abs(Math.sin(i * 1.3)),
	}));
	const u = $derived(props.since / props.seconds);
	const shown = $derived(FLAKES.slice(0, Math.min(FLAKES.length, props.count)));
</script>

<Container>
	{#if u < 1}
		{#each shown as { n, off, far, turn, big } (n)}
			{@const angle = ((n + off) / shown.length) * Math.PI * 2}
			<Sprite
				key={props.leaves && n % 2 ? `maFly_leaf${1 + (n % 4)}` : `maFly_flake${1 + (n % 6)}`}
				anchor={0.5}
				x={Math.cos(angle) * far * props.reach.x * easeOut(u)}
				y={Math.sin(angle) * far * props.reach.y * easeOut(u) + props.reach.y * 0.45 * u * u}
				width={props.size * big}
				height={props.size * big}
				rotation={turn * u}
				alpha={Math.min(1, (1 - u) * 2.4)}
			/>
		{/each}
	{/if}
</Container>
