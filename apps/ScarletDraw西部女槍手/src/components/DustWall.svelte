<script lang="ts">
	// The sandstorm that carries one scene into the next: a wall of dust wider than the screen runs across it. At p 0 it
	// waits outside one edge, between .42 and .58 it covers the whole canvas, at 1 it has left by the other edge.
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import Cel from './Cel.svelte';

	const props: { w: number; h: number; p: number; flip?: boolean; tint?: number; sand?: number; time: number } = $props();
	const ROWS = 3, COLS = 8;
	const cell = $derived(props.h * 0.56);
	const body = $derived(props.w * 1.3);
	const stepX = $derived(body / (COLS - 1));
	// the centre of the body: outside -> covering -> outside
	const reach = $derived(props.w / 2 + body / 2 + cell);
	const x = $derived.by(() => {
		const q = Math.max(0, Math.min(1, props.p));
		const slow = q < 0.42 ? -1 + q / 0.42 : q > 0.58 ? (q - 0.58) / 0.42 : 0;
		const s = Math.sign(slow) * Math.abs(slow) ** 1.35;
		return props.w / 2 + s * reach * (props.flip ? -1 : 1);
	});
	const tiles = Array.from({ length: ROWS * COLS }, (_, i) => ({ i, col: i % COLS, row: Math.floor(i / COLS) }));
	// what the storm has picked up off the street, blowing past in front of it: near things large and fast, far ones small
	const CARGO = [
		{ key: 'sdTumbleweed', at: 0.1, y: 0.68, size: 0.36, speed: 1.9, spin: 9 },
		{ key: 'gbB1', at: 0.2, y: 0.24, size: 0.17, speed: 2.3, spin: 5 },
		{ key: 'sdTumbleweed', at: 0.3, y: 0.38, size: 0.17, speed: 1.6, spin: 12 },
		{ key: 'gbB2', at: 0.36, y: 0.56, size: 0.24, speed: 2.5, spin: -6 },
		{ key: 'gbB1', at: 0.44, y: 0.82, size: 0.15, speed: 2.1, spin: 7 },
		{ key: 'sdTumbleweed', at: 0.48, y: 0.74, size: 0.27, speed: 2, spin: 10 },
	];
	const cargo = $derived(CARGO.map((c) => {
		const t = (props.p - c.at) * c.speed, side = props.flip ? -1 : 1;
		return { ...c, t, px: props.w * (0.5 + side * (-0.72 + 1.44 * t)), py: props.h * (c.y - 0.13 * Math.abs(Math.sin(t * 7 + c.at * 20))), fold: c.key === 'sdTumbleweed' ? 1 : Math.cos(t * 9 + c.at * 11) };
	}).filter((c) => c.t > 0 && c.t < 1));
</script>

{#if props.p > 0 && props.p < 1}
	<Container {x} scale={{ x: props.flip ? -1 : 1, y: 1 }}>
		<Graphics draw={(g) => {
			g.clear();
			const c = props.sand ?? 0xb9662c;
			for (let n = 0; n < 4; n++) g.rect(-body / 2 + (n - 1) * cell * 0.1, -4, body - 2 * (n - 1) * cell * 0.1, props.h + 8).fill({ color: c, alpha: n === 3 ? 1 : 0.22 });
		}} />
		{#each tiles as s (s.i)}
			{@const edge = s.col === 0 || s.col === COLS - 1}
			{@const roll = Math.sin(props.time * 2.4 + s.i * 1.7)}
			<Cel key="sdDustWall" frame={edge ? 3 + ((Math.floor(props.time * 14) + s.i) % 2) : 6 + ((s.i + Math.floor(props.time * 9)) % 3)}
				x={-body / 2 + s.col * stepX + (s.row % 2 ? 0.14 : -0.08) * cell * (edge ? 1 : 1.4)}
				y={props.h * (s.row + 0.5) / ROWS + roll * cell * 0.04}
				width={cell * (edge ? 1.3 : 1.22)} height={cell * (1.1 + 0.05 * roll)} flip={s.col === 0 || (!edge && s.i % 3 === 1)}
				flipY={!edge && s.i % 2 === 1} tint={props.tint ?? 0xffffff} />
		{/each}
	</Container>
	{#each cargo as c (`${c.key}${c.at}`)}
		<!-- dark against the sand: it is between us and the storm -->
		{#each [2, 1, 0] as n (n)}
			<Sprite key={c.key} anchor={0.5} x={c.px - (props.flip ? -1 : 1) * n * props.h * 0.035} y={c.py} width={props.h * c.size * Math.max(0.14, Math.abs(c.fold))} height={props.h * c.size}
				rotation={(props.flip ? -1 : 1) * (c.t * c.spin - n * 0.12)} tint={c.key === 'sdTumbleweed' ? 0x7a4a2c : 0xb08a62} alpha={n ? 0.16 : 0.95} />
		{/each}
	{/each}
{/if}
