<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { everyFrame } from '../game/frameLoop';
	import NineSliceArt from './NineSliceArt.svelte';

	// THE WIN FRAME (review 10-17). A winning cell had no frame at all — only
	// the lack of the scrim marked it. ART_BRIEF §3 asks for a mustard order
	// ring in the same ink as the symbols: a fat ink outline, a mustard band,
	// and corner ticks like a cook's pencil mark. It snaps on slightly large,
	// settles onto the tile, then breathes while the cell stays lit.
	type Props = { size: number };
	const props: Props = $props();


	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		return everyFrame(() => {
			t = (performance.now() - start) / 1000;
		});
	});

	const scale = $derived(
		t < 0.16 ? 1.22 - 0.26 * (t / 0.16) : t < 0.3 ? 0.96 + 0.06 * ((t - 0.16) / 0.14) : 1.02 + 0.012 * Math.sin((t - 0.3) * 6),
	);
	const alpha = $derived(Math.min(1, t / 0.08));


	// RUNNING SPARKS + GLINTS. 11-18 (review 4.3/9) added two beads chasing round the band and eight shards on the
	// snap, both drawn by code (circles, triangles). 2026-12-06 they are the game's own painted comic star
	// (fxStar = fx_impact_2_v2): two small stars chase round the mustard band, and four glints pop round the card
	// on their own beats (Tunnel Teller's / Hairpin Heat's fix: painted glints, no code-drawn shapes on a win).
	const perimeterPoint = (u: number) => {
		const s = props.size / 2;
		const side = s * 2;
		let d = ((u % 1) + 1) % 1 * side * 4;
		if (d < side) return { x: -s + d, y: -s };
		d -= side;
		if (d < side) return { x: s, y: -s + d };
		d -= side;
		if (d < side) return { x: s - d, y: s };
		d -= side;
		return { x: -s, y: s - d };
	};
	const chasers = $derived(
		t > 0.18
			? [0, 0.5].map((k) => {
					const u = (t - 0.18) * 0.42 + k;
					return { ...perimeterPoint(u), rot: t * 2.2 + k * Math.PI };
				})
			: [],
	);
	const GLINTS = [
		{ a: -2.3, d: 0.03 },
		{ a: -0.6, d: 0.12 },
		{ a: 0.8, d: 0.2 },
		{ a: 2.45, d: 0.09 },
	];
	const glints = $derived(
		GLINTS.map((g) => {
			const u = (t - g.d) / 0.42;
			const on = u >= 0 && u <= 1;
			const r = props.size * (0.62 + 0.12 * u);
			return { x: Math.cos(g.a) * r, y: Math.sin(g.a) * r, s: on ? Math.sin(Math.PI * u) : 0, rot: g.a + u * 1.1, on };
		}),
	);
</script>

<Container scale={scale} {alpha}>
	<NineSliceArt assetKey="gbWinRim1126" width={props.size*1.1} height={props.size*1.1} anchor={0.5} inset={48} top={48} bottom={48}/>
</Container>
{#each chasers as c, i (i)}
	<Sprite key="fxStar" anchor={0.5} x={c.x} y={c.y} rotation={c.rot} width={props.size * 0.2} height={props.size * 0.2} />
{/each}
{#each glints as g, i (i)}
	{#if g.on}
		<Sprite key="fxStar" anchor={0.5} x={g.x} y={g.y} rotation={g.rot} width={props.size * 0.34 * g.s} height={props.size * 0.34 * g.s} />
	{/if}
{/each}
