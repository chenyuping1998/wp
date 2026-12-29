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
	import { getContext } from '../game/context';
	import { beatPos, onBeat, jitterAt } from '../game/drawnTime';
	import { clock } from '../game/clock.svelte';
	import { BONUS, BOARD_SIZES, GREY } from '../game/constants';
	import { CAST_ART, FRAME_SCALE } from '../game/stageLayout';
	import { sceneryFor, reachBox, overlaps, onScreenShare, along, cartAt, flitAt, loadsAt, puffsAt, type Box, type Thing } from '../game/backgroundScene';
	import { hangingLogo, cornerLogoScale, LOGO_W, LOGO_H } from '../game/logoSign';
	import { fx } from '../game/stateFx.svelte';
	import { exitStep, EXIT_GONE } from '../game/bigWinFx';

	const context = getContext();
	const t = $derived(clock.now / 1000);
	// 12-14 (hand-drawn timing): the backdrop's effects - glints, grit, the lamps' flicker, the creatures - are
	// drawn on twos (`t2`) and come and go by size, never by fading. The slow moves of large art (the lamps' and
	// the sign's sway, the vault wheel, the cart's roll, the dust motes) read `ts`: SLOW_ON = 0 leaves them moving
	// every frame, 2 puts them on twos too (a judgement Stone was asked for with a side-by-side film, 12-14).
	const SLOW_ON: number = 0;
	const t2 = $derived(onBeat(t, 2));
	const ts = $derived(SLOW_ON ? onBeat(t, SLOW_ON) : t);
	/** the middle of the drawing on show: a pop sampled there is never drawn at size 0 */
	const tm = $derived(t2 + 1 / 24);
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
	const solid = $derived.by((): Box[] => {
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
		return boxes;
	});
	/** and the hanging sign (only the ropeway passes behind it) */
	const keepOut = $derived.by((): Box[] => {
		const pad = 10;
		const sign = bonus ? null : hangingLogo(context);
		if (sign) return [...solid, { x0: sign.x - sign.w / 2 - pad, x1: sign.x + sign.w / 2 + pad, y0: 0, y1: sign.y + sign.h + pad }];
		// where it cannot hang it stands in a corner (Game.svelte)
		if (bonus && portrait) {
			const w = Math.min(200, canvas.width * 0.47);
			return [...solid, { x0: 36 - pad, x1: 36 + w + pad, y0: 36 - pad, y1: 36 + w * 0.375 + pad }];
		}
		const k = cornerLogoScale(context);
		return k > 0 ? [...solid, { x0: canvas.width - 20 - LOGO_W * k - pad, x1: 1e4, y0: 0, y1: LOGO_H * k + pad }] : solid;
	});

	/** grit pours until just above whatever stands under it (the housing's top, the hanging sign), never into it */
	const gritLen = (g: Extract<Thing, { kind: 'grit' }>) => {
		const x0 = sx(g.from.x - g.width), x1 = sx(g.from.x + g.width), top = sy(g.from.y);
		const below = keepOut.filter((k) => k.x0 < x1 && x0 < k.x1 && k.y1 > top).map((k) => k.y0);
		const room = (Math.min(canvas.height, ...below) - top) / cover.s - 14;
		return Math.min(g.len, room);
	};
	/** the ropeway hangs as high as the screen shows and its loads shrink to the clear height over the board and the cast
	 *  (down to 55 %; less and it is not drawn) */
	const fitRope = (r: Extract<Thing, { kind: 'ropeway' }>) => {
		const y = Math.max(r.y, -cover.y / cover.s + 12);
		const room = (Math.min(...solid.map((k) => k.y0)) - sy(y)) / cover.s;
		const w = Math.min(r.w, room / r.aspect);
		return w < r.w * 0.55 ? null : { ...r, y, w, gap: r.gap * (0.45 + 0.55 * (w / r.w)) };
	};
	const fits = (thing: Thing): boolean => {
		if (thing.kind === 'grit') {
			const len = gritLen(thing);
			if (len < 70) return false;
			const top = sy(thing.from.y);
			return onScreenShare({ x0: sx(thing.from.x - thing.width), y0: top, x1: sx(thing.from.x + thing.width), y1: top + len * cover.s }, canvas.width, canvas.height) >= 0.6;
		}
		const r = reachBox(thing);
		const box = { x0: sx(r.x0), y0: sy(r.y0), x1: sx(r.x1), y1: sy(r.y1) };
		// a lamp counts as on screen by its own body (its light may run off the edge)
		const body = thing.kind === 'hang' ? { x0: sx(thing.pivot.x - thing.len / thing.aspect / 2), y0: sy(thing.pivot.y), x1: sx(thing.pivot.x + thing.len / thing.aspect / 2), y1: sy(thing.pivot.y + thing.len) } : box;
		if (onScreenShare(body, canvas.width, canvas.height) < 0.6) return false;
		// glints are checked point by point below; everything else must clear every keep-out box
		return thing.kind === 'glints' || !keepOut.some((k) => overlaps(box, k));
	};
	const shown = $derived.by(() =>
		sceneryFor(bonus, portrait).flatMap((thing: Thing): Thing[] => {
			if (thing.kind === 'ropeway') return [fitRope(thing)].filter((x) => x !== null);
			const one = [thing, ...(thing.or ?? [])].find(fits);
			return one ? [one] : [];
		}),
	);
	$effect(() => {
		if (import.meta.env.DEV) (window as unknown as { __ttScenery: unknown }).__ttScenery = { keepOut, cover, shown: shown.map((t) => t.kind + ':' + ('key' in t ? t.key : '')), all: sceneryFor(bonus, portrait).map((th) => { const r = reachBox(th); return { kind: th.kind, box: { x0: sx(r.x0), y0: sy(r.y0), x1: sx(r.x1), y1: sy(r.y1) } }; }) };
	});
	const clear = (x: number, y: number, r: number) => !keepOut.some((k) => overlaps({ x0: x - r, y0: y - r, x1: x + r, y1: y + r }, k));

	const logo = $derived(bonus ? null : hangingLogo(context));
	const logoShine = $derived((tm % 6.5) / 0.9);
	/** ttSignChain is 7.05 x as tall as wide */
	const chainW = $derived(logo ? Math.max(6, logo.h * 0.075) : 0);
	const chainSeg = $derived(chainW * 7.05);
	const chainLinks = $derived(logo ? Math.ceil((logo.chain + logo.h * 0.1) / chainSeg) : 0);
	/** one glint's life: grows, turns, fades; `u` 0..1 */
	const glintScale = (u: number) => (u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u) ** 1.5);
	/** the backdrop (only: the cast and the board stay lit, the board has its own scrim) dims under a big win so the
	 *  plate and the figure's celebration carry the screen (12-04) */
	// 12-14: the dim cuts in with the big win's first white frames and out when its plate has left (was a 350 ms fade)
	const winDim = $derived(fx.bigWin && exitStep(fx.bigWin, clock.now) < EXIT_GONE ? 0.3 : 0);
	const sceneFade = $derived(fx.transition ? 0 : 600);
	const motes = Array.from({ length: 14 }, (_, i) => ({ x: (i * 0.618) % 1, y: (i * 0.377) % 1, r: 1 + (i % 3) }));
</script>

<Rectangle {...canvas} backgroundColor={GREY.paper} zIndex={-3} />
<!-- 12-14: the scene changes behind the drawn cloud as a cut; the 600 ms dissolve showed through the clearing smoke -->
<FadeContainer show={!bonus} duration={sceneFade} zIndex={-2}>
	<Sprite key={portrait ? 'ttBgBasePortrait' : 'ttBgBase'} x={cover.x} y={cover.y} width={cover.width} height={cover.height} />
</FadeContainer>
<FadeContainer show={bonus} duration={sceneFade} zIndex={-1}>
	<Sprite key={portrait ? 'ttBgBonusPortrait' : 'ttBgBonus'} x={cover.x} y={cover.y} width={cover.width} height={cover.height} />
</FadeContainer>

<!-- one container for all the scenery (v42, self-check 2026-12-25): pixi-svelte appends a node when it mounts, so every
     bucket that came onto the ropeway after the page opened was drawn over the hanging sign below and crossed the game's name -->
<Container>
{#each shown as thing, i (`${bonus}-${portrait}-${i}`)}
	{#if thing.kind === 'hang'}
		{@const w = (thing.len / thing.aspect) * cover.s}
		{@const h = thing.len * cover.s}
		{@const swing = Math.sin((ts / thing.period) * Math.PI * 2 + thing.phase) * thing.swing + Math.sin(ts * 0.37 + thing.phase) * thing.swing * 0.25}
		<Container x={sx(thing.pivot.x)} y={sy(thing.pivot.y)} rotation={swing}>
			{#if thing.halo}
				<!-- the flame flickers in three held states, a new one every third 24th (it rode two sines) -->
				<!-- 12-16: the same flicker, eased from one drawing's brightness to the next every frame -->
				{@const flickN = beatPos(t, 3)}
				{@const flick = 0.15 + 0.85 * (jitterAt(flickN, thing.phase + 1) * 0.5 + 0.5)}
				<Sprite key={thing.halo.key} anchor={0.5} y={h * thing.halo.at} width={thing.halo.size * cover.s * (0.96 + 0.06 * flick)} height={thing.halo.size * cover.s * (0.96 + 0.06 * flick)} alpha={0.5 + 0.3 * flick} rotation={Math.sin(flickN * 0.8) * 0.04} />
			{/if}
			<Sprite key={thing.key} anchor={{ x: 0.5, y: 0 }} width={w} height={h} />
		</Container>
	{:else if thing.kind === 'spin'}
		<Container x={sx(thing.at.x)} y={sy(thing.at.y)}>
			{#if thing.bracket}
				<Sprite key={thing.bracket.key} anchor={{ x: 0.5, y: thing.bracket.bearing }} width={thing.bracket.w * cover.s} height={thing.bracket.w * thing.bracket.aspect * cover.s} />
			{/if}
			<Sprite key={thing.key} anchor={0.5} width={thing.size * cover.s} height={thing.size * cover.s} rotation={(thing.turn ?? 0) + ts * thing.rate} />
		</Container>
	{:else if thing.kind === 'ropeway'}
		{@const seg = thing.thick * 33.5}
		{@const slide = ((ts * thing.speed) % seg + seg) % seg}
		{#each Array.from({ length: Math.ceil(plate[0] / seg) + 2 }, (_, k) => k) as k (k)}
			<Sprite key={thing.cable} anchor={{ x: 0, y: 0.5 }} x={sx((k - 1) * seg + slide)} y={sy(thing.y)} width={(seg + 0.6) * cover.s} height={thing.thick * cover.s} />
		{/each}
		{#each loadsAt(thing, ts, plate[0]) as load (load.id)}
			<!-- hung by its pulley, which rides on the cable -->
			<Sprite key={load.key} anchor={{ x: 0.5, y: 0.06 }} x={sx(load.x)} y={sy(thing.y - thing.thick * 0.4)} width={thing.w * cover.s} height={thing.w * thing.aspect * cover.s} rotation={load.swing} />
		{/each}
	{:else if thing.kind === 'smoke'}
		{#each puffsAt(thing, ts) as puff (puff.id)}
			<Sprite key={puff.key} anchor={0.5} x={sx(puff.x)} y={sy(puff.y)} width={puff.w * cover.s} height={puff.h * cover.s} rotation={puff.r} />
		{/each}
	{:else if thing.kind === 'cart'}
		{@const c = cartAt(thing, ts)}
		{#if c}
			<!-- it comes out of the dark at the far end on a cut (it faded in there) -->
			<Container x={sx(c.x)} y={sy(c.y)} rotation={c.rock} visible={c.alpha > 0.35}>
				<Sprite key={thing.key} anchor={{ x: 0.5, y: 0.96 }} width={c.w * cover.s} height={c.w * thing.aspect * cover.s} />
			</Container>
			{#if c.stopAt >= 0 && c.stopAt < 0.9}
				<!-- a puff of grit where it stops -->
				{@const ps = onBeat(c.stopAt, 2)}
				{@const pk = (0.6 + ps) * (ps > 0.5 ? 1 - ((ps - 0.5) / 0.4) * 0.7 : 1)}
				<Sprite key="ttBgPuff" anchor={{ x: 0.5, y: 0.9 }} x={sx(c.x + c.w * 0.42)} y={sy(c.y)} width={c.w * 0.55 * cover.s * pk} height={c.w * 0.55 * cover.s * pk} />
			{/if}
		{/if}
	{:else if thing.kind === 'flit'}
		{@const f = flitAt(thing, t2)}
		{#if f}
			{@const left = Math.cos(f.heading) < 0}
			<!-- head-up art turns to its heading; side-on art faces right and mirrors going left -->
			<Container x={sx(f.x)} y={sy(f.y)} visible={f.alpha > 0.5} rotation={thing.turn ? f.heading + Math.PI / 2 : 0} scale={{ x: !thing.turn && left ? -1 : 1, y: 1 }}>
				<Sprite key={thing.keys[f.frame]} anchor={0.5} width={f.w * cover.s} height={f.w * thing.aspect * cover.s} />
			</Container>
		{/if}
	{:else if thing.kind === 'wheel'}
		<!-- the door is foreshortened: turn the wheel inside a squashed frame -->
		<Container x={sx(thing.at.x)} y={sy(thing.at.y)} rotation={thing.tilt} scale={{ x: thing.squash, y: 1 }}>
			<Sprite key={thing.key} anchor={0.5} width={thing.size * cover.s} height={thing.size * 1.09 * cover.s} rotation={Math.sin(ts * 0.45) * 0.5 + Math.max(0, Math.sin(ts * 0.11)) ** 6 * 2.4} />
		</Container>
	{:else if thing.kind === 'clock'}
		{@const d = thing.size * cover.s}
		{@const tick = Math.floor(t)}
		{@const settle = t - tick < 1 / 12 ? 1 : 0}
		<Container x={sx(thing.at.x)} y={sy(thing.at.y)}>
			<Sprite key="ttBgClockFace" anchor={0.5} width={d} height={d} />
			<!-- a busy bank's clock: the minute hand ticks every second, with a small kick -->
			<Sprite key="ttBgHourHand" anchor={{ x: 0.09, y: 0.5 }} width={d * 0.34} height={d * 0.34 * 0.324} rotation={-Math.PI / 2 + (tick * Math.PI) / 360 + 2.1} />
			<Sprite key="ttBgMinuteHand" anchor={{ x: 0.055, y: 0.5 }} width={d * 0.5} height={d * 0.5 * 0.136} rotation={-Math.PI / 2 + (tick * Math.PI) / 30 + settle * 0.05} />
		</Container>
	{:else if thing.kind === 'glints'}
		{@const cycle = (((tm + thing.phase) % thing.every) + thing.every) % thing.every}
		{@const run = cycle / 1.6}
		{#if run < 1}
			{@const p = along(thing.path, run)}
			{#if clear(sx(p.x), sy(p.y), thing.size * cover.s * 0.5)}
				<Sprite key="ttBgGlint1" anchor={0.5} x={sx(p.x)} y={sy(p.y)} width={thing.size * cover.s * glintScale(run)} height={thing.size * cover.s * glintScale(run)} rotation={beatPos(cycle, 2) * 0.18} />
			{/if}
		{/if}
		{#each [0.18, 0.55, 0.86] as at, j (j)}
			{@const u = ((((tm + thing.phase * 1.7 + j * 1.9) % 3.7) + 3.7) % 3.7) / 0.9}
			{@const p = along(thing.path, at)}
			{#if u < 1 && clear(sx(p.x), sy(p.y), thing.size * cover.s * 0.35)}
				<Sprite key="ttBgGlint2" anchor={0.5} x={sx(p.x)} y={sy(p.y)} width={thing.size * 0.7 * cover.s * glintScale(u)} height={thing.size * 0.7 * cover.s * glintScale(u)} />
			{/if}
		{/each}
	{:else if thing.kind === 'grit'}
		{@const cycle = (((t2 + thing.phase) % thing.every) + thing.every) % thing.every}
		{#if cycle < 3.2}
			{@const len = gritLen(thing)}
			{@const grow = Math.min(1, cycle / 0.6)}
			<!-- the stream thins out and stops (it faded) -->
			{@const fade = cycle < 2.4 ? 1 : 1 - ((cycle - 2.4) / 0.8) * 0.8}
			<Sprite key="ttBgGrit" anchor={{ x: 0.5, y: 0 }} x={sx(thing.from.x) + jitterAt(beatPos(t, 2), 3) * 0.6} y={sy(thing.from.y)} width={thing.width * cover.s * fade} height={len * grow * cover.s} />
			{#each [0, 1, 2] as j (j)}
				{@const g = ((cycle * 1.3 + j * 0.37) % 1)}
				<Sprite key="ttBgGrain" anchor={0.5} x={sx(thing.from.x + (j - 1) * thing.width * 0.5)} y={sy(thing.from.y + len * grow * (0.3 + 0.7 * g))} width={thing.width * 0.35 * cover.s * fade * (1 - 0.6 * g)} height={thing.width * 0.35 * cover.s * fade * (1 - 0.6 * g)} />
			{/each}
		{/if}
	{/if}
{/each}
</Container>

{#if logo}
	<!-- the logo hung from the front beam over the board (base game, where there is room) -->
	<Container x={logo.x} y={logo.top} rotation={Math.sin(ts * 2.1) * 0.012 + Math.sin(ts * 0.7) * 0.006}>
		<!-- two chains, whole links stacked at the art's own proportions (the last one runs on behind the sign) -->
		{#each [-0.3, 0.3] as side (side)}
			{#each Array.from({ length: chainLinks }, (_, k) => k) as k (k)}
				<Sprite key="ttSignChain" anchor={{ x: 0.5, y: 0 }} x={logo.w * side} y={k * chainSeg} width={chainW} height={chainSeg} />
			{/each}
		{/each}
		<Sprite key="ttLogo" anchor={{ x: 0.5, y: 0 }} y={logo.chain} width={logo.w} height={logo.h} />
		{#if logoShine < 1}
			<Sprite key="ttBgGlint1" anchor={0.5} x={-logo.w * 0.42 + logo.w * 0.84 * logoShine} y={logo.chain + logo.h * 0.2} width={logo.h * 0.42 * glintScale(logoShine)} height={logo.h * 0.42 * glintScale(logoShine)} rotation={beatPos(logoShine * 0.9, 2) * 0.25} />
		{/if}
	</Container>
{/if}

<!-- dust in the lamp light (12-13: the painted grain, was code-drawn dots) -->
{#each motes as m, i (i)}
	{@const y = (((m.y - ts * 0.008) % 1) + 1) % 1}
	{@const x = (m.x + Math.sin(ts * 0.4 + m.y * 9) * 0.01) * canvas.width}
	{#if clear(x, y * canvas.height, 3)}
		<Sprite key="ttBgGrain" anchor={0.5} x={x} y={y * canvas.height} width={m.r * 3.2} height={m.r * 3.2} alpha={0.28} rotation={i} />
	{/if}
{/each}

{#if winDim > 0.004}
	<Rectangle {...canvas} backgroundColor={GREY.ink} alpha={winDim} />
{/if}
