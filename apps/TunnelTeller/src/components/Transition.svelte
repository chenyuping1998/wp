<script lang="ts">
	import { SMOOTH_MOTION, beatAt, beatPos, jitter, jitterAt, goldKey } from '../game/drawnTime';
	/**
	 * The two scene changes, staged like the reference's filmed transitions (TIMING.transition; the beats are the
	 * reference's and do not move), drawn frame by frame since 12-14 (Stone: no tweened / generated feel, the
	 * standard is a hand animator's): hard cuts, effects as drawing sequences on twos and threes, things arrive
	 * and leave by shape, never by alpha.
	 *
	 * Into the BONUS (6.5 s, the scene swaps at 3.25 under the cloud, the first round starts at 4.3): cut to the old
	 * miner close up in the mine; he points with his lit fuse (three-drawing spark); the spark leaves it (three flight
	 * drawings) and arcs into the tunnel, the camera rushing in after it; the hit and bloom at the tunnel mouth, the
	 * smoke front rushing over the camera, the full cloud boiling while its fire dies; the cloud breaks open (five
	 * drawings) straight onto the live vault, the stage camera pulling back out of the doorway (transitionCamera.ts).
	 *
	 * Back to the mine (3.77 s, the swap at 1.5): cut to the teller cheering in the vault while gold (tumbling
	 * nuggets, flipping coins: six drawings each) pours out of the vault door at the camera, the camera pushing into
	 * the doorway; the dust gathers, boils and clears; the camera pulls back out of the mine tunnel onto the miner,
	 * hat off, gold raining round him; the dust gathers once more and clears onto the base board.
	 *
	 * Both backgrounds are the scene plates the game stands on (Background.svelte).
	 */
	import { Container, Sprite, Rectangle } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, keyed, easeOutCubic, easeInOut } from '../game/clock.svelte';
	import { GREY } from '../game/constants';
	import { CAST_ART } from '../game/stageLayout';
	import { CAST_MEASURE } from '../game/castMeasure';
	import { TIMING } from '../game/refTiming';
	import type { CastSpine43 } from '../game/castSpine43';
	import CastFigure from './CastFigure.svelte';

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
	// where the tunnels vanish, and the points the camera pushes toward (measured on the plates)
	const mineVanish = $derived(portrait ? on(0.083, 0.62) : on(0.052, 0.53));
	const mineFocus = $derived(portrait ? on(0.15, 0.6) : on(0.13, 0.52));
	const vaultVanish = $derived(portrait ? on(0.046, 0.645) : on(0.045, 0.585));
	const vaultFocus = $derived(portrait ? on(0.13, 0.63) : on(0.12, 0.56));
	const unit = $derived(Math.min(canvas.width, canvas.height));
	/** the blast cloud (1280x853) covering the screen at any aspect */
	const wipe = $derived.by(() => {
		// 12-14: in portrait the landscape drawing is turned a quarter (its left, where the smoke comes from, at the
		// bottom): a cover fit of the unturned art showed only its middle 27%, which is empty in the clearing drawings
		const [aw, ah] = portrait ? [853, 1280] : [1280, 853];
		const s = Math.max(canvas.width / aw, canvas.height / ah) * 1.12;
		return { w: 1280 * s, h: 853 * s, rotation: portrait ? -Math.PI / 2 : 0 };
	});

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
	const focus = $derived(enter ? (first ? mineFocus : vaultFocus) : first ? vaultFocus : mineFocus);
	const cam = $derived(camera(focus, zoom));
	const plateKey = $derived(
		(enter ? first : !first) ? (portrait ? 'ttBgBasePortrait' : 'ttBgBase') : portrait ? 'ttBgBonusPortrait' : 'ttBgBonus',
	);

	// 12-14 (hand-drawn pass): the entry film cuts in and out (no dissolve). It ends at the swap, under the
	// opaque cloud; the smoke then breaks open straight onto the live BONUS scene.
	const filmAlpha = $derived(enter ? (t >= E.cutIn && t < TIMING.transition.toBonusSwitch ? 1 : 0) : t >= X.cutIn && t < X.filmEnd ? 1 : 0);
	const shakeAmp = $derived(enter ? keyed(E.shake, t) : 0);
	// drawn effects are exposed on twos / threes (24 fps base): everything that belongs to a drawing steps with it
	const beat = (n: number) => beatAt(t, n);
	// the shake is a new offset per drawing (on twos), not a sine

	// ── the figure in the film: the miner in the mine, the teller in the vault ──
	const who = $derived<'miner' | 'teller'>(enter ? 'miner' : first ? 'teller' : 'miner');
	const A = $derived(CAST_ART[who === 'miner' ? 'basegame' : 'freegame']);
	const figureScale = $derived(
		Math.min((canvas.height * (portrait ? 0.6 : 0.8)) / A.height, (canvas.width * 0.92) / (A.reachLeft + A.bodyRight)),
	);
	const figureX = $derived(canvas.width * (portrait ? 0.6 : who === 'teller' ? 0.74 : 0.64));
	const figureSole = $derived(canvas.height * (portrait ? 0.95 : 0.985));
	const showFigure = $derived(enter ? first : true);

	// the lit fuse in his hand (world units), then the spark it throws
	const fuseDef = CAST_MEASURE.basegame.fuse;
	let figure: CastSpine43 | null = null;
	let fuse = $state<{ x: number; y: number } | null>(null);
	let thrownFrom = $state<{ x: number; y: number } | null>(null);
	let played = '';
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
			const throwIn = CAST_MEASURE.basegame.clips.gaze.events.find((e) => e.name === 'throw')?.at ?? 0.62;
			f.play('gaze', ['idle'], false, Math.max(0, throwIn - (E.throwAt - t)));
			played = 'gaze';
		}
		const tip = fuseTip(f);
		if (t >= E.fuseLit && t < E.throwAt) fuse = tip;
		else fuse = null;
		if (t >= E.throwAt && !thrownFrom && tip) thrownFrom = tip;
	};
	$effect(() => {
		// a new transition starts clean
		if (tr) {
			thrownFrom = null;
			fuse = null;
		}
	});

	// the spark's arc from his fuse into the tunnel (world units): the comet's head leads along its
	// path (the drawing's head points 20 degrees above +x), shrinking as it goes in
	const spark = $derived.by(() => {
		if (!enter || !thrownFrom || t < E.throwAt || t > E.sparkIn) return null;
		// 12-16: placed every frame (12-14: once per drawing, on twos); its three drawings still change on their own
		const p = Math.min(1, ((SMOOTH_MOTION ? t : beat(2) / 12) - E.throwAt) / (E.sparkIn - E.throwAt));
		if (p < 0) return null;
		const q = easeInOut(p);
		const from = thrownFrom;
		const to = mineVanish;
		// 12-14: the drawn comet is bigger than the old dot: the arc clears his hat (0.25 crossed his face)
		const mid = { x: (from.x + to.x) / 2, y: Math.min(from.y, to.y) - canvas.height * 0.36 };
		const point = (u: number) => ({
			x: (1 - u) ** 2 * from.x + 2 * (1 - u) * u * mid.x + u * u * to.x,
			y: (1 - u) ** 2 * from.y + 2 * (1 - u) * u * mid.y + u * u * to.y,
		});
		const a = point(Math.max(0, q - 0.02));
		const b = point(Math.min(1, q + 0.02));
		// the three flight drawings point along +x: the comet leaving the fuse, the long smear through the arc, the dying one
		const rotation = Math.atan2(b.y - a.y, b.x - a.x);
		const size = unit * (0.3 - 0.2 * q);
		const frame = p < 0.12 ? 1 : p < 0.82 ? 2 : 3;
		return { head: point(q), size, rotation, frame };
	});
	// the tunnel lighting up before it blows, then the blast at the vanishing point (screen units)
	// ── the blast, drawn: four growth drawings at the tunnel mouth, then the full-screen cloud boiling on threes
	// (three drawings), then three drawings of it breaking open onto the vault. No alpha anywhere: smoke arrives and
	// leaves by shape. ──
	const blastAt = $derived(toScreen(cam, mineVanish));
	/** the five clearing drawings over [from, to): on twos, the last two a frame longer */
	const CLEAR_SHARE = [2 / 12, 4 / 12, 6 / 12, 9 / 12];
	const clearing = (from: number, to: number) => {
		const p = (t - from) / (to - from);
		return CLEAR_SHARE.findIndex((v) => p < v) < 0 ? 5 : CLEAR_SHARE.findIndex((v) => p < v) + 1;
	};
	type Blast = { kind: 'grow'; key: string; w: number; step: number } | { kind: 'rush' | 'full' | 'clear'; key: string; step: number };
	const blast = $derived.by((): Blast | null => {
		if (!tr) return null;
		if (!enter) {
			// back to the mine: the same dust, without a blast. It gathers (the clearing drawings backwards), boils on
			// the two drawings before it opens, and clears - once over the swap, once over the film handing back to the board
			for (const w of [X.dust1, X.dust2]) {
				if (t < w.gather || t >= w.end) continue;
				if (t < w.full) return { kind: 'clear', key: `ttFxBlastClear${6 - clearing(w.gather, w.full)}`, step: 300 + clearing(w.gather, w.full) };
				if (t < w.clear) { const n = Math.floor((t - w.full) * 8 + 1e-6); return { kind: 'full', key: n % 2 ? 'ttFxBlastHold4' : 'ttFxBlastHold5', step: 320 + n }; }
				return { kind: 'clear', key: `ttFxBlastClear${clearing(w.clear, w.end)}`, step: 340 + clearing(w.clear, w.end) };
			}
			return null;
		}
		if (t < E.blastAt || t >= E.clearEnd) return null;
		const f = Math.floor((t - E.blastAt) * 24 + 1e-6); // frames of 24 since the hit
		// the hit and the first bloom at the tunnel mouth, two frames each
		if (f < 4) return { kind: 'grow', key: f < 2 ? 'ttFxBlastG1' : 'ttFxBlastG2', w: canvas.width * E.growWidths[f < 2 ? 0 : 1], step: f >> 1 };
		// the smoke front rushing over the camera (two drawings, two frames each), then the full cloud on threes:
		// the fire dies through the first three drawings and never comes back; each drawing is the next of one chain
		const full = Math.floor((t - E.blastFull) * 8 + 1e-6);
		if (full < 0) return { kind: 'rush', key: f < 6 ? 'ttFxBlastRush1' : 'ttFxBlastRush2', step: f >> 1 };
		if (t < E.clearAt) return { kind: 'full', key: ['ttFxBlastWipe', 'ttFxBlastHold2', 'ttFxBlastHold3', 'ttFxBlastHold4', 'ttFxBlastHold5'][Math.min(4, full)], step: 10 + Math.min(4, full) };
		const i = clearing(E.clearAt, E.clearEnd);
		return { kind: 'clear', key: `ttFxBlastClear${i}`, step: 20 + i };
	});
	// while a blast drawing is up the offset changes with the drawing (never in the middle of its exposure)
	const shakeStep = $derived(blast ? blast.step : beat(2));
	// 12-16: eased from one drawing's offset to the next every frame (it jumped 12 times a second)
	const shake = $derived(
		SMOOTH_MOTION
			? { x: jitterAt(beatPos(t, 2), 1) * shakeAmp * unit, y: jitterAt(beatPos(t, 2), 2) * shakeAmp * unit * 0.7 }
			: { x: jitter(shakeStep, 1) * shakeAmp * unit, y: jitter(shakeStep, 2) * shakeAmp * unit * 0.7 },
	);
	// the hit is drawn where the tunnel mouth is, kept just inside the frame (the push-in carries the mouth to the edge)
	const hitAt = $derived({ x: Math.max(blastAt.x, canvas.width * 0.07), y: blastAt.y });

	// ── the gold (exit), drawn: each piece is a tumbling nugget or a flipping coin, six drawings each, shown and
	// placed on twos (ts); no squashing, no spinning of a still ──
	// 12-16: the pieces move every frame; goldKey still picks their drawings on twos
	const ts = $derived(SMOOTH_MOTION ? t : beat(2) / 12);
	// pouring out of the vault door at the camera (screen units)
	const pour = Array.from({ length: 30 }, (_, i) => ({ start: 0.1 + i * 0.032, a: i * 2.399, r: 0.35 + (i % 5) * 0.13, tilt: ((i * 7) % 11) * 0.12 - 0.6 }));
	const pourFrom = $derived(toScreen(cam, vaultVanish));
	// raining round the miner (screen units)
	const rain = Array.from({ length: 30 }, (_, i) => ({ start: 1.55 + (i % 10) * 0.12 + Math.floor(i / 10) * 0.05, x: ((i * 0.618) % 1) * 0.94 + 0.03, tilt: ((i * 5) % 9) * 0.14 - 0.56, size: 0.09 + (i % 4) * 0.025, sway: ((i * 3) % 7) / 7 - 0.5 }));
</script>

{#if tr}
	<Container eventMode="static">
		{#if filmAlpha > 0}
			<Container alpha={filmAlpha} x={shake.x} y={shake.y}>
				<!-- the world: the plate and the figure, under the camera -->
				<Container x={cam.x} y={cam.y} scale={cam.scale}>
					<Sprite key={plateKey} x={cover.x} y={cover.y} width={cover.width} height={cover.height} zIndex={-5} />
					{#if showFigure}
						{#key `${tr.start}-${who}`}
							<Container>
								<CastFigure {who} label={`tt-transition-${who}`} x={figureX} y={figureSole + A.sole * figureScale} scale={figureScale} onready={ready} ontick={tick} />
							</Container>
						{/key}
					{/if}
					{#if fuse}
						<Sprite key={`ttFxSparkLoop${(beat(2) % 3) + 1}`} anchor={0.5} x={fuse.x} y={fuse.y} width={unit * 0.17} height={unit * 0.17} />
					{/if}
					{#if spark}
						<Sprite key={`ttFxSparkFly${spark.frame}`} anchor={0.5} x={spark.head.x} y={spark.head.y} width={spark.size} height={spark.size} rotation={spark.rotation} />
					{/if}
					<!-- (12-11: no tunnel glow sprite - Stone chose the painted blast cloud alone for the entry) -->
				</Container>

				<!-- the blast (Stone 12-11: the painted cloud alone, no flat burst / comic puff / bricks; 12-14: drawn frame by
				     frame). The growth drawings are whole shapes on a clear ground, placed at the tunnel mouth, so no straight
				     border can show; the full-screen drawings below keep the 12% overscan of `wipe` (shake is 2.2% at most). -->
				{#if blast?.kind === 'grow'}
					<Sprite key={blast.key} anchor={0.5} x={hitAt.x} y={hitAt.y} width={(blast.w * 896) / 768} height={(blast.w * 640) / 768} />
				{/if}

				<!-- exit: gold pouring out of the vault door at the camera -->
				{#if !enter && first}
					{#each pour as c, i (i)}
						{@const p = (ts - c.start) / 0.8}
						{#if p > 0 && p < 1}
							{@const go = easeInOut(p)}
							{@const size = unit * (0.07 + p * p * 0.36)}
							<Sprite
								key={goldKey(i, ts - c.start)}
								anchor={0.5}
								x={pourFrom.x + Math.cos(c.a) * go * c.r * canvas.width + go * canvas.width * 0.3}
								y={pourFrom.y + Math.sin(c.a) * go * c.r * canvas.height * 0.55 - Math.sin(p * Math.PI) * unit * 0.1}
								width={size}
								height={size}
								rotation={c.tilt}
							/>
						{/if}
					{/each}
				{/if}
				<!-- exit: gold raining round the miner -->
				{#if !enter && !first}
					{#each rain as c, i (i)}
						{@const age = ts - c.start}
						{#if age > 0 && age < 1.5}
							<Sprite key={goldKey(i, age)} anchor={0.5} x={c.x * canvas.width + c.sway * age * unit * 0.08} y={-unit * 0.1 + age * age * canvas.height * 0.6} width={unit * c.size * 1.25} height={unit * c.size * 1.25} rotation={c.tilt} />
						{/if}
					{/each}
				{/if}
			</Container>
		{/if}

		<!-- the full-screen drawings (12-11: a painted cloud, not a flat paper fill; 12-14: a sequence of them). Paper
		     under the cloud only while it covers everything, so its keyed corners never show the scene. -->
		{#if blast && blast.kind !== 'grow'}
			<!-- always mounted, before the cloud: pixi-svelte appends a late-mounted child on top (it covered the cloud) -->
			<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.paper} alpha={blast.kind === 'full' ? 1 : 0} />
			<Sprite key={blast.key} anchor={0.5} x={canvas.width / 2 + shake.x} y={canvas.height / 2 + shake.y} width={wipe.w} height={wipe.h} rotation={wipe.rotation} />
		{/if}
	</Container>
{/if}
