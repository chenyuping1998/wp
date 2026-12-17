<script lang="ts">
	/**
	 * The loader as a piece of the theme (2026-11-22, after FangFrenzy's blood moon / Volt's voltmeter):
	 *   putt    a putting green: the game's own ball rolls the line toward the cup as it loads, the pin's
	 *           pennant stirring; at 100 % it drops in
	 *   saucer  the golden saucer hovers over the field and its tractor beam lifts the cow toward it as it
	 *           loads; at 100 % the cow is aboard
	 *   jade    the teapot tips further as it loads and pours a stream of tea into the jade cup; at 100 %
	 *           the pot rights itself and the cup steams (Jade Teahouse, 2026-11-23)
	 * The ball, the saucer and the cow are the symbols' own sprites; the rest is drawn ink-on-paper like the
	 * print it sits on. Soft light only, no sparkles. Same file in both games.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BODY_FONT } from '../game/fonts';

	const props: { theme: 'putt' | 'saucer' | 'jade'; progress: number; label: string; reducedMotion?: boolean; x: number; y: number } = $props();
	let t = $state(0);
	let fullAt = -1;
	onMount(() => {
		const start = performance.now();
		const id = setInterval(() => { if (!document.hidden) t = (performance.now() - start) / 1000; }, 33);
		return () => clearInterval(id);
	});
	const p = $derived(Math.max(0, Math.min(1, props.progress / 100)));
	const live = $derived(props.reducedMotion ? 0 : 1);
	$effect(() => { if (p >= 1 && fullAt < 0) fullAt = t; });
	const sinceFull = $derived(fullAt < 0 ? -1 : t - fullAt);
	const smooth = (u: number) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));

	// ── putt ──
	const INK = 0x1b2a22, GREEN = 0x4f9c4b, GREEN_LIGHT = 0x67b25e, PAPER = 0xfff4dc, GOLD = 0xf2c230;
	const LEN = 270, X0 = -150, CUP = X0 + LEN + 14;
	const ballX = $derived(X0 + LEN * (1 - (1 - p) ** 1.6));
	const drop = $derived(sinceFull < 0 ? 0 : smooth(sinceFull / 0.35));
	function green(g: PixiGraphics) {
		g.clear();
		g.roundRect(-190, -26, 380, 52, 26).fill({ color: GREEN }).stroke({ color: INK, width: 3 });
		// mowing stripes, kept inside the green
		for (let k = -3; k <= 3; k++) g.rect(k * 52 - 13, -21, 26, 42).fill({ color: GREEN_LIGHT, alpha: 0.35 });
		g.roundRect(-190, -26, 380, 52, 26).stroke({ color: INK, width: 3 });
		// the line to the cup: dots ahead of the ball, a faint trail behind it
		for (let x = X0; x < CUP - 16; x += 14) g.circle(x, 4, 2).fill({ color: PAPER, alpha: x < ballX ? 0.22 : 0.6 });
		// the cup and the pin
		g.ellipse(CUP, 6, 15, 6).fill({ color: 0x0d1712 }).stroke({ color: INK, width: 2 });
		g.moveTo(CUP + 1, 4).lineTo(CUP + 1, -62).stroke({ color: PAPER, width: 3 });
		g.moveTo(CUP + 1, 4).lineTo(CUP + 1, -62).stroke({ color: INK, width: 1 });
		const wave = live * Math.sin(t * 3.1) * 4 + (sinceFull >= 0 ? 6 * Math.exp(-sinceFull * 2) * Math.sin(sinceFull * 16) : 0);
		g.poly([CUP + 2, -62, CUP + 34 + wave * 0.5, -53 + wave, CUP + 2, -42]).fill({ color: GOLD }).stroke({ color: INK, width: 2 });
		// the ball's shadow on the grass
		if (drop < 1) g.ellipse(ballX + 3, 9, 10 * (1 - drop), 3.5 * (1 - drop)).fill({ color: 0x0d1712, alpha: 0.35 });
	}

	// ── jade ──
	const TEA = 0xd99a3a, JADE_INK = 0x2a1a0c;
	const potTilt = $derived(sinceFull >= 0 ? 34 * (1 - smooth(sinceFull / 0.5)) : 8 + 26 * smooth(p));
	const pouring = $derived(p > 0.04 && (sinceFull < 0 || sinceFull < 0.35));
	function tea(g: PixiGraphics) {
		g.clear();
		// the progress as a fine rail under the pair, filling with the tea's colour
		g.roundRect(-150, 58, 300, 8, 4).fill({ color: 0xf4ead2, alpha: 0.85 }).stroke({ color: JADE_INK, width: 2 });
		if (p > 0.01) g.roundRect(-148, 60, 296 * p, 4, 2).fill({ color: TEA });
		// the stream from the spout down into the cup
		if (pouring) {
			const a = (potTilt * Math.PI) / 180;
			const sx = -60 - 42 * Math.cos(a) + 6, sy = -34 + 42 * Math.sin(a) - 10;
			const wob = live * Math.sin(t * 9) * 1.5;
			g.moveTo(sx, sy).bezierCurveTo(sx + 30, sy - 4, 52 + wob, -12, 56 + wob, 4).stroke({ color: TEA, width: 4, cap: 'round' });
			g.moveTo(sx, sy).bezierCurveTo(sx + 30, sy - 4, 52 + wob, -12, 56 + wob, 4).stroke({ color: 0xfff0c8, width: 1.2, alpha: 0.7, cap: 'round' });
		}
		// steam off the full cup
		if (sinceFull >= 0) for (let k = 0; k < 3; k++) {
			const u = (sinceFull * 0.6 + k / 3) % 1;
			g.circle(58 + (k - 1) * 9 + 4 * Math.sin(u * 6 + k), -8 - 40 * u, 5 + 6 * u).fill({ color: 0xffffff, alpha: 0.35 * Math.sin(Math.PI * u) });
		}
	}

	// ── saucer ──
	const MECH = 0x7cf05a;
	const hover = $derived(live * Math.sin(t * 1.9) * 3);
	const cowY = $derived(34 - 76 * smooth(p) - (sinceFull >= 0 ? 10 * smooth(sinceFull / 0.4) : 0));
	function beam(g: PixiGraphics) {
		g.clear();
		// the field
		g.roundRect(-150, 46, 300, 14, 7).fill({ color: 0x1d2a3a }).stroke({ color: 0x141a33, width: 2 });
		const on = 0.35 + 0.65 * p;
		const top = -46 + hover, bot = 52;
		for (const [w0, w1, a] of [[26, 78, 0.07], [20, 60, 0.1], [13, 40, 0.14]] as const) {
			g.poly([-w0, top, w0, top, w1, bot, -w1, bot]).fill({ color: MECH, alpha: a * on });
		}
		// soft bands travelling up the beam
		for (let k = 0; k < 3; k++) {
			const u = ((t * 0.55 * live + k / 3) % 1);
			const y = bot + (top - bot) * u, w = 78 + (26 - 78) * u;
			g.rect(-w * 0.9, y - 2, w * 1.8, 4).fill({ color: 0xd8ffd0, alpha: 0.14 * on * Math.sin(Math.PI * u) });
		}
		g.ellipse(0, bot, 70, 7).fill({ color: MECH, alpha: 0.12 * on });
	}
</script>

<Container x={props.x} y={props.y}>
	{#if props.theme === 'putt'}
		<Graphics draw={green} />
		<Sprite key="gbFlagBall" anchor={0.5} x={ballX + (CUP - ballX) * drop} y={-2 + 8 * drop}
			width={26 * (1 - 0.6 * drop)} height={26 * (1 - 0.6 * drop)} rotation={(ballX - X0) / 13} alpha={1 - drop} />
	{:else if props.theme === 'jade'}
		<Graphics draw={tea} />
		<Sprite key="gbP" anchor={0.5} x={58} y={20} width={86} height={86} />
		<Sprite key="gbH1" anchor={{ x: 0.7, y: 0.7 }} x={-30} y={4} width={112} height={112} rotation={(-potTilt * Math.PI) / 180} />
	{:else}
		<Graphics draw={beam} />
		<Sprite key="gbP" anchor={0.5} x={0} y={cowY} width={74} height={74}
			rotation={live * Math.sin(t * 2.3) * 0.12} alpha={sinceFull < 0 ? 1 : 1 - smooth(sinceFull / 0.4)} />
		<Sprite key="gbS" anchor={0.5} x={0} y={-74 + hover} width={150} height={150} />
	{/if}
	<Text text={props.label} anchor={0.5} y={props.theme === 'putt' ? 50 : props.theme === 'jade' ? 86 : 82}
		style={{ fontFamily: BODY_FONT, fontSize: 15, fontWeight: '700', letterSpacing: 3,
			fill: props.theme === 'saucer' ? 0xe6efe0 : 0xfff4dc, stroke: { color: props.theme === 'putt' ? 0x1b2a22 : props.theme === 'jade' ? 0x2a1a0c : 0x0b1022, width: 4, join: 'round' } }} />
</Container>
