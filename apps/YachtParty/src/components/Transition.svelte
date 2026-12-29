<script lang="ts">
	/**
	 * The two scene changes, staged like the reference's filmed transitions: one
	 * continuous camera move with the cast in it, a white-out that hides the scene
	 * swap, and the destination revealed out of it (TIMING.transition).
	 *
	 * Into the BONUS (6.5 s, the scene swaps at 3.25 under the white, the first round
	 * starts at 4.3): the host, close up on the pier, points; a firework rocket leaves
	 * his hand and arcs into the sky over the harbour, the camera rushing in after it;
	 * a star swells where it goes up and it bursts (ray burst, firework, confetti);
	 * white; out of the smoke the camera pulls back onto the party (the BONUS board).
	 *
	 * Back to the harbour (3.77 s, the swap at 1.5): the captain cheers while coins
	 * pour at the camera, the camera pushing in; white; the camera pulls back onto the
	 * host, coins and roses raining round him; a paper fog rolls over and clears onto
	 * the base board. (Art batch B: ypRocket, ypBurst, ypFirework, ypPuff, ypCoinFace,
	 * ypRose; the feature plates are Stone's picks of 12-06, the FREE GAME's foredeck and the BONUS lounge.)
	 *
	 * Both backgrounds are the scene plates the game stands on (Background.svelte):
	 * at zoom 1 the film's plate is the game's own, so the reveal has no jump.
	 */
	import { Container, Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, keyed, easeOutCubic, easeInOut } from '../game/clock.svelte';
	import { CAST_ART } from '../game/stageLayout';
	import { castMeasure } from '../game/castSet';
	import { TIMING } from '../game/refTiming';
	import type { CastSpine43 } from '../game/castSpine43';
	import CastFigure from './CastFigure.svelte';
	import SeaSwell from './SeaSwell.svelte';
	import WindowView from './WindowView.svelte';
	import { swellsFor, swellOn, PANES } from '../game/backgroundScene';
	import { featureArt } from '../game/featureArt.svelte';

	const context = getContext();
	const tr = $derived(fx.transition);
	const t = $derived(tr ? Math.max(0, (clock.now - tr.start) / 1000) : 0);
	const enter = $derived(tr?.dir === 'toBonus');
	const E = TIMING.transition.entry;
	const X = TIMING.transition.exit;

	// ── the plates, exactly as Background.svelte covers the screen with them ──
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.width / canvas.height < 0.8);
	const plate = $derived(portrait ? [1080, 1920] : [1920, 1080]);
	const cover = $derived.by(() => {
		const s = Math.max(canvas.width / plate[0], canvas.height / plate[1]);
		return { width: plate[0] * s, height: plate[1] * s, x: (canvas.width - plate[0] * s) / 2, y: (canvas.height - plate[1] * s) / 2 };
	});
	/** a point of the plate (0..1) on the screen at zoom 1 */
	const on = (u: number, v: number) => ({ x: cover.x + u * cover.width, y: cover.y + v * cover.height });
	// where the rocket bursts in the harbour's sky (clear of the sun, over the sea between the lighthouse and the
	// board), and the point the camera pushes toward; on the feature's plate, where the smoke rolls out and the
	// coins pour from (vanish) and the camera's focus: the FREE GAME deck's sail boat on the horizon, the BONUS
	// lounge's lighthouse in its left window (backgroundScene.ts FG / BONUS, measured 12-06; the portrait plates
	// are provisional crops of the middle: the horizon, the middle window)
	const featurePlate = $derived(context.stateGame.feature === 'BONUS' ? 'bonus' : 'fg');
	const mineVanish = $derived(portrait ? on(0.36, 0.2) : on(0.31, 0.21));
	const baseFocus = $derived(portrait ? on(0.38, 0.26) : on(0.31, 0.27));
	const featureVanish = $derived(
		featurePlate === 'bonus' ? (portrait ? on(0.45, 0.42) : on(0.186, 0.405)) : portrait ? on(0.5, 0.45) : on(0.7, 0.414),
	);
	const featureFocus = $derived(
		featurePlate === 'bonus' ? (portrait ? on(0.45, 0.45) : on(0.2, 0.45)) : portrait ? on(0.5, 0.5) : on(0.62, 0.45),
	);
	const unit = $derived(Math.min(canvas.width, canvas.height));

	/** the camera: zoom `z` about screen point `f` (f stays put, so the plate always covers the screen) */
	const camera = (f: { x: number; y: number }, z: number) => ({ x: f.x * (1 - z), y: f.y * (1 - z), scale: z });
	const toScreen = (cam: { x: number; y: number; scale: number }, p: { x: number; y: number }) => ({ x: cam.x + p.x * cam.scale, y: cam.y + p.y * cam.scale });

	// which half of the film: the scene we leave, then the one we arrive in
	const first = $derived(t < (enter ? TIMING.transition.toBonusSwitch : TIMING.transition.toBaseSwitch));
	const zoom = $derived(
		enter
			? first
				? keyed(E.pushIn, t)
				: 1 + (E.pullBackFrom - 1) * (1 - easeOutCubic(Math.min(1, (t - TIMING.transition.toBonusSwitch) / E.pullBack)))
			: first
				? 1 + (X.pushInTo - 1) * easeInOut(Math.min(1, t / TIMING.transition.toBaseSwitch))
				: 1 + (X.pullBackFrom - 1) * (1 - easeOutCubic(Math.min(1, (t - TIMING.transition.toBaseSwitch) / X.pullBack))),
	);
	const focus = $derived(enter ? (first ? baseFocus : featureFocus) : first ? featureFocus : baseFocus);
	const cam = $derived(camera(focus, zoom));
	const plateKey = $derived(
		(enter ? first : !first)
			? portrait ? 'ypBgBasePortrait' : 'ypBgBase'
			: featurePlate === 'bonus' ? (portrait ? 'ypBgBonusPortrait' : 'ypBgBonus') : portrait ? 'ypBgFgPortrait' : 'ypBgFg',
	);

	/** v23: the film's plate moves as the game's own does (Background.svelte): the sea left of the figure, the lounge's window */
	const plateScene = $derived((enter ? first : !first) ? 'base' : featurePlate === 'bonus' ? 'bonus' : 'fg');
	const lay = $derived({ x: cover.x, y: cover.y, s: cover.width / plate[0] });

	const filmAlpha = $derived(keyed(enter ? E.film : X.film, t));
	const white = $derived(keyed(enter ? E.white : X.white, t));
	const fog = $derived(enter ? 0 : keyed(X.fog, t));
	/**
	 * 12-13 (review: Low quality assets / Poor animations): the white-out and the fog were flat paper rectangles. The
	 * peak is now a painted wall the screen fills with (art 2026-12-13-cards-transitions, 1536 x 1024, flattened opaque): into the BONUS a bank of firework smoke, ribbons and stars; back to the harbour a wave of sea spray,
	 * petals and coins, and the fog is that spray washing over once more. The wall always stands at least 1.3 x the
	 * screen's cover size (1.36, the drift included), so its canvas edges never show at any ratio: it rolls in shrinking onto the screen as
	 * it fades up, drifts while it hides the swap, and blows outward as it clears.
	 */
	const WALL = { w: 1536, h: 1024 };
	const wallCover = $derived(Math.max(canvas.width / WALL.w, canvas.height / WALL.h));
	const wallKey = $derived(enter ? 'ypWipeInto' : 'ypWipeBack');
	/** the white curve's hold ends here: before it the wall rolls in, after it the wall blows out */
	const holdEnd = $derived((enter ? E.white : X.white)[2][0]);
	const wall = (a: number, leaving: boolean, drift: number) => ({
		scale: wallCover * (leaving ? 1.36 + 0.4 * (1 - a) : 1.36 + 0.18 * (1 - a)),
		x: canvas.width / 2 + drift * canvas.width * 0.02,
		y: canvas.height / 2 + (leaving ? -(1 - a) * canvas.height * 0.06 : (1 - a) * canvas.height * 0.05),
	});
	const shakeAmp = $derived(enter ? keyed(E.shake, t) : 0);
	const shake = $derived({ x: Math.sin(t * 73) * shakeAmp * unit, y: Math.cos(t * 59) * shakeAmp * unit * 0.7 });

	// ── the figure in the film: the host on the pier, the captain on the feature plate ──
	const who = $derived<'host' | 'captain'>(enter ? 'host' : first ? 'captain' : 'host');
	const A = $derived(CAST_ART[who === 'host' ? 'basegame' : 'freegame']);
	const figureScale = $derived(
		Math.min((canvas.height * (portrait ? 0.6 : 0.8)) / A.height, (canvas.width * 0.92) / (A.reachLeft + A.bodyRight)),
	);
	const figureX = $derived(canvas.width * (portrait ? 0.6 : who === 'captain' ? 0.74 : 0.64));
	const figureSole = $derived(canvas.height * (portrait ? 0.95 : 0.985));
	const showFigure = $derived(enter ? first : true);

	// the lit fuse in his hand (world units), then the spark it throws
	// inherited hook: the host has no fuse (null), kept until the beat table is rewritten
	const fuseDef = castMeasure('basegame').fuse;
	let figure: CastSpine43 | null = null;
	let fuse = $state<{ x: number; y: number } | null>(null);
	let thrownFrom = $state<{ x: number; y: number } | null>(null);
	let played = '';
	/** the host has no fuse: the rocket leaves his pointing hand (the reach toward the board, at shoulder height) */
	const handGuess = () => ({ x: figureX - A.reachLeft * figureScale * 0.78, y: figureSole - A.height * figureScale * 0.74 });
	const fuseTip = (f: CastSpine43) => {
		if (!fuseDef) return null;
		const p = f.pointOn(fuseDef.slot, fuseDef.attachment, fuseDef.u, fuseDef.v);
		return p ? { x: f.view.x + p.x * f.view.scale.x, y: f.view.y + p.y * f.view.scale.y } : null;
	};
	const ready = (f: CastSpine43 | null) => {
		figure = f;
		played = '';
		if (!f) return;
		if (enter) f.play('idle', ['idle'], true);
		else f.play('win_big', ['win_big_loop']);
		played = enter ? 'idle' : 'win_big';
	};
	const tick = (f: CastSpine43) => {
		if (!enter) return;
		if (t >= E.pointAt && played === 'idle') {
			// the point, timed so its `throw` lands on E.throwAt
			const throwIn = castMeasure('basegame').clips.gaze.events.find((e) => e.name === 'throw')?.at ?? 0.62;
			f.play('gaze', ['idle'], false, Math.max(0, throwIn - (E.throwAt - t)));
			played = 'gaze';
		}
		const tip = fuseTip(f);
		if (t >= E.rocketLit && t < E.throwAt) fuse = tip;
		else fuse = null;
		if (t >= E.throwAt && !thrownFrom) thrownFrom = tip ?? handGuess();
	};
	$effect(() => {
		// a new transition starts clean
		if (tr) {
			thrownFrom = null;
			fuse = null;
		}
	});

	// the rocket's arc from his hand into the sky (world units): its nose leads along its path (the drawing's nose
	// points ROCKET_NOSE from +x, install_batch_b.py fx), shrinking as it goes up
	const spark = $derived.by(() => {
		if (!enter || !thrownFrom || t < E.throwAt || t > E.sparkIn) return null;
		const p = Math.min(1, (t - E.throwAt) / (E.sparkIn - E.throwAt));
		const q = easeInOut(p);
		const from = thrownFrom;
		const to = mineVanish;
		const mid = { x: (from.x + to.x) / 2, y: Math.min(from.y, to.y) - canvas.height * 0.25 };
		const point = (u: number) => ({
			x: (1 - u) ** 2 * from.x + 2 * (1 - u) * u * mid.x + u * u * to.x,
			y: (1 - u) ** 2 * from.y + 2 * (1 - u) * u * mid.y + u * u * to.y,
		});
		const a = point(Math.max(0, q - 0.02));
		const b = point(Math.min(1, q + 0.02));
		const rotation = Math.atan2(b.y - a.y, b.x - a.x) - ROCKET_NOSE;
		const size = unit * (0.24 - 0.17 * q);
		return { head: point(q), size, rotation, trail: [0.035, 0.07, 0.105, 0.14, 0.175, 0.21].map((d) => point(Math.max(0, q - d))) };
	});
	// a star swelling where the rocket goes up, then the burst there (screen units)
	const glow = $derived(enter && first ? keyed(E.launchGlow, t) : 0);
	const blastP = $derived(enter && t >= E.blastAt ? Math.min(1, (t - E.blastAt) / E.blastGrow) : 0);
	const blastAt = $derived(toScreen(cam, mineVanish));
	/** what the burst throws: stars, ribbons, roses, confetti (art batch B) */
	const CONFETTI = ['ypStar', 'ypRibbon', 'ypRose', 'ypConfetti'] as const;
	/** the rocket drawing's nose, radians from +x (screen y down; install_batch_b.py fx measures -46.9 deg) */
	const ROCKET_NOSE = (-46.9 * Math.PI) / 180;
	/** the smaller bursts after the first: start (share of the blast), screen point, size (of `unit`), turn */
	const VOLLEY = [
		{ at: 0.18, x: 0.72, y: 0.22, s: 0.42, r: 0.5 },
		{ at: 0.32, x: 0.22, y: 0.62, s: 0.38, r: -0.4 },
		{ at: 0.46, x: 0.62, y: 0.7, s: 0.34, r: 1.1 }
	];
	const debris = Array.from({ length: 12 }, (_, i) => ({ a: i * 2.399 + 0.3, r: 0.75 + (i % 4) * 0.18, s: 0.7 + (i % 3) * 0.35, spin: i % 2 ? 1 : -1 }));
	// smoke rolling out of the doorway as the camera pulls back
	const puffs = Array.from({ length: 8 }, (_, i) => ({ a: i * 0.785 + 0.2, r: 0.55 + (i % 3) * 0.2, s: 0.9 + (i % 2) * 0.5 }));
	const puffP = $derived(enter && !first ? Math.min(1, (t - TIMING.transition.toBonusSwitch) / E.smokeClear) : 0);
	const puffFrom = $derived(toScreen(cam, featureVanish));

	// coins pouring at the camera (exit, screen units)
	const pour = Array.from({ length: 30 }, (_, i) => ({ start: 0.1 + i * 0.032, a: i * 2.399, r: 0.35 + (i % 5) * 0.13, spin: (i % 2 ? 1 : -1) * (6 + (i % 4) * 2) }));
	const pourFrom = $derived(toScreen(cam, featureVanish));
	// coins and roses raining round the host (exit, screen units)
	const rain = Array.from({ length: 30 }, (_, i) => ({ start: 1.55 + (i % 10) * 0.12 + Math.floor(i / 10) * 0.05, x: ((i * 0.618) % 1) * 0.94 + 0.03, spin: (i % 2 ? 1 : -1) * (5 + (i % 3) * 2), size: 0.07 + (i % 4) * 0.02 }));
</script>

{#if tr}
	<Container eventMode="static">
		{#if filmAlpha > 0}
			<Container alpha={filmAlpha} x={shake.x} y={shake.y}>
				<!-- the world: the plate and the figure, under the camera -->
				<Container x={cam.x} y={cam.y} scale={cam.scale}>
					<Sprite key={plateKey} x={cover.x} y={cover.y} width={cover.width} height={cover.height} zIndex={-5} />
					{#key plateKey}
						<Container zIndex={-4}>
							{#if plateScene === 'bonus'}
								<WindowView pane={PANES[portrait ? 1 : 0]} plate={portrait ? 'ypBgBonusPortrait' : 'ypBgBonus'} x={lay.x} y={lay.y} scale={lay.s} still={portrait ? 450 : 600} />
							{/if}
							{#each swellsFor(plateScene, portrait) as p (p.id)}
								<SeaSwell {...swellOn(p, lay, portrait ? undefined : 780)} screenW={canvas.width} />
							{/each}
						</Container>
					{/key}
					{#if showFigure}
						{#key `${tr.start}-${who}`}
							<Container>
								<CastFigure {who} label={`tt-transition-${who}`} x={figureX} y={figureSole + A.sole * figureScale} scale={figureScale} onready={ready} ontick={tick} />
							</Container>
						{/key}
					{/if}
					{#if fuse}
						{@const flicker = 0.75 + 0.5 * Math.abs(Math.sin(clock.now / 45))}
						<Sprite key="ypSparkle" anchor={0.5} x={fuse.x} y={fuse.y} width={unit * 0.11 * flicker} height={unit * 0.11 * flicker} />
					{/if}
					{#if spark}
						{#each spark.trail as p, i (i)}
							<Sprite key="ypSparkle" anchor={0.5} x={p.x} y={p.y} width={spark.size * (0.7 - i * 0.09)} height={spark.size * (0.7 - i * 0.09)} alpha={0.85 - i * 0.12} rotation={t * 5 + i} />
						{/each}
						<Sprite key="ypRocket" anchor={0.5} x={spark.head.x} y={spark.head.y} width={spark.size} height={spark.size} rotation={spark.rotation} />
					{/if}
					{#if glow > 0}
						<Sprite key="ypBurst" anchor={0.5} x={mineVanish.x} y={mineVanish.y} width={unit * 0.35 * (0.6 + glow)} height={unit * 0.35 * (0.6 + glow)} alpha={glow} rotation={t * 2} />
					{/if}
				</Container>

				<!-- the burst, from the sky point to the whole screen -->
				{#if blastP > 0 && blastP < 1}
					{@const grow = easeOutCubic(blastP)}
					<!-- 12-06: the painted burst is ~440 px in the sheet, so no piece grows past about twice that (one burst blown
					     up to the whole screen went soft); a volley of smaller bursts fills the sky instead -->
					<Sprite key="ypBurst" anchor={0.5} x={blastAt.x} y={blastAt.y} width={unit * (0.4 + grow * 0.8)} height={unit * (0.4 + grow * 0.8)} rotation={blastP * 0.6} alpha={1 - 0.6 * grow} />
					<Sprite key="ypFirework" anchor={0.5} x={blastAt.x + (canvas.width / 2 - blastAt.x) * grow * 0.45} y={blastAt.y + (canvas.height / 2 - blastAt.y) * grow * 0.45} width={unit * (0.3 + grow * 0.5)} height={unit * (0.3 + grow * 0.5)} rotation={(grow - 0.5) * 0.12} />
					{#each VOLLEY as v, i (i)}
						{@const vp = Math.max(0, Math.min(1, (blastP - v.at) / (1 - v.at)))}
						{#if vp > 0}
							<Sprite key="ypFirework" anchor={0.5} x={canvas.width * v.x} y={canvas.height * v.y} width={unit * v.s * (0.3 + 0.7 * easeOutCubic(vp))} height={unit * v.s * (0.3 + 0.7 * easeOutCubic(vp))} rotation={v.r} />
						{/if}
					{/each}
					{#each debris as d, i (i)}
						<Sprite
							key={CONFETTI[i % CONFETTI.length]}
							anchor={0.5}
							x={blastAt.x + Math.cos(d.a) * grow * d.r * canvas.width}
							y={blastAt.y + Math.sin(d.a) * grow * d.r * canvas.height * 0.8}
							width={unit * 0.045 * d.s * (1 + grow * 2.5)}
							height={unit * 0.045 * d.s * (1 + grow * 2.5)}
							rotation={d.spin * grow * 4}
						/>
					{/each}
				{/if}

				<!-- smoke rolling out of the doorway the camera pulls back from -->
				{#if puffP > 0 && puffP < 1}
					{#each puffs as p, i (i)}
						{@const go = easeOutCubic(puffP)}
						<Sprite
							key="ypPuff"
							anchor={0.5}
							x={puffFrom.x + Math.cos(p.a) * go * p.r * canvas.width}
							y={puffFrom.y + Math.sin(p.a) * go * p.r * canvas.height * 0.7}
							width={unit * 0.4 * p.s * (1 + go * 1.6)}
							height={unit * 0.4 * p.s * (1 + go * 1.6)}
							alpha={1 - puffP}
						/>
					{/each}
				{/if}

				<!-- exit: coins pouring at the camera -->
				{#if !enter && first}
					{#each pour as c, i (i)}
						{@const p = Math.max(0, Math.min(1, (t - c.start) / 0.8))}
						{#if p > 0 && p < 1}
							{@const go = easeInOut(p)}
							{@const size = unit * (0.05 + p * p * 0.42)}
							<Container
								x={pourFrom.x + Math.cos(c.a) * go * c.r * canvas.width + go * canvas.width * 0.3}
								y={pourFrom.y + Math.sin(c.a) * go * c.r * canvas.height * 0.55 - Math.sin(p * Math.PI) * unit * 0.1}
								rotation={p * c.spin * 0.15}
							>
								<Sprite key="ypSparkle" anchor={0.5} width={size * 1.5} height={size * 1.5} alpha={0.5 * (1 - p)} rotation={t * 3} />
								<Sprite key="ypCoinFace" anchor={0.5} width={size * Math.max(0.12, Math.abs(Math.cos(t * c.spin)))} height={size} />
							</Container>
						{/if}
					{/each}
				{/if}
				<!-- exit: coins and roses raining round the host -->
				{#if !enter && !first}
					{#each rain as c, i (i)}
						{@const age = t - c.start}
						{#if age > 0 && age < 1.5}
							<Container x={c.x * canvas.width + Math.sin(age * 3 + i) * unit * 0.03} y={-unit * 0.1 + age * age * canvas.height * 0.6} rotation={age * c.spin * 0.12}>
								<Sprite key={i % 3 === 2 ? 'ypRose' : 'ypCoinFace'} anchor={0.5} width={unit * c.size * (i % 3 === 2 ? 1.2 : Math.max(0.12, Math.abs(Math.cos(age * c.spin))))} height={unit * c.size * (i % 3 === 2 ? 1.2 : 1)} />
							</Container>
						{/if}
					{/each}
				{/if}
			</Container>
		{/if}

		{#if white > 0}
			{#if featureArt.ready}
				{@const w = wall(white, t > holdEnd, Math.sin(t * 1.3))}
				<Sprite key={wallKey} anchor={0.5} x={w.x} y={w.y} width={WALL.w * w.scale} height={WALL.h * w.scale} alpha={Math.min(1, white * 1.15)} />
			{:else}
				<!-- paint-ok: a slow link before the feature's parts are in: the painted smoke puffs alone, no flat colour -->
				{#each [0, 1, 2, 3, 4, 5, 6, 7] as i (i)}
					<Sprite key="ypPuff" anchor={0.5} x={canvas.width * ((i % 4) / 3)} y={canvas.height * (i < 4 ? 0.3 : 0.75)} width={unit * 1.1} height={unit * 1.1} alpha={white} />
				{/each}
			{/if}
		{/if}
		{#if fog > 0}
			{#if featureArt.ready}
				{@const w = wall(fog / X.fog[1][1], t > X.fog[2][0], -Math.sin(t * 1.1))}
				<!-- the spray once more (turned over, so it is not the same wall twice), washing over the harbour and clearing onto the board -->
				<Sprite key="ypWipeBack" anchor={0.5} x={w.x} y={w.y} width={WALL.w * w.scale} height={WALL.h * w.scale} rotation={Math.PI} alpha={fog} />
			{/if}
			{#each [0, 1, 2, 3, 4, 5] as i (i)}
				<Sprite
					key="ypPuff"
					anchor={0.5}
					x={canvas.width * (i / 5)}
					y={canvas.height * (1.05 - (t - X.fog[0][0]) * 0.55) - (i % 2) * unit * 0.15}
					width={unit * 0.75}
					height={unit * 0.75}
					alpha={fog}
				/>
			{/each}
		{/if}
	</Container>
{/if}
