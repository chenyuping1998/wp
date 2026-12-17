<script lang="ts">
	/**
	 * The two scene changes, staged like the reference's filmed transitions: one
	 * continuous camera move with the cast in it, a white-out that hides the scene
	 * swap, and the destination revealed out of it (TIMING.transition).
	 *
	 * Into the BONUS (6.5 s, the scene swaps at 3.25 under the white, the first round
	 * starts at 4.3): the old miner, close up in the mine, points with his lit fuse;
	 * the spark leaves it and arcs into the tunnel, the camera rushing in after it;
	 * the tunnel lights up and blows; white; out of the smoke the camera pulls back
	 * out of the same tunnel, now opening into the bank vault through the blasted
	 * wall, and the vault (with the BONUS board) is there.
	 *
	 * Back to the mine (3.77 s, the swap at 1.5): the teller cheers in the vault while
	 * gold pours out of the vault door at the camera, the camera pushing into the
	 * doorway; white; the camera pulls back out of the mine tunnel onto the miner,
	 * hat off, gold raining round him; a paper fog rolls over and clears onto the
	 * base board.
	 *
	 * Both backgrounds are the scene plates the game stands on (Background.svelte):
	 * at zoom 1 the film's plate is the game's own, so the reveal has no jump.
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

	const filmAlpha = $derived(keyed(enter ? E.film : X.film, t));
	const white = $derived(keyed(enter ? E.white : X.white, t));
	const fog = $derived(enter ? 0 : keyed(X.fog, t));
	const shakeAmp = $derived(enter ? keyed(E.shake, t) : 0);
	const shake = $derived({ x: Math.sin(t * 73) * shakeAmp * unit, y: Math.cos(t * 59) * shakeAmp * unit * 0.7 });

	// ── the figure in the film: the miner in the mine, the teller in the vault ──
	// the same figure on both sides of the transition (2026-12-05)
	const who = $derived<'miner' | 'teller'>('teller');
	const A = $derived(CAST_ART[who === 'miner' ? 'basegame' : 'freegame']);
	const figureScale = $derived(
		Math.min((canvas.height * (portrait ? 0.6 : 0.8)) / A.height, (canvas.width * 0.92) / (A.reachLeft + A.bodyRight)),
	);
	const figureX = $derived(canvas.width * (portrait ? 0.6 : who === 'teller' ? 0.74 : 0.64));
	const figureSole = $derived(canvas.height * (portrait ? 0.95 : 0.985));
	const showFigure = $derived(enter ? first : true);

	// the lit fuse in his hand (world units), then the spark it throws
	// null while the figure's rig names no fuse (the teller placeholder, 2026-12-05): the spark then starts beside the housing
	const fuseDef = CAST_MEASURE.basegame.fuse as { slot: string; attachment: string; u: number; v: number } | null;
	let figure: CastSpine43 | null = null;
	let fuse = $state<{ x: number; y: number } | null>(null);
	let thrownFrom = $state<{ x: number; y: number } | null>(null);
	let played = '';
	const fuseTip = (f: CastSpine43) => {
		// no fuse on this rig: throw from the figure's board-side edge at chest height
		if (!fuseDef) return { x: f.view.x + f.inkLeft() * f.view.scale.x, y: f.view.y - A.height * 0.63 * Math.abs(f.view.scale.y) };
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
		const rotation = Math.atan2(b.y - a.y, b.x - a.x) + 0.35;
		const size = unit * (0.24 - 0.17 * q);
		return { head: point(q), size, rotation, trail: [0.035, 0.07, 0.105, 0.14, 0.175, 0.21].map((d) => point(Math.max(0, q - d))) };
	});
	// the tunnel lighting up before it blows, then the blast at the vanishing point (screen units)
	const glow = $derived(enter && first ? keyed(E.tunnelGlow, t) : 0);
	const blastP = $derived(enter && t >= E.blastAt ? Math.min(1, (t - E.blastAt) / E.blastGrow) : 0);
	const blastAt = $derived(toScreen(cam, mineVanish));
	const debris = Array.from({ length: 12 }, (_, i) => ({ a: i * 2.399 + 0.3, r: 0.75 + (i % 4) * 0.18, s: 0.7 + (i % 3) * 0.35, spin: i % 2 ? 1 : -1 }));
	// smoke rolling out of the vault doorway as the camera pulls back
	const puffs = Array.from({ length: 8 }, (_, i) => ({ a: i * 0.785 + 0.2, r: 0.55 + (i % 3) * 0.2, s: 0.9 + (i % 2) * 0.5 }));
	const puffP = $derived(enter && !first ? Math.min(1, (t - TIMING.transition.toBonusSwitch) / E.smokeClear) : 0);
	const puffFrom = $derived(toScreen(cam, vaultVanish));

	// gold pouring out of the vault door at the camera (exit, screen units)
	const pour = Array.from({ length: 30 }, (_, i) => ({ start: 0.1 + i * 0.032, a: i * 2.399, r: 0.35 + (i % 5) * 0.13, spin: (i % 2 ? 1 : -1) * (6 + (i % 4) * 2) }));
	const pourFrom = $derived(toScreen(cam, vaultVanish));
	// gold raining round the miner (exit, screen units)
	const rain = Array.from({ length: 30 }, (_, i) => ({ start: 1.55 + (i % 10) * 0.12 + Math.floor(i / 10) * 0.05, x: ((i * 0.618) % 1) * 0.94 + 0.03, spin: (i % 2 ? 1 : -1) * (5 + (i % 3) * 2), size: 0.07 + (i % 4) * 0.02 }));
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
						{@const flicker = 0.75 + 0.5 * Math.abs(Math.sin(clock.now / 45))}
						<Sprite key="ttSpark" anchor={0.5} x={fuse.x} y={fuse.y} width={unit * 0.11 * flicker} height={unit * 0.11 * flicker} />
					{/if}
					{#if spark}
						{#each spark.trail as p, i (i)}
							<Sprite key="ttFxSparkle" anchor={0.5} x={p.x} y={p.y} width={spark.size * (0.7 - i * 0.09)} height={spark.size * (0.7 - i * 0.09)} alpha={0.85 - i * 0.12} rotation={t * 5 + i} />
						{/each}
						<Sprite key="ttSpark" anchor={0.5} x={spark.head.x} y={spark.head.y} width={spark.size * 1.9} height={spark.size} rotation={spark.rotation} />
					{/if}
					{#if glow > 0}
						<Sprite key="ttBurst" anchor={0.5} x={mineVanish.x} y={mineVanish.y} width={unit * 0.35 * (0.6 + glow)} height={unit * 0.35 * (0.6 + glow)} alpha={glow} rotation={t * 2} />
					{/if}
				</Container>

				<!-- the blast, out of the tunnel to the whole screen -->
				{#if blastP > 0 && blastP < 1}
					{@const grow = easeOutCubic(blastP)}
					<Sprite key="ttBurst" anchor={0.5} x={blastAt.x} y={blastAt.y} width={unit * (0.4 + grow * 3.2)} height={unit * (0.4 + grow * 3.2)} rotation={blastP * 0.6} />
					<Sprite key="ttFxBlast" anchor={0.5} x={blastAt.x + (canvas.width / 2 - blastAt.x) * grow * 0.7} y={blastAt.y + (canvas.height / 2 - blastAt.y) * grow * 0.7} width={unit * (0.35 + grow * 1.15) * 1.43} height={unit * (0.35 + grow * 1.15)} rotation={(grow - 0.5) * 0.12} />
					{#each debris as d, i (i)}
						<Sprite
							key="ttFxDebris"
							anchor={0.5}
							x={blastAt.x + Math.cos(d.a) * grow * d.r * canvas.width}
							y={blastAt.y + Math.sin(d.a) * grow * d.r * canvas.height * 0.8}
							width={unit * 0.06 * d.s * (1 + grow * 3)}
							height={unit * 0.05 * d.s * (1 + grow * 3)}
							rotation={d.spin * grow * 4}
						/>
					{/each}
				{/if}

				<!-- smoke rolling out of the doorway the camera pulls back from -->
				{#if puffP > 0 && puffP < 1}
					{#each puffs as p, i (i)}
						{@const go = easeOutCubic(puffP)}
						<Sprite
							key="ttFxPuff"
							anchor={0.5}
							x={puffFrom.x + Math.cos(p.a) * go * p.r * canvas.width}
							y={puffFrom.y + Math.sin(p.a) * go * p.r * canvas.height * 0.7}
							width={unit * 0.4 * p.s * (1 + go * 1.6)}
							height={unit * 0.4 * p.s * (1 + go * 1.6)}
							alpha={1 - puffP}
						/>
					{/each}
				{/if}

				<!-- exit: gold pouring out of the vault door at the camera -->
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
								<Sprite key="ttFxSparkle" anchor={0.5} width={size * 1.5} height={size * 1.5} alpha={0.5 * (1 - p)} rotation={t * 3} />
								<Sprite key="ttLoGOLD" anchor={0.5} width={size * Math.max(0.12, Math.abs(Math.cos(t * c.spin)))} height={size} />
							</Container>
						{/if}
					{/each}
				{/if}
				<!-- exit: gold raining round the miner -->
				{#if !enter && !first}
					{#each rain as c, i (i)}
						{@const age = t - c.start}
						{#if age > 0 && age < 1.5}
							<Container x={c.x * canvas.width + Math.sin(age * 3 + i) * unit * 0.03} y={-unit * 0.1 + age * age * canvas.height * 0.6} rotation={age * c.spin * 0.12}>
								<Sprite key="ttLoGOLD" anchor={0.5} width={unit * c.size * Math.max(0.12, Math.abs(Math.cos(age * c.spin)))} height={unit * c.size} />
							</Container>
						{/if}
					{/each}
				{/if}
			</Container>
		{/if}

		{#if white > 0}
			<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.paper} alpha={white} />
		{/if}
		{#if fog > 0}
			<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.paper} alpha={fog} />
			{#each [0, 1, 2, 3, 4, 5] as i (i)}
				<Sprite
					key="ttFxPuff"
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
