<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';

	/** Bank notes tumbling down behind a win screen, most of them near the sides. `k` screen px per art px. */
	type Props = { active?: boolean; count?: number; k: number };
	const props: Props = $props();
	const context = getContext();

	const hash = (n: number) => {
		const h = Math.sin(n * 127.1 + 311.7) * 43758.5453;
		return h - Math.floor(h);
	};
	const NOTES = Array.from({ length: 40 }, (_, i) => ({
		// pushed out from the middle, where the amount stands
		side: hash(i) < 0.5 ? hash(i + 50) * 0.3 : 1 - hash(i + 50) * 0.3,
		speed: 55 + hash(i + 100) * 45,
		phase: hash(i + 150),
		flip: 3 + hash(i + 200) * 3,
		sway: 4 + hash(i + 250) * 8,
	}));
	/** the turning note: width, height, light side or dark side */
	const TURN = [[12, 7, 0], [9, 7, 0], [4, 7, 1], [9, 7, 1], [12, 7, 1], [9, 7, 1], [4, 7, 0], [9, 7, 0]] as const;

	let t = $state(0);
	onMount(() => {
		let raf = 0;
		const begin = performance.now();
		const tick = (now: number) => {
			t = Math.max(0, now - begin) / 1000;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
	const draw = (g: PixiGraphics) => {
		g.clear();
		if (props.active === false) return;
		const canvas = context.stateLayoutDerived.canvasSizes();
		const { k } = props;
		const tall = canvas.height / k + 20;
		for (let i = 0; i < Math.min(NOTES.length, props.count ?? 18); i++) {
			const n = NOTES[i];
			// they enter from above, one after the other
			const fallen = t * n.speed - n.phase * tall;
			if (fallen < 0) continue;
			const [w, h, dark] = TURN[Math.floor(t * n.flip + i) % TURN.length];
			const x = Math.round((n.side * canvas.width) / k + Math.sin(t * 1.3 + i) * n.sway - w / 2);
			const y = Math.round((fallen % tall) - 10);
			g.rect(x * k, y * k, w * k, h * k).fill(0x0f0212);
			g.rect((x + 1) * k, (y + 1) * k, (w - 2) * k, (h - 2) * k).fill(dark ? 0x3aa060 : 0x78dc90);
			if (w > 5) g.rect((x + w / 2 - 1) * k, (y + 2) * k, 2 * k, (h - 4) * k).fill(0xfee9a6);
		}
	};
</script>

<Graphics {draw} />
