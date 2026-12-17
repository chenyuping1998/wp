<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';

	/**
	 * Confetti and paper streamers drifting across the whole screen in front of a
	 * waiting card (FG entry, FG outro, big win). Review 2026-11-18: a feature
	 * card that waits for START must keep something moving on screen. Hairpin
	 * Heat's fx pieces (fx/confetti_0..2, fx/streamer_0..2; the component name is
	 * inherited). `leaves` now means "mix in streamers".
	 * `active` false stops new pieces; those on screen drift out.
	 */
	type Props = { active?: boolean; count?: number; leaves?: boolean; alpha?: number };
	const props: Props = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());

	type Piece = { key: string; x: number; y: number; vx: number; vy: number; rot: number; spin: number; s: number; ph: number; flip: number };
	let pieces = $state<Piece[]>([]);
	const N = props.count ?? 22;
	const ORE = ['bbH1', 'bbL1', 'bbL2', 'bbL3'] as const;
	const rnd = (a: number, b: number) => a + Math.random() * (b - a);
	const spawn = (initial: boolean): Piece => {
		const W = canvas.width;
		const H = canvas.height;
		const leaf = (props.leaves ?? true) && Math.random() < 0.35;
		const unit = Math.max(W, H) / 1920;
		return {
			key: ORE[Math.floor(Math.random() * ORE.length)],
			x: initial ? rnd(-0.1, 1.0) * W : -rnd(0.02, 0.2) * W,
			y: initial ? rnd(-0.1, 0.9) * H : rnd(-0.15, 0.6) * H,
			vx: rnd(70, 150) * unit,
			vy: rnd(25, 70) * unit,
			rot: rnd(0, Math.PI * 2),
			spin: rnd(-1.6, 1.6),
			s: (leaf ? rnd(0.28, 0.42) : rnd(0.3, 0.5)) * unit,
			ph: rnd(0, Math.PI * 2),
			flip: rnd(1.2, 2.6),
		};
	};

	onMount(() => {
		pieces = Array.from({ length: N }, () => spawn(true));
		let raf = 0;
		let last = performance.now();
		let t = 0;
		const frame = (now: number) => {
			raf = requestAnimationFrame(frame);
			const dt = Math.min(0.05, (now - last) / 1000);
			last = now;
			t += dt;
			const W = canvas.width;
			const H = canvas.height;
			pieces = pieces.flatMap((p) => {
				const x = p.x + (p.vx + Math.sin(t * 1.1 + p.ph) * 40) * dt;
				const y = p.y + (p.vy + Math.cos(t * 1.7 + p.ph) * 22) * dt;
				if (x > W * 1.08 || y > H * 1.08) return (props.active ?? true) ? [spawn(false)] : [];
				return [{ ...p, x, y, rot: p.rot + p.spin * dt }];
			});
		};
		raf = requestAnimationFrame(frame);
		return () => cancelAnimationFrame(raf);
	});
</script>

<Container alpha={props.alpha ?? 0.95}>
	{#each pieces as p, i (i)}
		<!-- the scale.x flutter turns each piece over as it falls -->
		<Sprite key={p.key} anchor={0.5} x={p.x} y={p.y} rotation={p.rot} scale={{ x: p.s * Math.cos(performance.now() / 1000 * p.flip + p.ph), y: p.s }} />
	{/each}
</Container>
