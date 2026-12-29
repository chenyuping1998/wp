<script lang="ts">
	/**
	 * Things in flight in one space (the base board's or the BONUS board's units):
	 * coins into a sack, the teller collecting, a key to its rock, the spark comet,
	 * and the bursts where they land. Pure drawing from stateFx; the handlers own
	 * the timing. 12-08: a big pile's multiplier falling heavily on its tag and the red
	 * stamp it slams onto its coin (A1), bursts of other painted sprites (the ore's gold
	 * ray ring, dust puffs, glints).
	 */
	import { Container, Sprite, Text, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { fx, type Space } from '../game/stateFx.svelte';
	import { clock, progress, easeOutCubic, easeInOut, keyed } from '../game/clock.svelte';
	import { GAME_FONT } from '../game/fonts';
	import { GREY } from '../game/constants';
	import { ink, fitInk } from '../game/inkCentre';
	import PaintedPlate from './PaintedPlate.svelte';
	import { beatAt, onBeat, drawnAt, burstKey, beatPos } from '../game/drawnTime';

	const props: { space: Space } = $props();
	const now = $derived(clock.now);
	const flies = $derived(fx.flies.filter((f) => f.space === props.space && now >= f.start && now <= f.end));
	const bursts = $derived(fx.bursts.filter((b) => b.space === props.space && now >= b.start && now <= b.end));
	const stamps = $derived(fx.stamps.filter((s) => s.space === props.space && now >= s.start && now <= s.end));

	// 12-14 (hand-drawn pass): everything in flight is placed once per drawing, on twos, counted from its own start;
	// a burst grows in steps and collapses in its last drawings instead of fading; the stamp comes down in drawings,
	// stands, and is lifted off on a cut.
	const at = (f: (typeof fx.flies)[number]) => {
		const drawn = drawnAt(now, f.start);
		if (f.heavy) {
			// a big pile's load: it lifts a little as the pile tips it over, then drops, gathering speed, and lands hard
			const u = progress(drawn, f.start, f.end);
			const lift = 0.26;
			const q = u < lift ? -0.08 * easeOutCubic(u / lift) : -0.08 + 1.08 * ((u - lift) / (1 - lift)) ** 2;
			const x = f.from.x + (f.to.x - f.from.x) * easeInOut(u);
			return { x, y: f.from.y + (f.to.y - f.from.y) * q };
		}
		const p = easeInOut(progress(drawn, f.start, f.end));
		const arc = (f.arc ?? 0) * Math.sin(p * Math.PI);
		return { x: f.from.x + (f.to.x - f.from.x) * p, y: f.from.y + (f.to.y - f.from.y) * p + arc };
	};
	/** the tag every falling multiplier sits on (BonusBoard's own ×n tags: the title face on the paper ticket) */
	const tagStyle = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: 27, fill: GREY.ink };
	const tagOf = (text: string) => {
		const i = ink(text, tagStyle);
		const k = fitInk(i, 120, 28);
		return { x: i.x * k, y: i.y * k, k, w: Math.max(66, i.w * k + 18) };
	};
	/** the stamp: slammed down from 1.8x, a small bounce, held, then lifted off (one larger drawing, then gone) */
	const STAMP_IN: [number, number][] = [[0, 1.8], [0.08, 0.92], [0.14, 1.06], [0.2, 1]];
	const stampStyle = (size: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill: GREY.mid, stroke: { color: GREY.paper, width: 3, join: 'round' as const } });
	// the spark rides a curve above the straight line to its cell
	const spark = $derived.by(() => {
		if (props.space !== 'base' || !fx.spark) return null;
		const s = fx.spark;
		const p = progress(drawnAt(now, s.start), s.start, s.end);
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
		{@const p = progress(drawnAt(now, b.start), b.start, b.end)}
		{@const g = b.grow ?? [0.4, 1.4]}
		{@const k = b.grow ? g[0] + (g[1] - g[0]) * easeOutCubic(p) : 0.4 + p}
		<!-- past its first drawings it collapses (was an alpha fade over its whole life), and is cut where the fade had all but finished (0.7), so what it lands on shows again as early as it did -->
		{@const gone = p > 0.4 ? 1 - ((p - 0.4) / 0.3) * 0.6 : 1}
		<Sprite
			key={b.key ?? burstKey(beatAt(Math.max(0, now - b.start) / 1000, 2) + b.id)}
			anchor={0.5}
			x={b.at.x}
			y={b.at.y - (b.rise ?? 0) * p}
			rotation={(b.spin ?? 0) * p}
			tint={b.tint ?? 0xffffff}
			width={b.size * k * gone}
			height={b.size * k * gone}
			alpha={b.alpha ?? 1}
			visible={p < 0.7}
		/>
	{/each}
	{#each stamps as st (st.id)}
		{@const t = onBeat((now - st.start) / 1000, 2)}
		{@const life = (st.end - st.start) / 1000}
		{@const lifting = life - t <= 0.09}
		{@const r = st.size / 2}
		<Container x={st.at.x} y={st.at.y} scale={keyed(STAMP_IN, t) * (lifting ? 1.14 : 1)} rotation={-0.12}>
			<!-- 12-11: the painted riveted ring (was two code-drawn stroked circles) -->
			<Sprite key="ttFxStampRing" anchor={0.5} width={r * 2.1} height={r * 2.1} />
			<Text anchor={0.5} text={st.text} style={stampStyle(r * 0.62)} visible={now < st.textEnd} />
		</Container>
	{/each}
	{#each flies as f (f.id)}
		{@const pos = at(f)}
		<Container x={pos.x} y={pos.y}>
			<Sprite key={f.key} anchor={0.5} width={f.size} height={f.size} rotation={f.heavy ? beatPos(Math.max(0, now - f.start) / 1000, 2) * 0.32 : 0} />
			{#if f.heavy && f.label}
				{@const tg = tagOf(f.label)}
				<Container y={18}>
					<PaintedPlate key="ttUiTicket" centred width={tg.w} height={34} border={0.12} />
					<Text anchor={0.5} x={tg.x} y={tg.y} scale={tg.k} text={f.label} style={tagStyle} />
				</Container>
			{:else if f.label}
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
			<!-- the tail: the last four drawings' places, each smaller (no alpha: it tapers by size) -->
			<Sprite key="ttSpark" anchor={0.5} x={t.x} y={t.y} width={62 - i * 13} height={62 - i * 13} />
		{/each}
		<Sprite key="ttSpark" anchor={0.5} x={spark.head.x} y={spark.head.y} width={110} height={110} />
	{/if}
</Container>
