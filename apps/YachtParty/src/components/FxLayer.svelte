<script lang="ts">
	/**
	 * Things in flight in one space (the base board's or the BONUS board's units):
	 * reply cards to the host, a guest walking to her booth, the host's business card,
	 * the symbol his card knocks off its cell, and the bursts where they land. Pure
	 * drawing from stateFx; the handlers own the timing.
	 */
	import { untrack } from 'svelte';
	import type { Texture } from 'pixi.js';
	import { Container, Sprite, Text, getContextApp } from 'pixi-svelte';
	import { fx, handOff, type Space } from '../game/stateFx.svelte';
	import { clock, progress, easeOutCubic, easeInOut } from '../game/clock.svelte';
	import { GAME_FONT } from '../game/fonts';
	import { GREY } from '../game/constants';
	import { ink } from '../game/inkCentre';
	/** a flying card's figure, as on the symbol (money since 12-06), shrunk to the card's width */
	const labelStyle = (size: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size * 0.42, fill: GREY.ink, stroke: { color: GREY.paper, width: 4, join: 'round' as const } });
	const labelFit = (text: string, size: number) => {
		const i = ink(text, labelStyle(size));
		const k = Math.min(1, (size * 0.92) / Math.max(1, i.w));
		return { k, x: i.x * k, y: i.y * k };
	};

	const props: { space: Space } = $props();
	// the champagne's pieces (and the coins of the closing plate) are drawn at a sixth of their pictures' size and less: without smaller copies of the
	// picture their ink lines broke into black and white dots (12-29, seen on a phone at 2x)
	const app = getContextApp();
	untrack(() => {
		for (const key of ['ypCork', 'ypBurst', 'ypBubbles', 'ypCoinFace', 'ypCoinEdge']) {
			const source = (app.stateApp.loadedAssets?.[key] as Texture | undefined)?.source;
			if (!source || source.autoGenerateMipmaps) continue;
			source.autoGenerateMipmaps = true;
			source.unload(); // drawn before now: sent to the card again, with its copies
		}
	});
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
		// the host's business card turns over twice in flight and lands square (symbols batch A, ypFlyHostCard).
		// 12-08 (package QA): it turned in the plane and spent half the flight with the emblem upside down; it now flips
		// about its upright axis (the drawn width follows the cosine) and shows its painted back while turned away, so the
		// emblem is never upside down or mirrored. Same two turns, same landing moment.
		const face = (u: number) => {
			const c = Math.cos(u * Math.PI * 4);
			return { sx: Math.max(0.06, Math.abs(c)), back: c < 0 };
		};
		// out of the hand at the size and tilt it was held at, full size a little before half way (12-29)
		const out = easeOutCubic(Math.min(1, p / 0.45));
		const size = s.from.size ? s.from.size / 104 + (1 - s.from.size / 104) * out : 1;
		return {
			head: point(q),
			...face(q),
			size,
			tilt: 0.18 * Math.sin(q * Math.PI) + (s.from.turn ?? 0) * (1 - out),
			trail: [0.06, 0.12, 0.18].map((d) => ({ ...point(Math.max(0, q - d)), ...face(Math.max(0, q - d)) })),
		};
	});
	// after the flying prop is mounted: the one in the hand can go (stateFx handOff)
	$effect(() => {
		// (read before any test, or the effect would stop listening after its first run)
		const newest = Math.max(0, ...flies.map((f) => f.start), spark && fx.spark ? fx.spark.start : 0);
		if (newest >= handOff.at - 50) handOff.out = true;
	});
</script>

<Container zIndex={40}>
	{#each bursts as b (b.id)}
		{@const p = progress(now, b.start, b.end)}
		<Sprite key="ypBurst" anchor={0.5} x={b.at.x} y={b.at.y} width={b.size * (0.4 + p)} height={b.size * (0.4 + p)} alpha={1 - p} />
	{/each}
	{#each flies as f (f.id)}
		{@const pos = at(f)}
		<!-- a knocked-off symbol (the card hook) turns and shrinks away as it flies, fading at the end -->
		{@const k = f.spin === undefined ? null : progress(now, f.start, f.end)}
		<Container x={pos.x} y={pos.y} rotation={k === null ? 0 : f.spin! * easeOutCubic(k)} scale={k === null ? (f.startScale ? f.startScale + (1 - f.startScale) * easeOutCubic(Math.min(1, progress(now, f.start, f.end) * 1.6)) : 1) : 1 + ((f.endScale ?? 1) - 1) * k} alpha={k === null ? 1 : Math.min(1, 2.5 * (1 - k))}>
			<Sprite key={f.key} anchor={0.5} width={f.size} height={f.size} />
			{#if f.label}
				{@const fit = labelFit(f.label, f.size)}
				<Text anchor={0.5} x={fit.x} y={fit.y} scale={fit.k} text={f.label} style={labelStyle(f.size)} />
			{/if}
		</Container>
	{/each}
	{#if spark}
		{#each spark.trail as t, i (i)}
			<Sprite key={t.back ? 'ypFlyHostCardBack' : 'ypFlyHostCard'} anchor={0.5} x={t.x} y={t.y} rotation={spark.tilt} width={92 * spark.size * t.sx} height={92 * spark.size} alpha={0.3 - i * 0.08} />
		{/each}
		<Sprite key={spark.back ? 'ypFlyHostCardBack' : 'ypFlyHostCard'} anchor={0.5} x={spark.head.x} y={spark.head.y} rotation={spark.tilt} width={104 * spark.size * spark.sx} height={104 * spark.size} />
	{/if}
</Container>
