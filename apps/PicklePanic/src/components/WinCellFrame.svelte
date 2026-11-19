<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { everyFrame } from '../game/frameLoop';

	// THE WIN FRAME (review 10-17). A winning cell had no frame at all — only
	// the lack of the scrim marked it. ART_BRIEF §3 asks for a mustard order
	// ring in the same ink as the symbols: a fat ink outline, a mustard band,
	// and corner ticks like a cook's pencil mark. It snaps on slightly large,
	// settles onto the tile, then breathes while the cell stays lit.
	type Props = { size: number };
	const props: Props = $props();

	const INK = 0x20231d;
	const MUSTARD = 0xe9b83e;
	const PAPER = 0xfff0cf;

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

	const draw = (g: PixiGraphics) => {
		g.clear();
		const s = props.size / 2;
		const r = props.size * 0.09;
		g.roundRect(-s, -s, s * 2, s * 2, r).stroke({ color: INK, width: props.size * 0.11, alignment: 0.5 });
		g.roundRect(-s, -s, s * 2, s * 2, r).stroke({ color: MUSTARD, width: props.size * 0.065, alignment: 0.5 });
		g.roundRect(-s + props.size * 0.035, -s + props.size * 0.035, s * 2 - props.size * 0.07, s * 2 - props.size * 0.07, r * 0.7).stroke({ color: PAPER, width: props.size * 0.012, alignment: 0.5, alpha: 0.9 });
		// corner ticks, slightly off-square like a hand mark
		const L = props.size * 0.2;
		const o = s + props.size * 0.055;
		for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
			g.moveTo(sx * o, sy * (o - L)).lineTo(sx * o, sy * o).lineTo(sx * (o - L), sy * o);
		}
		g.stroke({ color: INK, width: props.size * 0.05, cap: 'round', join: 'round' });
	};

	// RUNNING BEADS + ENTRANCE SPARKS (review 2026-11-18). A ring that only
	// breathes reads as a highlight; two paper-white beads chasing round the
	// mustard band and a burst of ink-edged mustard shards on the snap make the
	// cell read as a win at a glance (Dragon Tide's fix for the same tag).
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
	const SHARDS = Array.from({ length: 8 }, (_, i) => ({ a: (i / 8) * Math.PI * 2 + 0.3 * Math.sin(i * 7.1), v: 0.75 + 0.35 * ((i * 37) % 10) / 10, r: (i % 3) * 0.6 }));
	const drawFx = (g: PixiGraphics) => {
		g.clear();
		const R = props.size * 0.055;
		if (t > 0.18) {
			for (const k of [0, 0.5]) {
				const u = (t - 0.18) * 0.42 + k;
				for (let tail = 3; tail >= 0; tail--) {
					const p = perimeterPoint(u - tail * 0.012);
					const rr = R * (1 - tail * 0.2);
					g.circle(p.x, p.y, rr).fill({ color: tail ? MUSTARD : PAPER, alpha: tail ? 0.55 - tail * 0.12 : 1 });
				}
				const p = perimeterPoint(u);
				g.circle(p.x, p.y, R).stroke({ color: INK, width: props.size * 0.016 });
			}
		}
		if (t < 0.5) {
			const k = t / 0.5;
			const dist = props.size * (0.5 + 0.55 * (1 - (1 - k) ** 2));
			const a = 1 - k;
			for (const sh of SHARDS) {
				const cx = Math.cos(sh.a) * dist * sh.v;
				const cy = Math.sin(sh.a) * dist * sh.v;
				const len = props.size * 0.09 * (1 - 0.5 * k);
				const ang = sh.a + sh.r;
				const pts = [cx + Math.cos(ang) * len, cy + Math.sin(ang) * len, cx + Math.cos(ang + 2.4) * len * 0.45, cy + Math.sin(ang + 2.4) * len * 0.45, cx + Math.cos(ang - 2.4) * len * 0.45, cy + Math.sin(ang - 2.4) * len * 0.45];
				g.poly(pts).fill({ color: MUSTARD, alpha: a }).stroke({ color: INK, width: props.size * 0.014, alpha: a });
			}
		}
	};
</script>

<Container scale={scale} {alpha}>
	<Graphics {draw} />
</Container>
<Graphics draw={drawFx} />
