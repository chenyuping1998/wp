<script lang="ts">
	/**
	 * The line values in flight to the WIN meter (game/winFly.svelte.ts). Drawn
	 * above the bar. Each value leaves its plate at the plate's size, rises a
	 * little, then falls into the meter accelerating (it is being pulled in) and
	 * shrinks to the meter's size; it lands on the off-beat between two line notes
	 * (WinLines times the flight), and the meter takes the amount as it arrives.
	 */
	import { Container as PixiContainer } from 'pixi.js';
	import { Container, getContextParent } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import GoldText from './GoldText.svelte';
	import { flyProbes, landWinFly, winFly } from '../game/winFly.svelte';
	import { getContext } from '../game/context';

	const context = getContext();

	// this layer's own origin, to turn the probes' global points into local ones
	const parent = getContextParent();
	const origin = new PixiContainer({ label: 'winFly:origin' });
	parent.addToParent(origin);

	let now = $state(performance.now());
	let raf = 0;
	const tick = (t: number) => {
		now = t;
		for (const f of [...winFly.flights]) {
			if (t - f.start < f.dur * 1000) continue;
			landWinFly(f.id);
			if (f.final) context.eventEmitter.broadcast({ type: 'soundPayline', phase: 'collect' });
		}
		raf = winFly.flights.length ? requestAnimationFrame(tick) : 0;
	};
	$effect(() => {
		if (winFly.flights.length && !raf) raf = requestAnimationFrame(tick);
	});
	onDestroy(() => {
		cancelAnimationFrame(raf);
		origin.destroy();
	});

	const local = (p: { x: number; y: number }) => {
		const q = origin.toLocal(p);
		return { x: q.x, y: q.y };
	};
	const unit = () => {
		const m = origin.worldTransform;
		return Math.hypot(m.a, m.b) || 1;
	};

	const pose = (f: (typeof winFly.flights)[number], t: number) => {
		const to = flyProbes.meter ? local(flyProbes.meter()) : null;
		const from = local(f.from);
		if (!to) return null;
		const p = Math.min(1, Math.max(0, (t - f.start) / (f.dur * 1000)));
		// a short lift, then pulled in: ease-in on the way down
		const e = p * p * (1.6 - 0.6 * p);
		const lift = 60 * (f.scale / unit());
		const ctrl = { x: from.x + (to.x - from.x) * 0.25, y: Math.min(from.y, to.y) - lift };
		const a = 1 - e;
		const x = a * a * from.x + 2 * a * e * ctrl.x + e * e * to.x;
		const y = a * a * from.y + 2 * a * e * ctrl.y + e * e * to.y;
		const s0 = f.scale / unit();
		const scale = s0 * (1 + 0.12 * Math.sin(Math.PI * Math.min(1, p * 2.5))) * (1 - 0.45 * e);
		const alpha = p > 0.9 ? (1 - p) / 0.1 : 1;
		return { x, y, scale, alpha };
	};
</script>

{#each winFly.flights as f (f.id)}
	{@const q = pose(f, now)}
	{#if q}
		<Container x={q.x} y={q.y} scale={q.scale} alpha={q.alpha}>
			<GoldText text={bookEventAmountToCurrencyString(f.amount)} fontSize={26} />
		</Container>
	{/if}
{/each}
