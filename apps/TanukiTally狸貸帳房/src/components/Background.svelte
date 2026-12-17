<script lang="ts">
	/**
	 * The painted plates and the things that move on them (game/scenery.ts, 2026-12-04).
	 * Each thing stands on its own plate's coordinates and is drawn only where its whole
	 * reach stays clear of the board housing, the cast's performing strip and the bet bar
	 * (house-rules C2), so a narrower screen loses a thing rather than slipping it behind
	 * the board or a figure.
	 */
	import { Container, Rectangle, Sprite, Graphics } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { clock } from '../game/clock.svelte';
	import { BONUS, BOARD_SIZES, GREY } from '../game/constants';
	import { CAST_ART, FRAME_SCALE } from '../game/stageLayout';
	import { sceneryFor, reachBox, overlaps, onScreenShare, along, cartAt, driftAt, gust, type Box, type Thing, type Leaves } from '../game/backgroundScene';
	import { hangingLogo } from '../game/logoSign';
	import { fx } from '../game/stateFx.svelte';
	import { exitProgress } from '../game/bigWinFx';

	const context = getContext();
	const t = $derived(clock.now / 1000);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.width / canvas.height < 0.8);
	const bonus = $derived(context.stateGame.scene === 'freegame');
	const plate = $derived(portrait ? [1080, 1920] : [1920, 1080]);
	const cover = $derived.by(() => {
		const s = Math.max(canvas.width / plate[0], canvas.height / plate[1]);
		return { s, width: plate[0] * s, height: plate[1] * s, x: (canvas.width - plate[0] * s) / 2, y: (canvas.height - plate[1] * s) / 2 };
	});
	const sx = (x: number) => cover.x + x * cover.s;
	const sy = (y: number) => cover.y + y * cover.s;

	/** screen boxes nothing may move into: the board housing, the cast's strip, the bar */
	const keepOut = $derived.by((): Box[] => {
		const main = context.stateLayoutDerived.mainLayout();
		const mx = (u: number) => canvas.width / 2 + (u - main.width / 2) * main.scale;
		const my = (v: number) => canvas.height / 2 + (v - main.height / 2) * main.scale;
		const pad = 10;
		const boxes: Box[] = [];
		if (bonus) {
			const b = context.stateGameDerived.bonusLayout();
			boxes.push({ x0: mx(b.x - (BONUS.width * b.scale) / 2) - pad, x1: mx(b.x + (BONUS.width * b.scale) / 2) + pad, y0: my(b.y - (BONUS.height * b.scale) / 2) - pad, y1: my(b.y + (BONUS.height * b.scale) / 2) + pad });
		} else {
			const b = context.stateGameDerived.boardLayout();
			const hw = (BOARD_SIZES.width * b.scale * FRAME_SCALE) / 2, hh = (BOARD_SIZES.height * b.scale * FRAME_SCALE) / 2;
			boxes.push({ x0: mx(b.x - hw) - pad, x1: mx(b.x + hw) + pad, y0: my(b.y - hh) - pad, y1: my(b.y + hh) + pad });
		}
		const who = bonus ? 'freegame' : 'basegame';
		const art = CAST_ART[who];
		const portraitTeller = bonus ? context.stateGameDerived.bonusCast() : null;
		if (portraitTeller) {
			const c = portraitTeller;
			boxes.push({ x0: mx(c.x - Math.abs(art.reachLeft) * c.scale) - pad, x1: mx(c.x + Math.abs(art.bodyRight) * c.scale) + pad, y0: my(c.feet - art.jump * c.scale) - pad, y1: my(c.clipY) + pad });
		} else {
			const c = context.stateGameDerived.stage().cast[who];
			if (c) {
				// the figure's own reach over every clip (stageLayout CAST_ART, measured), not the whole strip to the screen edge
				const x0 = c.x - (Math.abs(art.reachLeft) + 40) * c.scale, x1 = c.x + (Math.max(art.bodyRight, art.pointRight) + 60) * c.scale;
				boxes.push({ x0: mx(x0) - pad, x1: mx(x1) + pad, y0: my(c.y - art.jump * c.scale) - pad, y1: my(c.clipY ?? c.y) + pad });
			}
		}
		// the bet bar and the controls under the board (and the Buy Bonus sign at its left)
		boxes.push({ x0: -1e4, x1: 1e4, y0: canvas.height * (portrait ? 0.79 : 0.82), y1: 1e4 });
		const logo = hangingLogo(context);
		if (logo && !bonus) boxes.push({ x0: logo.x - logo.w / 2 - pad, x1: logo.x + logo.w / 2 + pad, y0: 0, y1: logo.y + logo.h + pad });
		return boxes;
	});

	/** grit pours until just above whatever stands under it (the housing's top, the hanging sign), never into it */
	const gritLen = (g: Extract<Thing, { kind: 'grit' }>) => {
		const x0 = sx(g.from.x - g.width), x1 = sx(g.from.x + g.width), top = sy(g.from.y);
		const below = keepOut.filter((k) => k.x0 < x1 && x0 < k.x1 && k.y1 > top).map((k) => k.y0);
		const room = (Math.min(canvas.height, ...below) - top) / cover.s - 14;
		return Math.min(g.len, room);
	};
	const shown = $derived.by(() =>
		sceneryFor(bonus, portrait).filter((thing: Thing) => {
			if (thing.kind === 'grit') {
				const len = gritLen(thing);
				if (len < 70) return false;
				const top = sy(thing.from.y);
				return onScreenShare({ x0: sx(thing.from.x - thing.width), y0: top, x1: sx(thing.from.x + thing.width), y1: top + len * cover.s }, canvas.width, canvas.height) >= 0.6;
			}
			const r = reachBox(thing);
			const box = { x0: sx(r.x0), y0: sy(r.y0), x1: sx(r.x1), y1: sy(r.y1) };
			// a drifting band and the falling leaves are checked as they move (below): only their keep-out matters
			if (thing.kind === 'drift' || thing.kind === 'leaves') return true;
			// a part cut off the plate always shows (else its patch would), wherever the screen crops it
			if (thing.kind === 'hang' && thing.cut) return true;
			// a lamp counts as on screen by its own body (its light may run off the edge)
			const body = thing.kind === 'hang' ? { x0: sx(thing.pivot.x - thing.len / thing.aspect / 2), y0: sy(thing.pivot.y), x1: sx(thing.pivot.x + thing.len / thing.aspect / 2), y1: sy(thing.pivot.y + thing.len) } : box;
			if (onScreenShare(body, canvas.width, canvas.height) < 0.6) return false;
			// glints are checked point by point below; everything else must clear every keep-out box
			return thing.kind === 'glints' || !keepOut.some((k) => overlaps(box, k));
		}),
	);
	$effect(() => {
		if (import.meta.env.DEV) (window as unknown as { __ttScenery: unknown }).__ttScenery = { keepOut, cover, shown: shown.map((t) => t.kind + ':' + ('key' in t ? t.key : '')), all: sceneryFor(bonus, portrait).map((th) => { const r = reachBox(th); return { kind: th.kind, box: { x0: sx(r.x0), y0: sy(r.y0), x1: sx(r.x1), y1: sy(r.y1) } }; }) };
	});
	const clear = (x: number, y: number, r: number) => !keepOut.some((k) => overlaps({ x0: x - r, y0: y - r, x1: x + r, y1: y + r }, k));

	const logo = $derived(bonus ? null : hangingLogo(context));
	const logoShine = $derived((t % 6.5) / 0.9);
	/** ttSignChain is 7.05 x as tall as wide */
	const chainW = $derived(logo ? Math.max(6, logo.h * 0.075) : 0);
	const chainSeg = $derived(chainW * 7.05);
	const chainLinks = $derived(logo ? Math.ceil((logo.chain + logo.h * 0.1) / chainSeg) : 0);
	/** one glint's life: grows, turns, fades; `u` 0..1 */
	const glintScale = (u: number) => (u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u) ** 1.5);
	/** the backdrop (only: the cast and the board stay lit, the board has its own scrim) dims under a big win so the
	 *  plate and the figure's celebration carry the screen (12-04) */
	const winDim = $derived(fx.bigWin ? 0.3 * Math.min(1, (clock.now - fx.bigWin.start) / 350) * (1 - exitProgress(fx.bigWin, clock.now)) : 0);
	const motes = Array.from({ length: 14 }, (_, i) => ({ x: (i * 0.618) % 1, y: (i * 0.377) % 1, r: 1 + (i % 3) }));
	/** willow leaves: each lets go at its own moment in a gust and see-saws down, a small ink-edged blade */
	const drawLeaves = (g: PixiGraphics, lv: Leaves) => {
		g.clear();
		const life = 7.5;
		const cyc = 27;
		for (let j = 0; j < lv.count; j++) {
			const local = (((t + 9 - j * 1.3 - 0.8) % cyc) + cyc) % cyc;
			if (local > life) continue;
			const u = local / life;
			const fx0 = lv.from.x0 + ((j * 0.618 + 0.2) % 1) * (lv.from.x1 - lv.from.x0);
			const fy0 = lv.from.y0 + ((j * 0.383 + 0.1) % 1) * (lv.from.y1 - lv.from.y0);
			const x = sx(fx0 + Math.sin(local * 1.7 + j) * 26 + u * 70);
			const y = sy(fy0 + u * lv.fall);
			const r = lv.size * cover.s;
			if (!clear(x, y, r)) continue;
			const a = Math.sin(local * 1.7 + j) * 0.9 + 0.6;
			const ca = Math.cos(a);
			const sa = Math.sin(a);
			const pts: number[] = [];
			for (let k = 0; k <= 16; k++) {
				const th = (k / 16) * Math.PI * 2;
				const px = Math.cos(th) * r;
				const py = Math.sin(th) * r * 0.26;
				pts.push(x + px * ca - py * sa, y + px * sa + py * ca);
			}
			const fade = Math.min(1, u / 0.08, (1 - u) / 0.15);
			g.poly(pts, true);
			g.fill({ color: 0x1d3a3a, alpha: 0.9 * fade });
			g.stroke({ width: Math.max(1, r * 0.12), color: 0x0f1a30, alpha: fade });
		}
	};
</script>

<Rectangle {...canvas} backgroundColor={GREY.paper} zIndex={-3} />
<FadeContainer show={!bonus} duration={600} zIndex={-2}>
	<Sprite key={portrait ? 'ttBgBasePortrait' : 'ttBgBase'} x={cover.x} y={cover.y} width={cover.width} height={cover.height} />
</FadeContainer>
<FadeContainer show={bonus} duration={600} zIndex={-1}>
	<Sprite key={portrait ? 'ttBgBonusPortrait' : 'ttBgBonus'} x={cover.x} y={cover.y} width={cover.width} height={cover.height} />
</FadeContainer>

{#each shown as thing, i (`${bonus}-${portrait}-${i}`)}
	{#if thing.kind === 'hang'}
		{@const w = (thing.len / thing.aspect) * cover.s}
		{@const h = thing.len * cover.s}
		{@const swing = Math.sin((t / thing.period) * Math.PI * 2 + thing.phase) * thing.swing + Math.sin(t * 0.37 + thing.phase) * thing.swing * 0.25 + (thing.gust ? gust(t - thing.phase * 0.15) * thing.gust * (0.6 + 0.4 * Math.sin(t * 2.3 + thing.phase)) : 0)}
		<Container x={sx(thing.pivot.x)} y={sy(thing.pivot.y)} rotation={swing}>
			{#if thing.halo}
				{@const flick = 0.5 + 0.5 * Math.sin(t * 7.3 + thing.phase) * Math.sin(t * 3.1)}
				<Sprite key={thing.halo.key} anchor={0.5} y={h * thing.halo.at} width={thing.halo.size * cover.s * (0.96 + 0.06 * flick)} height={thing.halo.size * cover.s * (0.96 + 0.06 * flick)} alpha={0.5 + 0.3 * flick} rotation={t * 0.05} />
			{/if}
			<Sprite key={thing.key} anchor={{ x: 0.5, y: 0 }} width={w} height={h} />
		</Container>
	{:else if thing.kind === 'cart'}
		{@const c = cartAt(thing, t)}
		{#if c}
			<Container x={sx(c.x)} y={sy(c.y)} rotation={c.rock} alpha={c.alpha}>
				<Sprite key={thing.key} anchor={{ x: 0.5, y: 0.96 }} width={c.w * cover.s} height={c.w * thing.aspect * cover.s} />
			</Container>
			{#if c.stopAt >= 0 && c.stopAt < 0.9}
				<!-- a puff of grit where it stops -->
				<Sprite key="ttBgPuff" anchor={{ x: 0.5, y: 0.9 }} x={sx(c.x + c.w * 0.42)} y={sy(c.y)} width={c.w * 0.55 * cover.s * (0.6 + c.stopAt)} height={c.w * 0.55 * cover.s * (0.6 + c.stopAt)} alpha={1 - c.stopAt / 0.9} />
			{/if}
		{/if}
	{:else if thing.kind === 'wheel'}
		<!-- the door is foreshortened: turn the wheel inside a squashed frame -->
		<Container x={sx(thing.at.x)} y={sy(thing.at.y)} rotation={thing.tilt} scale={{ x: thing.squash, y: 1 }}>
			<Sprite key={thing.key} anchor={0.5} width={thing.size * cover.s} height={thing.size * 1.09 * cover.s} rotation={Math.sin(t * 0.45) * 0.5 + Math.max(0, Math.sin(t * 0.11)) ** 6 * 2.4} />
		</Container>
	{:else if thing.kind === 'glow'}
		<!-- a lantern's (or the moon's) light breathing: two slow, unrelated waves so the street never pulses in unison -->
		{@const breath = thing.slow ? 0.5 + 0.5 * Math.sin(t * 0.35 + thing.phase) : 0.5 + 0.3 * Math.sin(t * 1.3 + thing.phase) + 0.2 * Math.sin(t * 2.9 + thing.phase * 2.3)}
		<Sprite key="ttBgGlow" anchor={0.5} x={sx(thing.at.x)} y={sy(thing.at.y)} width={thing.size * cover.s * (0.97 + 0.04 * breath)} height={thing.size * cover.s * (0.97 + 0.04 * breath)} alpha={thing.strength * (0.75 + 0.25 * breath)} blendMode="add" />
	{:else if thing.kind === 'clock'}
		{@const d = thing.size * cover.s}
		{@const tick = Math.floor(t)}
		{@const settle = Math.max(0, 1 - (t - tick) * 9)}
		<Container x={sx(thing.at.x)} y={sy(thing.at.y)}>
			<Sprite key="ttBgClockFace" anchor={0.5} width={d} height={d} />
			<!-- a busy bank's clock: the minute hand ticks every second, with a small kick -->
			<Sprite key="ttBgHourHand" anchor={{ x: 0.09, y: 0.5 }} width={d * 0.34} height={d * 0.34 * 0.324} rotation={-Math.PI / 2 + (tick * Math.PI) / 360 + 2.1} />
			<Sprite key="ttBgMinuteHand" anchor={{ x: 0.055, y: 0.5 }} width={d * 0.5} height={d * 0.5 * 0.136} rotation={-Math.PI / 2 + (tick * Math.PI) / 30 + settle * 0.05} />
		</Container>
	{:else if thing.kind === 'glints'}
		{@const cycle = (((t + thing.phase) % thing.every) + thing.every) % thing.every}
		{@const run = cycle / 1.6}
		{#if run < 1}
			{@const p = along(thing.path, run)}
			{#if clear(sx(p.x), sy(p.y), thing.size * cover.s * 0.5)}
				<Sprite key="ttBgGlint1" anchor={0.5} x={sx(p.x)} y={sy(p.y)} width={thing.size * cover.s * glintScale(run)} height={thing.size * cover.s * glintScale(run)} rotation={run * 2.2} />
			{/if}
		{/if}
		{#each [0.18, 0.55, 0.86] as at, j (j)}
			{@const u = ((((t + thing.phase * 1.7 + j * 1.9) % 3.7) + 3.7) % 3.7) / 0.9}
			{@const p = along(thing.path, at)}
			{#if u < 1 && clear(sx(p.x), sy(p.y), thing.size * cover.s * 0.35)}
				<Sprite key="ttBgGlint2" anchor={0.5} x={sx(p.x)} y={sy(p.y)} width={thing.size * 0.7 * cover.s * glintScale(u)} height={thing.size * 0.7 * cover.s * glintScale(u)} />
			{/if}
		{/each}
	{:else if thing.kind === 'drift'}
		{@const d = driftAt(thing, t)}
		{@const hw = (thing.w * cover.s) / 2}
		{@const hh = (thing.w * thing.aspect * cover.s) / 2}
		{#if d.alpha > 0.01 && !keepOut.some((k) => overlaps({ x0: sx(d.x) - hw, y0: sy(thing.y) - hh, x1: sx(d.x) + hw, y1: sy(thing.y) + hh }, k))}
			<Sprite key={thing.key} anchor={0.5} x={sx(d.x)} y={sy(thing.y)} width={hw * 2} height={hh * 2} alpha={d.alpha} />
		{/if}
	{:else if thing.kind === 'leaves'}
		<!-- willow leaves: each lets go at its own moment in a gust and see-saws down, small ink-edged blades -->
		{@const lv = thing}
		<Graphics draw={(g) => drawLeaves(g, lv)} />
	{:else if thing.kind === 'grit'}
		{@const cycle = (((t + thing.phase) % thing.every) + thing.every) % thing.every}
		{#if cycle < 3.2}
			{@const len = gritLen(thing)}
			{@const grow = Math.min(1, cycle / 0.6)}
			{@const fade = cycle < 2.4 ? 1 : 1 - (cycle - 2.4) / 0.8}
			<Sprite key="ttBgGrit" anchor={{ x: 0.5, y: 0 }} x={sx(thing.from.x) + Math.sin(t * 13) * 0.6} y={sy(thing.from.y)} width={thing.width * cover.s} height={len * grow * cover.s} alpha={fade} />
			{#each [0, 1, 2] as j (j)}
				{@const g = ((cycle * 1.3 + j * 0.37) % 1)}
				<Sprite key="ttBgGrain" anchor={0.5} x={sx(thing.from.x + (j - 1) * thing.width * 0.5)} y={sy(thing.from.y + len * grow * (0.3 + 0.7 * g))} width={thing.width * 0.35 * cover.s} height={thing.width * 0.35 * cover.s} alpha={fade * (1 - g)} />
			{/each}
		{/if}
	{/if}
{/each}

{#if logo}
	<!-- the logo hung from the front beam over the board (base game, where there is room) -->
	<Container x={logo.x} y={logo.top} rotation={Math.sin(t * 2.1) * 0.012 + Math.sin(t * 0.7) * 0.006}>
		<!-- two chains, whole links stacked at the art's own proportions (the last one runs on behind the sign) -->
		{#each [-0.3, 0.3] as side (side)}
			{#each Array.from({ length: chainLinks }, (_, k) => k) as k (k)}
				<Sprite key="ttSignChain" anchor={{ x: 0.5, y: 0 }} x={logo.w * side} y={k * chainSeg} width={chainW} height={chainSeg} />
			{/each}
		{/each}
		<Sprite key="ttLogo" anchor={{ x: 0.5, y: 0 }} y={logo.chain} width={logo.w} height={logo.h} />
		{#if logoShine < 1}
			<Sprite key="ttBgGlint1" anchor={0.5} x={-logo.w * 0.42 + logo.w * 0.84 * logoShine} y={logo.chain + logo.h * 0.2} width={logo.h * 0.42 * glintScale(logoShine)} height={logo.h * 0.42 * glintScale(logoShine)} rotation={logoShine * 3} />
		{/if}
	</Container>
{/if}

<!-- dust in the lamp light -->
<Graphics
	draw={(g) => {
		g.clear();
		for (const m of motes) {
			const y = (((m.y - t * 0.008) % 1) + 1) % 1;
			const x = (m.x + Math.sin(t * 0.4 + m.y * 9) * 0.01) * canvas.width;
			if (!clear(x, y * canvas.height, 2)) continue;
			g.circle(x, y * canvas.height, m.r);
			g.fill({ color: GREY.light, alpha: 0.2 });
		}
	}}
/>

{#if winDim > 0.004}
	<Rectangle {...canvas} backgroundColor={GREY.ink} alpha={winDim} />
{/if}
