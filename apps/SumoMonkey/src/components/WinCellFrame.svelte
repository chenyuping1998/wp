<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';
	import { everyFrame } from '../game/frameLoop';

	// THE WIN FRAME. Review 2026-11-19 (5.3/9, "symbol win animations could be
	// improved"): filmed at 110 ms a frame, a winning tile carried two 2 px
	// hairlines that vanished against the paper board. It became a fat code-drawn
	// ring (ink, salmon band, ivory line, corner ticks, two beads chasing round).
	// 11-26: the Engine docs list "border effects" among generic AI assets, so the
	// ring is now the game's painted rope, tied off with a copper medallion disc
	// at each corner (design/build_rope_frames_1126.py → sumoUi/rope_ring.png).
	// The two beads chasing round it are copper discs too (fs_pip_on). The
	// timing is unchanged: it snaps on slightly large, settles onto the tile,
	// then breathes. It is mounted inside SymbolWinAnim's moving container, so it
	// rides with the win move.
	type Props = { width: number; height: number };
	const props: Props = $props();

	// geometry of rope_ring.png (build_rope_frames_1126.py): rope centred on a FRAME_U square, the image ROPE_U * KNOT
	// larger so the corner discs are whole
	const FRAME_U = 140 * 0.92;
	// 11-26 review (v43): the ivory rope vanished on the ivory tiles; Stone picked the salmon rope, thicker
	// (build_rope_frames_1126.py RING_ROPE / RING_KNOT)
	const ROPE_U = 22;
	const KNOT = 1.45;

	let t = $state(0);
	onMount(() => {
		const start = performance.now();
		return everyFrame(() => {
			t = (performance.now() - start) / 1000;
		});
	});

	// Snaps on from 1.1 (not Pickle's 1.22): the ring sits on the cell, and two
	// lit neighbours must never cross rings, even on the snap.
	const scale = $derived(
		t < 0.16 ? 1.1 - 0.12 * (t / 0.16) : t < 0.3 ? 0.98 + 0.03 * ((t - 0.16) / 0.14) : 1.01 + 0.008 * Math.sin((t - 0.3) * 6),
	);
	const alpha = $derived(Math.min(1, t / 0.08));
	const kx = $derived(props.width / FRAME_U);
	const ky = $derived(props.height / FRAME_U);
	const unit = $derived(Math.min(props.width, props.height));

	const perimeterPoint = (p: number) => {
		const sx = props.width / 2;
		const sy = props.height / 2;
		const per = 4 * (sx + sy);
		let d = (((p % 1) + 1) % 1) * per;
		if (d < sx * 2) return { x: -sx + d, y: -sy };
		d -= sx * 2;
		if (d < sy * 2) return { x: sx, y: -sy + d };
		d -= sy * 2;
		if (d < sx * 2) return { x: sx - d, y: sy };
		d -= sx * 2;
		return { x: -sx, y: sy - d };
	};
	// two copper discs chasing round the rope, each with a short fading tail
	const beads = $derived.by(() => {
		if (t <= 0.18) return [];
		const R = unit * 0.14;
		const out: { x: number; y: number; size: number; alpha: number }[] = [];
		for (const k of [0, 0.5]) {
			const p0 = (t - 0.18) * 0.42 + k;
			for (let tail = 3; tail >= 0; tail--) {
				const p = perimeterPoint(p0 - tail * 0.014);
				out.push({ x: p.x, y: p.y, size: R * (1 - tail * 0.2), alpha: tail ? 0.55 - tail * 0.13 : 1 });
			}
		}
		return out;
	});
</script>

<Container {scale} {alpha}>
	<Sprite key="smRopeRing" anchor={0.5} width={(FRAME_U + ROPE_U * KNOT) * kx} height={(FRAME_U + ROPE_U * KNOT) * ky} />
	{#each beads as b, i (i)}
		<Sprite key="smFsPipOn" anchor={0.5} x={b.x} y={b.y} width={b.size} height={b.size} alpha={b.alpha} />
	{/each}
</Container>
