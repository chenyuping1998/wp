<script lang="ts">
	/**
	 * 12-19 上機回饋 (讀取頁小圖要有人物／獎圖動作): one of the game's frame animations on the loading card, from a
	 * plain horizontal strip (design/cels/build_ko_intro_strips.py). Steps through `holds` (60 fps frames per
	 * drawing, the game's own tables), starting at drawing `first` of the strip, then rests on its first drawing
	 * for `restMs` and plays again. Hard cuts between drawings, pixelated.
	 */
	import { onMount } from 'svelte';

	type Props = { src: string; count: number; holds: readonly number[]; first?: number; restMs?: number; delayMs?: number; class?: string };
	const props: Props = $props();

	let drawing = $state(0);
	onMount(() => {
		const reduce = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
		if (reduce) return;
		const frames = props.holds.reduce((a, b) => a + b, 0);
		const playMs = (frames / 60) * 1000;
		const loopMs = playMs + (props.restMs ?? 800);
		const t0 = performance.now() + (props.delayMs ?? 0);
		let raf = 0;
		const tick = (now: number) => {
			const t = now - t0;
			let next = 0;
			if (t > 0) {
				const u = t % loopMs;
				if (u < playMs) {
					let f = (u / 1000) * 60;
					for (let i = 0; i < props.holds.length; i++) {
						if (f < props.holds[i]) {
							next = i;
							break;
						}
						f -= props.holds[i];
					}
				}
			}
			if (next !== drawing) drawing = next;
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const cell = $derived((props.first ?? 0) + drawing);
</script>

<span
	class={`cel ${props.class ?? ''}`}
	aria-hidden="true"
	style:background-image={`url("${props.src}")`}
	style:background-size={`${props.count * 100}% 100%`}
	style:background-position-x={props.count > 1 ? `${(cell / (props.count - 1)) * 100}%` : '0'}
></span>

<style>
	.cel {
		display: inline-block;
		background-repeat: no-repeat;
		background-position-y: 0;
		image-rendering: pixelated;
		filter: drop-shadow(0 2px 4px rgba(var(--hs-ui-ink-deep-rgb), 0.35));
	}
</style>
