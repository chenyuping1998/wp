<script lang="ts">
	import { onMount } from 'svelte';

	type Point = { x: number; y: number };
	type Props = {
		points: Point[];
		entryMs: number;
		travelMs: number;
		settleMs: number;
		ontravel: (progress: number, reached: number) => void;
		oncomplete: () => void;
	};
	const props: Props = $props();

	onMount(() => {
		let start: number | undefined;
		let raf = 0;
		const distances = [0];
		for (const [i, point] of props.points.entries()) {
			if (i === 0) continue;
			const previous = props.points[i - 1];
			distances.push(distances[i - 1] + Math.hypot(point.x - previous.x, point.y - previous.y));
		}
		const length = distances.at(-1) ?? 0;
		let reached = 0;
		const step = (now: number) => {
			start ??= now;
			const elapsed = now - start - props.entryMs;
			if (elapsed >= 0) {
				const t = Math.min(1, elapsed / props.travelMs);
				// 12-19 constant speed (the smoothstep's slow start / slow stop read as the slash stalling)
				const progress = t;
				while (reached + 1 < distances.length && distances[reached + 1] <= progress * length) reached++;
				props.ontravel(progress, reached);
				if (elapsed >= props.travelMs + props.settleMs) {
					props.oncomplete();
					return;
				}
			}
			raf = requestAnimationFrame(step);
		};
		raf = requestAnimationFrame(step);
		return () => cancelAnimationFrame(raf);
	});
</script>
