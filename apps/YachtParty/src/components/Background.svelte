<script lang="ts">
	/**
	 * The painted plates and the things that move on them (game/backgroundScene.ts: the base game's harbour,
	 * 2026-12-06). Each thing stands on its own plate's coordinates and is drawn only where its whole reach stays
	 * clear of the board housing, the cast's performing strip and the bet bar (house-rules C2), so a narrower
	 * screen loses a thing rather than slipping it behind the board or a figure. The logo sits in the corner, or,
	 * where a short screen leaves a band of sky over the board, floats in that band (game/logoBand.ts).
	 */
	import { Container, Rectangle, Sprite } from 'pixi-svelte';
	import { FadeContainer } from 'components-pixi';
	import { getContext } from '../game/context';
	import { clock } from '../game/clock.svelte';
	import { BONUS, BOARD_SIZES, GREY } from '../game/constants';
	import { CAST_ART, FRAME_SCALE_X, FRAME_SCALE_Y } from '../game/stageLayout';
	import { sceneryFor, swellsFor, swellOn, PANES, rock, reachBox, overlaps, onScreenShare, along, gullAt, sailAt, ASPECT, GULL_FRAMES, BULB_GLASS, type Box, type Thing, type Scene } from '../game/backgroundScene';
	import { fx } from '../game/stateFx.svelte';
	import { bandLogo, logoBox } from '../game/logoBand';
	import LogoSprite from './LogoSprite.svelte';
	import SeaSwell from './SeaSwell.svelte';
	import Garland from './Garland.svelte';
	import WindowView from './WindowView.svelte';
	import { exitProgress } from '../game/bigWinFx';

	const context = getContext();
	const t = $derived(clock.now / 1000);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.width / canvas.height < 0.8);
	const bonus = $derived(context.stateGame.scene === 'freegame');
	/** the BONUS board stands (the FREE GAME plays on the reels' housing and keeps the base cast spot, Cast.svelte) */
	const bonusBoard = $derived(bonus && context.stateGame.feature !== 'FREE');
	/** which plate: the harbour, the FREE GAME's foredeck, the BONUS lounge (backgroundScene.ts) */
	const scene = $derived<Scene>(!bonus ? 'base' : bonusBoard ? 'bonus' : 'fg');
	const plate = $derived(portrait ? [1080, 1920] : [1920, 1080]);
	const cover = $derived.by(() => {
		const s = Math.max(canvas.width / plate[0], canvas.height / plate[1]);
		return { s, width: plate[0] * s, height: plate[1] * s, x: (canvas.width - plate[0] * s) / 2, y: (canvas.height - plate[1] * s) / 2 };
	});
	const sx = (x: number) => cover.x + x * cover.s;
	const sy = (y: number) => cover.y + y * cover.s;

	/** the logo floating over the board where a short landscape screen leaves sky there, else null */
	const band = $derived(bandLogo(context));
	/** screen boxes nothing may move into: the board housing, the cast's strip, the bar */
	const keepOut = $derived.by((): Box[] => {
		const main = context.stateLayoutDerived.mainLayout();
		const mx = (u: number) => canvas.width / 2 + (u - main.width / 2) * main.scale;
		const my = (v: number) => canvas.height / 2 + (v - main.height / 2) * main.scale;
		const pad = 10;
		const boxes: Box[] = [];
		if (bonusBoard) {
			const b = context.stateGameDerived.bonusLayout();
			boxes.push({ x0: mx(b.x - (BONUS.width * b.scale) / 2) - pad, x1: mx(b.x + (BONUS.width * b.scale) / 2) + pad, y0: my(b.y - (BONUS.height * b.scale) / 2) - pad, y1: my(b.y + (BONUS.height * b.scale) / 2) + pad });
		} else {
			const b = context.stateGameDerived.boardLayout();
			const hw = (BOARD_SIZES.width * b.scale * FRAME_SCALE_X) / 2, hh = (BOARD_SIZES.height * b.scale * FRAME_SCALE_Y) / 2;
			boxes.push({ x0: mx(b.x - hw) - pad, x1: mx(b.x + hw) + pad, y0: my(b.y - hh) - pad, y1: my(b.y + hh) + pad });
		}
		const who = bonus ? 'freegame' : 'basegame';
		const art = CAST_ART[who];
		const portraitCaptain = bonusBoard ? context.stateGameDerived.bonusCast() : null;
		if (portraitCaptain) {
			const c = portraitCaptain;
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
		// the logo where it is really drawn (the corner, the band over the board, or portrait BONUS's upper left:
		// logoBand.ts logoBox) and the clock (top left)
		const L = logoBox(context);
		if (L) boxes.push({ x0: L.x0 - pad, x1: L.x1 + pad, y0: L.y0 < 1 ? -1e4 : L.y0 - pad, y1: L.y1 + pad });
		boxes.push({ x0: -1e4, x1: 120, y0: -1e4, y1: 36 });
		return boxes;
	});

	const shown = $derived.by(() =>
		sceneryFor(scene, portrait).filter((thing: Thing) => {
			const r = reachBox(thing);
			const box = { x0: sx(r.x0), y0: sy(r.y0), x1: sx(r.x1), y1: sy(r.y1) };
			// a lamp counts as on screen by its own body (its light may run off the edge)
			const body = thing.kind === 'hang' ? { x0: sx(thing.pivot.x - thing.len / thing.aspect / 2), y0: sy(thing.pivot.y), x1: sx(thing.pivot.x + thing.len / thing.aspect / 2), y1: sy(thing.pivot.y + thing.len) } : box;
			if (onScreenShare(body, canvas.width, canvas.height) < 0.6) return false;
			// glints, glimmers, bulbs and lit lamps are checked one by one below; everything else must clear every keep-out box
			return thing.kind === 'glints' || thing.kind === 'bulbs' || thing.kind === 'lit' || !keepOut.some((k) => overlaps(box, k));
		}),
	);
	$effect(() => {
		if (import.meta.env.DEV) (window as unknown as { __ttScenery: unknown }).__ttScenery = { keepOut, cover, shown: shown.map((t) => t.kind + ':' + ('key' in t ? t.key : '')), all: sceneryFor(scene, portrait).map((th) => { const r = reachBox(th); return { kind: th.kind, box: { x0: sx(r.x0), y0: sy(r.y0), x1: sx(r.x1), y1: sy(r.y1) } }; }) };
	});
	const clear = (x: number, y: number, r: number) => !keepOut.some((k) => overlaps({ x0: x - r, y0: y - r, x1: x + r, y1: y + r }, k));

	/** the board's box on screen (keepOut's first) */
	const housing = $derived(keepOut[0]);
	/** v23: where the sea rolls on this screen: each patch cut back to what the board leaves free */
	const swells = $derived(
		swellsFor(scene, portrait).flatMap((p) => {
			const swell = swellOn(p, cover);
			const box = swell.box;
			if (p.side === 'left') box.x1 = Math.min(box.x1, housing.x0);
			if (p.side === 'below') box.y0 = Math.max(box.y0, housing.y1);
			if (portrait) box.y1 = Math.min(box.y1, canvas.height * 0.79);
			return box.x1 - box.x0 > 40 && box.y1 - box.y0 > 14 ? [{ id: p.id, swell }] : [];
		}),
	);
	/** v23: the pennants run from the clock to the logo (over the band logo, to the screen's edge), no lower than the
	 *  band logo allows (logoBand.ts BUNTING_LOW). In the BONUS lounge the board stands up to the ceiling: one string
	 *  each side of it, over the lamps */
	const garlands = $derived.by(() => {
		const L = band ? null : logoBox(context);
		const fit = (low: number, y: number) => (low - y) / (ASPECT.ypBgBunting * 1.12);
		if (portrait) {
			// a phone's FREE GAME: over the logo at the upper left, right of the clock (the base game's logo fills that band)
			return scene === 'fg' && L && L.y0 >= 26 ? [{ x0: 86, x1: canvas.width, y: -4, maxWidth: fit(L.y0 - 6, -4) }] : [];
		}
		const from = 130, to = L ? L.x0 - 14 : canvas.width - 24;
		const deck = scene !== 'bonus';
		const maxWidth = deck ? Math.min(560 * cover.s, fit(Math.min(sy(122), housing.y0 - 12), -6)) : fit(sy(66), -6);
		if (maxWidth < 150) return []; // a phone on its side: no room for pennants that still read as flags
		if (deck) return [{ x0: from, x1: to, y: -6, maxWidth }];
		return [{ x0: from, x1: housing.x0 + 4 }, { x0: housing.x1 - 4, x1: to }].filter((g) => g.x1 - g.x0 > 200).map((g) => ({ ...g, y: -6, maxWidth, wind: 0.6 }));
	});
	/** v23: the lounge's window, its view tipping with the yacht (WindowView.svelte): it stands still at the board
	 *  (landscape), at the captain (portrait) */
	const pane = $derived(PANES[portrait ? 1 : 0]);
	const still = $derived.by(() => {
		const from = sx(pane.bottomLeft) + 40;
		const edges = keepOut.filter((k, i) => (portrait ? i > 0 : true) && k.x0 > from && k.y1 > sy(pane.top) && k.y0 < sy(pane.bottom)).map((k) => (k.x0 - cover.x) / cover.s);
		return Math.min(pane.right, ...edges);
	});

	/** one glint's life: grows, turns, fades; `u` 0..1 */
	const glintScale = (u: number) => (u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u) ** 1.5);
	/** the backdrop (only: the cast and the board stay lit, the board has its own scrim) dims under a big win so the
	 *  plate and the figure's celebration carry the screen (12-04) */
	const winDim = $derived(fx.bigWin ? 0.3 * Math.min(1, (clock.now - fx.bigWin.start) / 350) * (1 - exitProgress(fx.bigWin, clock.now)) : 0);
</script>

<Rectangle {...canvas} backgroundColor={GREY.paper} zIndex={-3} />
<FadeContainer show={!bonus} duration={600} zIndex={-2}>
	<Sprite key={portrait ? 'ypBgBasePortrait' : 'ypBgBase'} x={cover.x} y={cover.y} width={cover.width} height={cover.height} />
</FadeContainer>
<FadeContainer show={scene === 'fg'} duration={600} zIndex={-1}>
	<Sprite key={portrait ? 'ypBgFgPortrait' : 'ypBgFg'} x={cover.x} y={cover.y} width={cover.width} height={cover.height} />
</FadeContainer>
<FadeContainer show={scene === 'bonus'} duration={600} zIndex={-1}>
	<Sprite key={portrait ? 'ypBgBonusPortrait' : 'ypBgBonus'} x={cover.x} y={cover.y} width={cover.width} height={cover.height} />
	{#key portrait}
		<WindowView {pane} plate={portrait ? 'ypBgBonusPortrait' : 'ypBgBonus'} x={cover.x} y={cover.y} scale={cover.s} {still} />
	{/key}
</FadeContainer>

<!-- under the gulls, the boat and the clouds, over the plates -->
<Container zIndex={-0.6}>
	{#each swells as p (`${scene}-${portrait}-${p.id}`)}
		<SeaSwell {...p.swell} screenW={canvas.width} />
	{/each}
</Container>
<Container zIndex={-0.4}>
	{#each garlands as g, i (i)}
		<Garland {...g} />
	{/each}
</Container>

{#each shown as thing, i (`${scene}-${portrait}-${i}`)}
	{#if thing.kind === 'hang'}
		{@const w = (thing.len / thing.aspect) * cover.s}
		{@const h = thing.len * cover.s}
		{@const swing = Math.sin((t / thing.period) * Math.PI * 2 + thing.phase) * thing.swing + Math.sin(t * 0.37 + thing.phase) * thing.swing * 0.25}
		<Container x={sx(thing.pivot.x)} y={sy(thing.pivot.y)} rotation={swing}>
			{#if thing.halo}
				{@const flick = 0.5 + 0.5 * Math.sin(t * 7.3 + thing.phase) * Math.sin(t * 3.1)}
				<Sprite key={thing.halo.key} anchor={0.5} y={h * thing.halo.at} width={thing.halo.size * cover.s * (0.96 + 0.06 * flick)} height={thing.halo.size * cover.s * (0.96 + 0.06 * flick)} alpha={0.5 + 0.3 * flick} rotation={t * 0.05} />
			{/if}
			<Sprite key={thing.key} anchor={{ x: 0.5, y: 0 }} width={w} height={h} />
		</Container>
	{:else if thing.kind === 'gull'}
		{@const g = gullAt(thing, t)}
		{@const f = GULL_FRAMES[g.key]}
		{@const w = ((thing.size * f.w) / GULL_FRAMES.ypBgGull2.w) * g.depth * cover.s}
		<Container x={sx(g.x)} y={sy(g.y)} rotation={g.tilt} scale={{ x: g.face, y: 1 }}>
			<Sprite key={g.key} anchor={f.eye} width={w} height={w * ASPECT[g.key]} />
		</Container>
	{:else if thing.kind === 'drift'}
		{@const w = thing.width * cover.s}
		<!-- behind the pennants -->
		<Sprite zIndex={-0.5} key={thing.key} anchor={0.5} x={sx(thing.at.x + thing.travel * Math.sin((t / thing.period) * Math.PI * 2 + thing.phase))} y={sy(thing.at.y + Math.sin(t * 0.5 + thing.phase) * 3)} width={w} height={w * ASPECT[thing.key]} />
	{:else if thing.kind === 'sail'}
		{@const b = sailAt(thing, t)}
		{@const w = thing.width * cover.s}
		<Container x={sx(b.x)} y={sy(b.y)} rotation={b.rock} scale={{ x: b.face, y: 1 }}>
			<Sprite key="ypBgSail" anchor={{ x: 0.5, y: 0.97 }} width={w} height={w * ASPECT.ypBgSail} />
		</Container>
	{:else if thing.kind === 'beacon'}
		{@const local = (((t + thing.phase) % thing.every) + thing.every) % thing.every}
		<!-- the lighthouse's character: two short flashes, then dark -->
		{#each [0, 0.6] as at, j (j)}
			{@const u = (local - at) / 0.45}
			{#if u >= 0 && u < 1}
				{@const k = Math.sin(Math.PI * u) * (j ? 0.78 : 1)}
				<Sprite key="ypBgFlash" anchor={0.5} x={sx(thing.at.x)} y={sy(thing.at.y + (thing.rides ? rock(t, thing.at.x, pane, still) : 0))} width={thing.size * cover.s * k} height={thing.size * ASPECT.ypBgFlash * cover.s * k} alpha={Math.min(1, k * 1.4)} rotation={u * 0.35} />
			{/if}
		{/each}
	{:else if thing.kind === 'bulbs'}
		<!-- a run of light travels along the string: each bulb brightens as it passes -->
		{#each thing.at as p, j (j)}
			{@const u = (((t / thing.every - j / 7) % 1) + 1) % 1}
			{@const on = Math.max(0, 1 - u * 4)}
			{#if on > 0.02 && clear(sx(p.x), sy(p.y), thing.size * cover.s)}
				{@const w = ((thing.size / BULB_GLASS.d) * (1 + 0.18 * on)) * cover.s}
				<Sprite key="ypBgBulb" anchor={{ x: BULB_GLASS.x, y: BULB_GLASS.y }} x={sx(p.x)} y={sy(p.y)} width={w} height={w * ASPECT.ypBgBulb} alpha={on} />
			{/if}
		{/each}
	{:else if thing.kind === 'lit'}
		<!-- the painted lamps brighten in turn, hold a moment and settle back (a lamp under the board, the cast or the
		     bar is not lit: it would be something moving behind them) -->
		{#each thing.lamps as l, j (l.key)}
			{@const u = (((t + thing.phase) / thing.every - j * 0.16) % 1 + 1) % 1}
			{@const on = u < 0.1 ? u / 0.1 : u < 0.3 ? 1 : u < 0.5 ? 1 - (u - 0.3) / 0.2 : 0}
			{@const cx = sx((l.box.x0 + l.box.x1) / 2)}
			{@const cy = sy((l.box.y0 + l.box.y1) / 2)}
			{#if on > 0.02 && !keepOut.some((k) => overlaps({ x0: sx(l.box.x0), y0: sy(l.box.y0), x1: sx(l.box.x1), y1: sy(l.box.y1) }, k))}
				<Sprite key={l.key} anchor={0.5} x={cx} y={cy} width={(l.box.x1 - l.box.x0) * cover.s} height={(l.box.y1 - l.box.y0) * cover.s} alpha={on * 0.95} />
			{/if}
		{/each}
	{:else if thing.kind === 'glints'}
		{@const cycle = (((t + thing.phase) % thing.every) + thing.every) % thing.every}
		{@const run = cycle / 1.6}
		{#if run < 1}
			{@const p = along(thing.path, run)}
			{#if clear(sx(p.x), sy(p.y), thing.size * cover.s * 0.5)}
				<Sprite key="ypSparkle" anchor={0.5} x={sx(p.x)} y={sy(p.y)} width={thing.size * cover.s * glintScale(run)} height={thing.size * cover.s * glintScale(run)} rotation={run * 2.2} />
			{/if}
		{/if}
		{#each [0.18, 0.55, 0.86] as at, j (j)}
			{@const u = ((((t + thing.phase * 1.7 + j * 1.9) % 3.7) + 3.7) % 3.7) / 0.9}
			{@const p = along(thing.path, at)}
			{#if u < 1 && clear(sx(p.x), sy(p.y), thing.size * cover.s * 0.35)}
				<Sprite key="ypSparkle" anchor={0.5} x={sx(p.x)} y={sy(p.y)} width={thing.size * 0.7 * cover.s * glintScale(u)} height={thing.size * 0.7 * cover.s * glintScale(u)} />
			{/if}
		{/each}
	{/if}
{/each}

{#if band}
	<!-- the logo over the board, riding a slow swell; it steps aside for the balloon pick, whose title ticket hangs
	     in the same band (YachtFx) -->
	<Container alpha={fx.balloons ? Math.max(0, 1 - (clock.now - fx.balloons.start) / 250) : 1}>
		<LogoSprite x={band.x - band.w / 2} y={band.y + Math.sin(t * 0.9) * band.h * 0.03} width={band.w} height={band.h} />
	</Container>
{/if}

{#if winDim > 0.004}
	<Rectangle {...canvas} backgroundColor={GREY.ink} alpha={winDim} />
{/if}
