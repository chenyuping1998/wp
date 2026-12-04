<script lang="ts">
	/**
	 * Things in flight in one space (the base board's or the BONUS board's units):
	 * coins into a sack, the teller collecting, a key to its rock, the spark comet,
	 * and the bursts where they land. Pure drawing from stateFx; the handlers own
	 * the timing.
	 */
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { fx, type Space } from '../game/stateFx.svelte';
	import { clock, progress, easeOutCubic, easeInOut } from '../game/clock.svelte';
	import { GAME_FONT } from '../game/fonts';
	import { GREY } from '../game/constants';

	const props: { space: Space } = $props();
	const now = $derived(clock.now);
	const flies = $derived(fx.flies.filter((f) => f.space === props.space && now >= f.start && now <= f.end));
	const bursts = $derived(fx.bursts.filter((b) => b.space === props.space && now >= b.start && now <= b.end));

	const at = (f: (typeof fx.flies)[number]) => {
		const p = easeInOut(progress(now, f.start, f.end));
		const arc = (f.arc ?? 0) * Math.sin(p * Math.PI);
		return { x: f.from.x + (f.to.x - f.from.x) * p, y: f.from.y + (f.to.y - f.from.y) * p + arc };
	};
	// the spark rides a curve above the straight line to its cell
	const spark = $derived.by(() => {
		if (props.space !== 'base' || !fx.spark) return null;
		const s = fx.spark;
		const p = progress(now, s.start, s.end);
		const q = easeOutCubic(p);
		const mid = { x: (s.from.x + s.to.x) / 2, y: Math.min(s.from.y, s.to.y) - 160 };
		const point = (u: number) => ({
			x: (1 - u) ** 2 * s.from.x + 2 * (1 - u) * u * mid.x + u * u * s.to.x,
			y: (1 - u) ** 2 * s.from.y + 2 * (1 - u) * u * mid.y + u * u * s.to.y,
		});
		return { head: point(q), trail: [0.06, 0.12, 0.18, 0.24].map((d) => point(Math.max(0, q - d))) };
	});
</script>

<Container zIndex={40}>
	{#each bursts as b (b.id)}
		{@const p = progress(now, b.start, b.end)}
		<Sprite key="ttBurst" anchor={0.5} x={b.at.x} y={b.at.y} width={b.size * (0.4 + p)} height={b.size * (0.4 + p)} alpha={1 - p} />
	{/each}
	{#each flies as f (f.id)}
		{@const pos = at(f)}
		<Container x={pos.x} y={pos.y}>
			<Sprite key={f.key} anchor={0.5} width={f.size} height={f.size} />
			{#if f.label}
				<Text
					anchor={0.5}
					text={f.label}
					style={{ fontFamily: GAME_FONT, fontWeight: '800', fontSize: f.size * 0.42, fill: GREY.ink, stroke: { color: GREY.paper, width: 4, join: 'round' } }}
				/>
			{/if}
		</Container>
	{/each}
	{#if spark}
		{#each spark.trail as t, i (i)}
			<Sprite key="ttSpark" anchor={0.5} x={t.x} y={t.y} width={70 - i * 12} height={70 - i * 12} alpha={0.7 - i * 0.15} />
		{/each}
		<Sprite key="ttSpark" anchor={0.5} x={spark.head.x} y={spark.head.y} width={110} height={110} />
	{/if}
</Container>
