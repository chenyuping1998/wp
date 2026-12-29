<script lang="ts" module>
	export type EmitterEventCast =
		/**
		 * The spike (SPEC §3 trans_out): the figure takes off, rides up and out over the top of the screen with the
		 * ball, and the ball comes back down from there into `centre` (board cells; a fractional one is a block's
		 * middle). Resolves when the ball lands, which is when the sand bursts (WildTransfer). Resolves at once when
		 * no figure is up.
		 */
		{ type: 'castSpike'; centre: { reel: number; row: number } };
</script>

<script lang="ts">
	/**
	 * One cast figure standing in the band beside the board: the ace hitter in the
	 * main game, the final-rival captain in the free games (Tan Lines). Spine 4.3
	 * rigs from spine-motion-kit (stand34 robe template, flask motion set) run on
	 * the vendored 4.3 runtime (game/castSpine43.ts); nothing is baked.
	 *
	 * Cues (stateGame.castReaction, SPEC §4 / §2.3–2.4) → clips:
	 *   transIn    trans_in → trans_loop (free games: second set half the time)
	 *   castSpike  (emitter, bookEventHandlerMap wildTransfer) trans_out: she takes off and leaves over the top
	 *              of the screen, the ball comes down into the board (no fade, Tan Lines 12-20); a rig-only
	 *              trans_out still empties the place at its `cast_release` event
	 *   transBack  trans_back: she drops back in from above → (3+ conversions: a victory act) → idle
	 *   win01…03   win_01 / win_02 / win_025 / win_03 → idle (a figure without the
	 *              clip plays the nearest act it has); behind a landing it waits for the landing to end
	 * Hand-drawn acts hold their drawings; castDrawnMotion.ts moves them every frame between the swaps (G6a).
	 * A clip that is hand-drawn (castDrawn.ts, SPEC §3 method A, as in Fishnet
	 * Fatale) shows its drawings over the hidden rig on its own clock, then hands
	 * back to the rig's idle from its first frame (the last drawing is the rig's
	 * rest, so the swap is the same picture). A cue with neither a drawn clip nor
	 * a rig clip leaves the idle running. Without trans_out the figure still
	 * leaves at REF_TIMING.transOutDissolve, where `cast_release` would fire.
	 */
	import { AlphaFilter, Container, Graphics, Point, Sprite, Texture } from 'pixi.js';
	import { CastFollow } from '../game/castFollow';
	import { DrawnMesh } from '../game/drawnMesh';
	import { warpAt, warpPair, type Packed, type Warp, type WarpAt } from '../game/flowWarp';
	import { landingGrids } from '../game/castLandingGrids';
	import { FLOW_WARP_CAST } from '../game/flowWarpCast';
	import { getContextApp } from 'pixi-svelte';
	import { featureScaled, featureTimeScale } from '../game/timeScale';
	import { REF_TIMING } from '../game/refTiming';

	import { getContext } from '../game/context';
	import { CastSpine43 } from '../game/castSpine43';
	import { CAST_PREFIX, loadCast, type CastMeasure, type CastWho } from '../game/castRig43';
	import { castDrawn, drawnAt, drawnLength, type DrawnClip, type DrawnFrame } from '../game/castDrawn';
	import { blendCarry, drawnPose, landingWarpAt, crouchDepth, POSE_REST, SPIKE_EXIT_T, LAND_T, type DrawnPose } from '../game/castDrawnMotion';
	import { SYMBOL_SIZE } from '../game/constants';
	import { stateGame, type CastCue } from '../game/stateGame.svelte';
	import { uiTheme } from 'components-ui-pixi';
	import { barBoost } from './ui/mummyBarGeometry';

	type Props = {
		who: CastWho;
		/** top of the figure's art box, standard-box y */
		topY: number;
		/** standard-box height of the figure's art box (the ink is 0.82 of it) */
		height: number;
		/** the board ink edge on the figure's side, standard-box x */
		innerEdge: number;
		/** portrait: the figure stands behind the housing; its top and right edges (standard box) and how much of the
		 *  figure shows above it at rest (a fraction of sole to crown) */
		behind?: { edgeY: number; rightX: number; visible: number };
	};
	const props: Props = $props();
	const app = getContextApp();
	const context = getContext();
	const std = $derived(context.stateLayoutDerived.mainLayoutStandard());

	const BOARD_GAP = 40; // standard px kept clear between the housing and anything the figure does
	const SCREEN_GAP = 12;
	/** portrait: canvas px kept free above the highest thing the figure reaches for (the ball held up) */
	const PORTRAIT_TOP_GAP = 6;
	/** the drawings are stretched a little about the feet while they play (castDrawnMotion alivePose, 1.2 %) */
	const REACH_STRETCH = 1.012;
	/** portrait: canvas px of the figure kept under the housing's top edge, so its rounded corners show no gap */
	const MASK_UNDER = 4;
	/** portrait: rig units right of the feet that the body takes at rest and in the held crouch. This much stays behind
	 *  the housing, or the cut would show as a straight line beside it (near-square windows, 640x800) */
	const BODY_RIGHT = 400;
	// The spin dial stands this far (standard px) above the bar's nominal top. The soles rest just above it,
	// so no control covers the figure at any landscape size (acceptance 2026-11-11: on the bar's edge the dial
	// hid the whole front boot). A soft contact shadow under the feet keeps the figure on the floor.
	const DIAL_RISE = 38;
	const FADE_OUT_S = 0.12;
	const FADE_IN_S = 0.35;

	const textures = $derived.by(() => {
		const assets = app.stateApp.loadedAssets as Record<string, unknown> | undefined;
		if (!assets?.[`${CAST_PREFIX[props.who]}torso`]) return null;
		return (name: string) => assets[name] as Texture | undefined;
	});

	let figure = $state<CastSpine43 | null>(null);
	let shadow: Graphics | null = null;
	/** portrait: cuts the figure off at the housing's top edge (see the placement) */
	let edgeMask: Graphics | null = null;
	let measure = $state<CastMeasure | null>(null);
	let clips = new Set<string>();
	let targetAlpha = 1;
	let secondSet = false;
	/** performance.now() at which the figure leaves when the rig has no trans_out to fire `cast_release` */
	let releaseAt: number | null = null;
	const drawn = $derived(castDrawn(props.who));
	/** the hand-drawn clip on show (its clock runs in seconds of feature time) and what follows it */
	let drawnPlay: {
		name: string;
		clip: DrawnClip;
		t: number;
		then: string[];
		fadeIn: boolean;
		/** clock rate (a toss cut short by the spike plays out faster) */
		rate: number;
		/** the pose the act before ended on, faded out over CARRY_S */
		carry: DrawnPose | null;
		/** rig units up that clear the top of the screen (the take-off, the drop) */
		exitRise: number;
	} | null = null;
	/** the drawn sprite's pose this frame (carried into the next act) */
	let lastPose: DrawnPose = POSE_REST;
	/** jump the fade: the spike leaves (`hide`) or drops back in (`show`) in one frame, never as a ghost */
	let snapAlpha: 'hide' | 'show' | null = null;
	/** the act's last drawing fading out over the rig it handed back to */
	let drawnTail: { frame: DrawnFrame; t: number } | null = null;
	/** seconds the drawing takes to fade in over the rig and out again: the idle is at any phase when an act starts
	 * and restarts at its first frame when it ends, a few px off the rest picture (the ponytail tip up to 28 rig px) */
	const CROSSFADE_S = 0.08;
	let drawnSprite: DrawnMesh | null = null;
	/** how long, at most, a drawing bends toward its neighbour at each end of its hold (game/flowWarp.ts): 4 frames */
	const TRAVEL_S = 4 / 60;
	const WARPS = FLOW_WARP_CAST as unknown as Record<string, Packed | undefined>;

	$effect(() => {
		const who = props.who;
		const texture = textures;
		const pixi = app.stateApp.pixiApplication;
		if (!texture || !pixi) return;
		let disposed = false;
		const follow = new CastFollow();
		let mounted: CastSpine43 | null = null;
		let last = performance.now();
		let shown = 1;
		let filtered = false;
		const fade = new AlphaFilter({ alpha: 1 });
		const fadeFilters = [fade];
		const tick = () => {
			if (!mounted) return;
			const now = performance.now();
			const dt = Math.min(0.1, (now - last) / 1000);
			if (releaseAt !== null && now >= releaseAt) {
				releaseAt = null;
				targetAlpha = 0;
			}
			last = now;
			// the reference plays its cast videos at full length in turbo too (timeScale.ts)
			mounted.state.timeScale = mounted.current() === 'idle' ? 1 : featureTimeScale();
			mounted.update(now);
			const view = mounted.view;
			// a hand-drawn act: its drawing at its own time, over the hidden rig; at its end the next queued clip
			// (drawn or the rig's), the rig restarting from its first frame (its rest, the act's last drawing)
			let frame: DrawnFrame | null = null;
			let bend: WarpAt | null = null;
			let opacity = 1;
			if (drawnPlay) {
				const before = drawnPlay.t;
				drawnPlay.t += dt * featureTimeScale() * drawnPlay.rate;
				if (drawnPlay.name.startsWith('trans_back') && before < LAND_T && drawnPlay.t >= LAND_T) landPuff();
				for (const ev of drawnPlay.clip.events ?? []) {
					if (ev.t >= before && ev.t < drawnPlay.t && ev.name === 'cast_release') targetAlpha = 0;
				}
				if (!drawnPlay.clip.loop && drawnPlay.t >= drawnLength(drawnPlay.clip)) {
					const [next, ...rest] = drawnPlay.then;
					const last = drawnPlay.clip.frames[drawnPlay.clip.frames.length - 1];
					drawnPlay = null;
					if (next) start(next, rest, false, true);
					if (!drawnPlay) {
						// Keep the final drawing up on the tick that restarts the rig.
						// Its new idle pose isn't applied until mounted.update on the next tick.
						drawnTail = { frame: last, t: 0 };
						frame = last;
					}
				}
				if (drawnPlay) {
					// one drawing on show, bent toward the one it swaps with around each swap (never two drawings at once)
					if (drawnPlay.name === 'trans_back' && drawnPlay.clip.frames.length === 7) {
						bend = landingWarpAt(drawnPlay.t);
					} else if (!drawnPlay.clip.loop) {
						bend = warpAt(drawnPlay.clip.holds, Math.max(0, drawnPlay.t), TRAVEL_S);
					}
					frame = bend ? drawnPlay.clip.frames[bend.index] : drawnAt(drawnPlay.clip, drawnPlay.t);
					// the fade-in ends within the act's first drawing (the rig's own rest, a few px from wherever the idle
					// is): 12-17 the 0.08 s fade ran on into the next drawings and the rig's ball and hands showed twice
					opacity = drawnPlay.fadeIn ? Math.min(1, drawnPlay.t / Math.min(CROSSFADE_S, drawnPlay.clip.holds[0] || CROSSFADE_S)) : 1;
				}
			} else if (drawnTail) {
				drawnTail.t += dt;
				if (drawnTail.t >= CROSSFADE_S) drawnTail = null;
				else {
					frame = drawnTail.frame;
					opacity = 1 - drawnTail.t / CROSSFADE_S;
				}
			}
			const texture = frame ? (app.stateApp.loadedAssets as Record<string, Texture | undefined>)[frame.key] : undefined;
			const sprite = drawnSprite!;
			let pose = POSE_REST;
			if (frame && texture) {
				if (sprite.texture !== texture) sprite.texture = texture;
				// the drawing held, moved every frame about the feet (castDrawnMotion.ts)
				if (drawnPlay) {
					pose = blendCarry(
						drawnPose(drawnPlay.name, drawnPlay.t, { exitRise: drawnPlay.exitRise, length: drawnLength(drawnPlay.clip) }),
						drawnPlay.carry,
						drawnPlay.t,
					);
				}
				const k = view.scale.x;
				sprite.anchor.set(frame.ax, frame.ay);
				sprite.scale.set(k * frame.scale * pose.sx, k * frame.scale * pose.sy);
				sprite.rotation = pose.rot;
				sprite.position.set(view.position.x + pose.dx * k, view.position.y + pose.dy * k);
				let warp: Warp | null = null;
				// not under the fade-in or fade-out: the rig shows through there, and a bent drawing over it is two pictures
				if (drawnPlay && bend && bend.pair >= 0 && bend.amount > 0 && opacity >= 1) {
					const a = drawnPlay.clip.frames[bend.pair];
					const b = drawnPlay.clip.frames[bend.pair + 1];
					const pairKey = `${a.key}>${b.key}`;
					const packed = landingGrids[pairKey] ?? WARPS[pairKey];
					const assets = app.stateApp.loadedAssets as Record<string, Texture | undefined>;
					const ta = assets[a.key];
					const tb = assets[b.key];
					if (packed && ta && tb) warp = { grid: warpPair(packed, [ta.width, ta.height], [tb.width, tb.height])[bend.side], amount: bend.amount };
				}
				const depth = drawnPlay?.name === 'trans_back' ? crouchDepth(drawnPlay.t) : 0;
				const offset = follow.step(pose.dy + 1000 * (1 - pose.sy) + depth, dt);
				const mix = drawnPlay ? Math.min(opacity, Math.max(0, drawnPlay.t / 0.12)) : 0;
				sprite.setWarp(warp, frame.key, (mounted.followY * (1 - mix) + offset * mix) / frame.scale);
				lastPose = pose;
				if (drawnPlay?.name.startsWith('trans_out') && drawnPlay.t >= SPIKE_EXIT_T && targetAlpha > 0) {
					// out over the top of the screen: her place is empty until she drops back in
					targetAlpha = 0;
					snapAlpha = 'hide';
				}
			}
			stepSpike(dt, frame && texture ? frame : null, pose, sprite);
			stepLanding(dt);
			const drawing = !!(frame && texture);
			// the rig shows under a drawing that is still fading in or out
			const covered = drawing && opacity >= 1;
			// The figure is ~22 overlapping layers: fading the container's own alpha lets the hidden ones
			// (legs behind the robe, the sleeve behind the chest) show through. It is flattened first and the
			// whole picture is faded as one (AlphaFilter), only while it is neither fully shown nor fully hidden.
			if (snapAlpha) {
				shown = snapAlpha === 'hide' ? 0 : 1;
				snapAlpha = null;
			}
			if (shown !== targetAlpha) {
				const step = dt / (targetAlpha < shown ? FADE_OUT_S : FADE_IN_S);
				shown = targetAlpha < shown ? Math.max(targetAlpha, shown - step) : Math.min(targetAlpha, shown + step);
			}
			// the contact shadow thins out as she leaves the ground and comes back as she drops in
			if (shadow) shadow.alpha = shown * Math.max(0, Math.min(1, 1 + pose.dy / 420));
			view.visible = shown > 0 && !covered;
			sprite.visible = shown > 0 && drawing;
			sprite.alpha = shown * opacity;
			if (shown > 0 && shown < 1) {
				fade.alpha = shown;
				if (!filtered) view.filters = fadeFilters;
			} else if (filtered) {
				view.filters = [];
			}
			filtered = shown > 0 && shown < 1;
		};
		void loadCast(who).then((loaded) => {
			if (disposed) return;
			mounted = new CastSpine43(loaded.rig, loaded.data, texture, `wa-cast-${who}`);
			mounted.onEvent = (name) => {
				if (name === 'cast_release') targetAlpha = 0;
			};
			// behind the board's housing, above the room (same slot the Hard Time rigs used)
			const at = Math.min(2, pixi.stage.children.length);
			shadow = new Graphics().ellipse(0, 0, 100, 100).fill({ color: 0x2a1c10, alpha: 0.2 });
			shadow.label = `wa-cast-shadow-${who}`;
			drawnSprite = new DrawnMesh();
			drawnSprite.label = `wa-cast-drawn-${who}`;
			drawnSprite.visible = false;
			pixi.stage.addChildAt(shadow, at);
			pixi.stage.addChildAt(mounted.view, at + 1);
			pixi.stage.addChildAt(drawnSprite, at + 2);
			edgeMask = new Graphics();
			edgeMask.label = `wa-cast-edge-mask-${who}`;
			pixi.stage.addChildAt(edgeMask, at + 3);
			pixi.ticker.add(tick);
			clips = loaded.clips;
			measure = loaded.measure;
			targetAlpha = 1;
			figure = mounted;
		});
		return () => {
			disposed = true;
			pixi.ticker.remove(tick);
			if (mounted) mounted.view.mask = null;
			if (drawnSprite) drawnSprite.mask = null;
			edgeMask?.destroy();
			edgeMask = null;
			mounted?.destroy();
			shadow?.destroy();
			shadow = null;
			drawnSprite?.destroy();
			drawnSprite = null;
			drawnPlay = null;
			drawnTail = null;
			figure = null;
			// a spike in flight when the figure goes (FG start / end swap): the round must not wait on it
			endSpike();
			fx?.destroy({ children: true });
			fx = null;
			landing?.sprite.destroy();
			landing = null;
		};
	});

	// ── cues ────────────────────────────────────────────────────────────────
	const has = (name: string) => !!drawn[name] || clips.has(name);
	const firstOf = (...names: string[]) => names.find(has) ?? null;
	/**
	 * Play `name` (hand-drawn or the rig's), then each of `then`; the last one loops. A drawn clip leaves the rig
	 * running underneath and restarts it from its first frame when the drawings hand back.
	 */
	function start(name: string, then: string[] = ['idle'], snap = false, fromDrawing = false) {
		if (!figure) return;
		const clip = drawn[name];
		if (clip) {
			// from the rig (not from another drawing, nor onto a hidden figure) the first drawing fades in over it
			const carry = drawnPlay || drawnTail ? lastPose : null;
			drawnPlay = { name, clip, t: 0, then, fadeIn: !fromDrawing && !drawnPlay && !snap, rate: 1, carry, exitRise: exitRiseFor(clip) };
			drawnTail = null;
			return;
		}
		drawnPlay = null;
		// the rig queues only its own clips (a drawn clip cannot follow a rig clip; none does)
		const queue = then.filter((n) => clips.has(n));
		const loops = queue.length === 0 && (name === 'idle' || name.startsWith('trans_loop'));
		figure.play(name, queue, loops, snap || name === 'idle');
	}

	/** rig units of rise that take the whole figure (its lowest drawing in the clip included) above the screen */
	function exitRiseFor(clip: DrawnClip) {
		if (!figure) return 3000;
		const k = Math.max(1e-3, figure.view.scale.x);
		const low = Math.max(0, ...clip.frames.map((f) => f.bottom));
		return figure.view.y / k + low * 1.12 + 80;
	}

	// ── the spike: the ball down into the board ─────────────────────────────
	// The strike drawing (f8) holds the ball in her hand: it rides up and out with her, and once it has left the
	// screen a ball of its own comes back down from there into the centre cell — one ball on screen at any time,
	// the strike drawing untouched (12-20: splitting the ball out of it by colour left shards of the panels on the
	// fingers). The painted balls are the big-win ones (assetsHud), the same two balls.
	const BALL = {
		ace: { x: 219, y: -1309, r: 85, key: 'tlWinAceBall' },
		captain: { x: 283, y: -1356, r: 83, key: 'tlWinCaptainBall' },
	} as const;
	const BALL_S = 0.2;
	const TRAIL = 5;
	type Spike = {
		centre: { reel: number; row: number };
		resolve: () => void;
		phase: 'rising' | 'flying' | 'landed';
		/** seconds since the ball left the top edge / since it landed */
		t: number;
		from: Point;
		to: Point;
		cell: number;
		radius: number;
		ball: Sprite | null;
		trail: Sprite[];
		history: Point[];
		flash: Sprite | null;
		puff: Sprite | null;
		watchdog: ReturnType<typeof setTimeout> | null;
	};
	let spike: Spike | null = null;
	let fx: Container | null = null;
	const sound = (name: 'sfx_scatter_win_v2' | 'sfx_symbols_landing') => context.eventEmitter.broadcast({ type: 'soundOnce', name });
	const texture = (key: string) => (app.stateApp.loadedAssets as Record<string, Texture | undefined>)[key] ?? Texture.EMPTY;

	/** the effects layer: right above the board (over the symbols, under the HUD and the banners) */
	function fxLayer(): Container | null {
		const pixi = app.stateApp.pixiApplication;
		if (!pixi) return null;
		const board = pixi.stage.getChildByLabel('ht-board', true);
		const parent = board?.parent ?? pixi.stage;
		if (!fx) {
			fx = new Container();
			fx.label = `wa-cast-fx-${props.who}`;
		}
		fx.removeFromParent();
		parent.addChildAt(fx, board ? parent.getChildIndex(board) + 1 : parent.children.length);
		return fx;
	}

	/** a board cell (fractional: a block's middle) in global px, and the cell's size there */
	function cellGlobal(centre: { reel: number; row: number }) {
		const pixi = app.stateApp.pixiApplication;
		const board = pixi?.stage.getChildByLabel('ht-board', true);
		if (!board) return null;
		const L = context.stateGameDerived.boardLayout();
		const local = new Point(
			L.x + ((centre.reel + 0.5) * SYMBOL_SIZE - L.pivot.x) * L.scale,
			L.y + ((centre.row + 0.5) * SYMBOL_SIZE - L.pivot.y) * L.scale,
		);
		return { at: board.toGlobal(local), cell: SYMBOL_SIZE * L.scale * Math.abs(board.worldTransform.a) };
	}

	function endSpike() {
		if (!spike) return;
		if (spike.watchdog) clearTimeout(spike.watchdog);
		spike.resolve();
		for (const s of [spike.ball, spike.flash, spike.puff, ...spike.trail]) s?.destroy();
		spike = null;
	}

	/** the ball leaves the top edge where her hand went out, and comes down into the centre cell */
	function launchBall(fromX: number) {
		if (!spike) return;
		const layer = fxLayer();
		const target = cellGlobal(spike.centre);
		if (!layer || !target) {
			endSpike();
			return;
		}
		spike.phase = 'flying';
		spike.t = 0;
		spike.from = layer.toLocal(new Point(fromX, -spike.radius * 1.3));
		spike.to = layer.toLocal(target.at);
		spike.cell = target.cell;
		const tex = texture(BALL[props.who].key);
		const make = () => {
			const s = new Sprite(tex);
			s.anchor.set(0.5);
			layer.addChild(s);
			return s;
		};
		spike.trail = Array.from({ length: TRAIL }, make);
		spike.ball = make();
		// the smack, just above the top edge where she hit it
		spike.flash = new Sprite(texture('fxGlow'));
		spike.flash.anchor.set(0.5);
		spike.flash.blendMode = 'add';
		spike.flash.position.copyFrom(spike.from);
		layer.addChild(spike.flash);
		spike.history = [];
		// wild_release: a crack at 0.12 s and the thud at 0.22 s, which falls on the landing (BALL_S 0.2)
		sound('sfx_scatter_win_v2');
	}

	function stepSpike(dt: number, frame: DrawnFrame | null, pose: DrawnPose, sprite: DrawnMesh) {
		if (!spike) return;
		const view = figure?.view;
		if (spike.phase === 'rising') {
			const out = drawnPlay?.name.startsWith('trans_out') ? drawnPlay : null;
			if (!out || !frame || !view) return;
			// where the drawing's ball is now: the rig point through the drawn sprite's pose
			const k = view.scale.x;
			const b = BALL[props.who];
			const bx = b.x * k * pose.sx;
			const by = b.y * k * pose.sy;
			const c = Math.cos(pose.rot);
			const s = Math.sin(pose.rot);
			const gx = sprite.position.x + bx * c - by * s;
			const gy = sprite.position.y + bx * s + by * c;
			spike.radius = b.r * k;
			const global = app.stateApp.pixiApplication!.stage.toGlobal(new Point(gx, gy));
			// launched once her ball is out of view (or when she is, whichever comes first)
			if (global.y + spike.radius * 1.15 < 0 || out.t >= SPIKE_EXIT_T) launchBall(global.x);
			return;
		}
		spike.t += dt * featureTimeScale();
		if (spike.phase === 'flying') {
			const u = Math.min(1, spike.t / BALL_S);
			// accelerating along a slight arc (topspin): the spike comes down harder than it left
			const e = 0.3 * u + 0.7 * u * u;
			const mx = (spike.from.x + spike.to.x) / 2;
			const my = (spike.from.y + spike.to.y) / 2;
			const dx = spike.to.x - spike.from.x;
			const dy = spike.to.y - spike.from.y;
			const len = Math.hypot(dx, dy) || 1;
			// the bulge above the straight line (the normal that points up): out, then down hard
			let nx = -dy / len;
			let ny = dx / len;
			if (ny > 0) {
				nx = -nx;
				ny = -ny;
			}
			const cx = mx + nx * len * 0.09;
			const cy = my + ny * len * 0.09;
			const x = (1 - e) * (1 - e) * spike.from.x + 2 * (1 - e) * e * cx + e * e * spike.to.x;
			const y = (1 - e) * (1 - e) * spike.from.y + 2 * (1 - e) * e * cy + e * e * spike.to.y;
			const d = spike.radius * 2 * (1 + 0.3 * e);
			const ball = spike.ball!;
			ball.position.set(x, y);
			ball.width = d;
			ball.height = d;
			ball.rotation = -2.5 * Math.PI * 2 * e;
			spike.history.unshift(new Point(x, y));
			spike.history.length = Math.min(spike.history.length, TRAIL * 2 + 1);
			spike.trail.forEach((g, i) => {
				const p = spike!.history[Math.min(spike!.history.length - 1, (i + 1) * 2)];
				g.position.copyFrom(p);
				g.width = d * (1 - 0.07 * (i + 1));
				g.height = g.width;
				g.rotation = ball.rotation + 0.35 * (i + 1);
				g.alpha = spike!.history.length > (i + 1) * 2 ? 0.42 * (1 - (i + 1) / (TRAIL + 1)) : 0;
			});
			const flash = spike.flash!;
			const f = Math.min(1, spike.t / 0.14);
			flash.width = flash.height = spike.radius * 6 * (0.6 + 0.6 * f);
			flash.alpha = 0.9 * (1 - f);
			if (u >= 1) {
				// the landing: the ball slams flat into the sand burst, a white flash on the cell
				spike.phase = 'landed';
				spike.t = 0;
				for (const g of spike.trail) g.alpha = 0;
				flash.position.copyFrom(spike.to);
				const layer = ball.parent as Container;
				spike.puff = new Sprite(texture('fxSandPuff'));
				spike.puff.anchor.set(0.5, 0.62);
				spike.puff.position.copyFrom(spike.to);
				layer.addChildAt(spike.puff, Math.max(0, layer.getChildIndex(ball)));
				// the round goes on now: the sand cover starts from this cell (WildTransfer)
				const resolve = spike.resolve;
				spike.resolve = () => {};
				resolve();
			}
			return;
		}
		// landed: the ball squashes and goes into the puff, the flash and the puff fade
		const ball = spike.ball!;
		const a = spike.t;
		const d = spike.radius * 2 * 1.3;
		ball.width = d * (1 + 0.35 * Math.min(1, a / 0.05));
		ball.height = d * (1 - 0.45 * Math.min(1, a / 0.05));
		ball.alpha = Math.max(0, 1 - a / 0.12);
		const flash = spike.flash!;
		flash.width = flash.height = spike.cell * (2.2 + 2.5 * Math.min(1, a / 0.2));
		flash.alpha = 0.85 * Math.max(0, 1 - a / 0.2);
		const puff = spike.puff!;
		const p = Math.min(1, a / 0.55);
		puff.width = spike.cell * (1.6 + 1.6 * (1 - (1 - p) * (1 - p)));
		puff.height = puff.width * (puff.texture.height / Math.max(1, puff.texture.width));
		puff.alpha = Math.min(1, a / 0.04) * (1 - p);
		if (a >= 0.6) endSpike();
	}

	// the landing of the drop-in: sand kicked up round her feet (beside the board, under the housing like her)
	let landing: { sprite: Sprite; t: number } | null = null;
	function landPuff() {
		const pixi = app.stateApp.pixiApplication;
		if (!pixi || !drawnSprite || !figure) return;
		if (props.behind) {
			// portrait: her feet are behind the housing, and so is the sand
			sound('sfx_symbols_landing');
			return;
		}
		landing?.sprite.destroy();
		const sprite = new Sprite(texture('fxSandPuff'));
		sprite.anchor.set(0.5, 0.86);
		sprite.label = `wa-cast-landing-${props.who}`;
		pixi.stage.addChildAt(sprite, pixi.stage.getChildIndex(drawnSprite) + 1);
		landing = { sprite, t: 0 };
		sound('sfx_symbols_landing');
	}
	function stepLanding(dt: number) {
		if (!landing || !figure) return;
		landing.t += dt;
		const k = figure.view.scale.x;
		const p = Math.min(1, landing.t / 0.5);
		const w = k * (330 + 260 * (1 - (1 - p) * (1 - p)));
		landing.sprite.position.copyFrom(figure.view.position);
		landing.sprite.width = w;
		landing.sprite.height = w * (landing.sprite.texture.height / Math.max(1, landing.sprite.texture.width));
		landing.sprite.alpha = 0.85 * Math.min(1, landing.t / 0.04) * (1 - p);
		if (p >= 1) {
			landing.sprite.destroy();
			landing = null;
		}
	}

	// castSpike: the handler waits on this until the ball lands
	context.eventEmitter.subscribeOnMount({
		castSpike: ({ centre }) =>
			new Promise<void>((resolve) => {
				endSpike();
				const set = secondSet && has('trans_in_02') ? '_02' : '';
				const name = `trans_out${set}`;
				if (!figure || !drawn[name]) {
					// no drawn spike: the rig's trans_out (or none) and the reference's dissolve point
					if (figure && clips.has(name)) start(name, []);
					else if (figure) releaseAt = performance.now() + featureScaled(REF_TIMING.transOutDissolve * 1000);
					sound('sfx_scatter_win_v2');
					setTimeout(resolve, featureScaled(REF_TIMING.transOutDissolve * 1000));
					return;
				}
				spike = {
					centre,
					resolve,
					phase: 'rising',
					t: 0,
					from: new Point(),
					to: new Point(),
					cell: 0,
					radius: 0,
					ball: null,
					trail: [],
					history: [],
					flash: null,
					puff: null,
					// never hold the round: whatever happens to the figure, the ball has landed by now
					watchdog: setTimeout(() => endSpike(), featureScaled(2500)),
				};
				targetAlpha = 1;
				if (drawnPlay?.name.startsWith('trans_in') && !drawnPlay.clip.loop) {
					// the toss is still in the air (a short spin): finish it quickly, then take off
					drawnPlay.rate = 3;
					drawnPlay.then = [name];
				} else start(name, []);
			}),
	});

	const onCue = (kind: CastCue) => {
		if (!figure) return;
		const set = secondSet && has('trans_in_02') ? '_02' : '';
		switch (kind) {
			case 'transIn': {
				// the reference picks its second gesture on half the free-game conversions
				secondSet = stateGame.gameType === 'freegame' && has('trans_in_02') && stateGame.spinRandom() < 0.5;
				const s = secondSet ? '_02' : '';
				targetAlpha = 1;
				if (has(`trans_in${s}`)) start(`trans_in${s}`, [`trans_loop${s}`]);
				break;
			}
			case 'transOut': {
				const name = `trans_out${set}`;
				if (has(name)) start(name, []);
				// the figure leaves at the clip's `cast_release` (rig event, or the drawn act's own); without one at
				// the reference's dissolve point
				const drawnRelease = drawn[name]?.events?.some((e) => e.name === 'cast_release');
				if (!clips.has(name) && !drawnRelease) releaseAt = performance.now() + featureScaled(REF_TIMING.transOutDissolve * 1000);
				break;
			}
			case 'transBack': {
				releaseAt = null;
				targetAlpha = 1;
				// three or more conversions: she turns to the crowd with a victory act once she has landed (SPEC 期待點 #1)
				const victory = stateGame.spikeSuccesses >= 6 ? firstOf('win_02', 'win_01') : stateGame.spikeSuccesses >= 3 ? firstOf('win_01', 'win_02') : null;
				const after = victory ? [victory, 'idle'] : ['idle'];
				if (drawn['trans_back']) {
					// she drops in from above the screen: shown at once, never faded in as a ghost
					snapAlpha = 'show';
					start('trans_back', after, true);
				} else if (has('trans_back')) start('trans_back', ['idle'], true);
				break;
			}
			case 'win01':
			case 'win02':
			case 'win025':
			case 'win03':
			case 'trigger': {
				// every cue resolves to an act the figure has (a figure with any win act always answers)
				const clip =
					kind === 'win01' ? firstOf('win_01', 'win_02')
					: kind === 'win02' ? firstOf('win_02', 'win_01')
					: kind === 'win025' ? firstOf('win_025', 'win_02', 'win_01')
					: firstOf('win_03', 'win_02', 'win_025', 'win_01');
				targetAlpha = 1;
				if (!clip) break;
				const playing = drawnPlay && !drawnPlay.clip.loop ? drawnPlay.name : null;
				if (playing === 'trans_back' || playing?.startsWith('trans_out') || spike) {
					// a landing (or the spike) on show: the reaction waits for it instead of cutting it (it replaces the
					// victory act, never adds to it)
					if (playing === 'trans_back') drawnPlay!.then = [clip, 'idle'];
					break;
				}
				if (playing?.startsWith('win_') && kind !== 'win03' && kind !== 'trigger') break;
				if (playing?.startsWith('win_')) {
					drawnPlay!.then = [clip, 'idle'];
					break;
				}
				start(clip, ['idle']);
				break;
			}
			default:
				break;
		}
	};

	let seen = stateGame.castReaction.seq;
	$effect(() => {
		const { seq, kind } = stateGame.castReaction;
		if (!figure || seq === seen) return;
		seen = seq;
		onCue(kind);
	});

	// ── placement ───────────────────────────────────────────────────────────
	// The band runs from the housing's ink edge (plus a gap) to the screen edge.
	// The figure keeps its natural size unless everything it reaches for over all
	// of its clips would not fit the band; it never crosses the housing.
	$effect(() => {
		if (!figure || !measure) return;
		const toCanvasX = (x: number) => std.x + (x - std.width * std.anchor) * std.scale;
		const canvas = context.stateLayoutDerived.canvasSizes();
		const leftLimit = toCanvasX(props.innerEdge + BOARD_GAP);
		const rightLimit = canvas.width - SCREEN_GAP * std.scale;
		const band = Math.max(0, rightLimit - leftLimit);
		const natural = (props.height * 0.82 * std.scale) / measure.height;
		const reach = measure.left + measure.right;
		const top = std.y + (props.topY - std.height * std.anchor) * std.scale;
		// feet on the natural floor line whatever the scale (a figure shrunk to fit stands lower, not in the air),
		// and never behind the bet bar or its dial. The bar lives in the standard box (not at the canvas bottom
		// on 4:3), so the floor is taken in standard units.
		const toCanvasY = (y: number) => std.y + (y - std.height * std.anchor) * std.scale;
		const floor = toCanvasY(std.height - uiTheme.barHeight * barBoost(canvas) - DIAL_RISE);
		const naturalFeet = Math.min(top + measure.height * natural, floor);
		// and the highest thing it ever reaches for (the raised flask, the hop) stays under the corner logo:
		// on wide, short windows the figure gives way rather than the logo
		const fitsUnderLogo = naturalFeet >= floor - 1 ? (floor - top) / measure.top : Infinity;
		const s = Math.max(0, Math.min(natural, band / reach, fitsUnderLogo));
		// Portrait: the feet are hidden behind the housing, so what counts is how much stands above its edge. From
		// the size BEFORE the figure was narrowed to its half of the strip, 390x844 showed a head and shoulders and
		// lost the crouch, and 425x812 pushed the raised ball off the screen (audit 12-29). At the size it gets: the
		// share asked for shows at rest, and the highest reach stays on the screen (it wins, she then stands lower).
		const feet = props.behind
			? Math.max(
					toCanvasY(props.behind.edgeY) + (1 - props.behind.visible) * measure.height * s,
					PORTRAIT_TOP_GAP + measure.top * REACH_STRETCH * s,
				)
			: naturalFeet;
		figure.view.scale.set(s);
		const centred = leftLimit + measure.left * s + (band - reach * s) / 2;
		figure.view.x = props.behind ? Math.min(centred, toCanvasX(props.behind.rightX) - BODY_RIGHT * s) : centred;
		figure.view.y = feet;
		// Portrait: she stands behind the housing, and nothing of her shows below its top edge. The housing is
		// narrower than the screen: the captain's back-swung hand in the crouch came out beside it on its own.
		if (edgeMask && drawnSprite) {
			edgeMask.clear();
			if (props.behind) edgeMask.rect(0, -canvas.height, canvas.width, canvas.height + toCanvasY(props.behind.edgeY) + MASK_UNDER).fill(0xffffff);
			const mask = props.behind ? edgeMask : null;
			if (figure.view.mask !== mask) figure.view.mask = mask;
			if (drawnSprite.mask !== mask) drawnSprite.mask = mask;
		}
		if (shadow) {
			// only where the whole figure stands in view (portrait shows it waist-up behind the housing)
			shadow.visible = figure.view.y >= floor - 1;
			shadow.position.set(figure.view.x, figure.view.y + 4 * s);
			shadow.scale.set(2.5 * s, 0.2 * s);
		}
	});
</script>
