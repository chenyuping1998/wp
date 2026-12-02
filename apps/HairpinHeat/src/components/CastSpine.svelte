<script lang="ts">
	/**
	 * One side character as a spine-motion-kit Spine 4.3 rig (game/castSpine43.ts, the vendored 4.3
	 * runtime), standing in the band right of the board and facing it. Ported from Bounty Blade (1125G).
	 *
	 * Facing is per figure (castRig43.CAST_MIRROR / boardDir), never global: Hairpin Heat's driver and
	 * rival are drawn already looking toward the viewer's LEFT, so they are NOT mirrored (scale.x
	 * positive) and their board side is rig -x. A figure drawn facing right would be mirrored (scale.x
	 * negative) with its board side on rig +x. Everything that depends on it — the placement's reach
	 * toward the board (CastMeasure.toward, oriented in castRig43), the `enter` gate, a drawn big
	 * reaction's anchor — goes through boardDir. The band, its inner edge (`innerEdge` = the frame's ink),
	 * the mask and the shadow are in screen space and need no direction (the shadow follows the feet when a
	 * clip moves them off the spot — the driver's `enter` slide — through the view's own signed scale).
	 *
	 * A figure that has not been exported (castRig43.loadCast resolves null: the rival until her rig is
	 * made) draws nothing and takes no cues; it shows up on its own once index.json lists it.
	 *
	 * Cues (stateGame.castReaction, fired by the book handlers and the tease / entry presentation; no
	 * timing of the round lives here) → clips:
	 *   enter     enter → idle; waits while the MG <-> FG cover is up (stateGame.sceneCovered) and while
	 *             the figure is not shown (props.visible false: the free games' entry card stands her down
	 *             through featureSplashShow, or the band is too narrow), and fades the figure in with it.
	 *             The driver's `enter` slides him in from the screen's right edge. (1126L, QA 1126K: the
	 *             rival's `enter` used to play out hidden behind the entry card — 0 of 22 FG entries showed
	 *             it, her `cast_land` never sounded; now it plays when START takes the card away.)
	 *   watch     watch → watch_loop (held); no-op while already watching
	 *   watchEnd  watch_end → idle (only from watch / watch_loop)
	 *   winSmall  win_small → idle (dropped while win_big plays)
	 *   winBig    win_big → idle (from watching: watch_end first). Another winBig while win_big is still
	 *             playing is the same celebration and is dropped instead of restarting it mid-clip (a FG
	 *             total right after a ≥ 10x board, a cue arriving twice).
	 *             A figure with a hand-drawn sheet registered in game/castBigTimeline.ts plays that
	 *             instead (none in Hairpin Heat: CAST_BIG is empty, so this is always the rig's win_big).
	 * A cue that arrives while another reaction plays replaces it with the rig's default 0.16 s mix,
	 * except that a win cue taken WHILE watching goes through watch_end first. On a car / duel board the
	 * handlers fire watchEnd and then the win cue in the same tick, so the win replaces watch_end at its
	 * first frame and mixes straight out of the lean (looked at frame by frame, no pop: qa/1125G/trans).
	 * A clip a rig does not have is replaced by the nearest one it has.
	 * Clips always play at their own speed (turbo too); nothing waits for them.
	 * The rig's keyed events play their own short sounds (1125I, CAST_EVENT_CUES below): nod (win_small
	 * 0.40 s) a glove creak, pump (win_big 0.36 s) a glove slap and a crowd "hey", land (enter 0.54 s) a
	 * boot on tarmac — at modest volume, and only while the band shows the figure.
	 */
	import { AlphaFilter, Container, Graphics, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { CastSpine43 } from '../game/castSpine43';
	import { boardDir, loadCast, type CastMeasure, type CastWho } from '../game/castRig43';
	import { stateGame, type CastCue } from '../game/stateGame.svelte';
	import { CAST_BIG, CAST_BIG_FPS, castBigDrawingAt, castBigHolds, castBigSequence, type CastBigVariant } from '../game/castBigTimeline';
	import { getContext } from '../game/context';

	type Props = {
		who: CastWho;
		/** the band, main-layout units: its inner (board-side) edge and its outer edge */
		left: number;
		right: number;
		/** the frame's right and bottom ink edges: nothing of the figure is drawn left of the frame's edge */
		inkRight: number;
		inkBottom: number;
		/** the floor line (feet) */
		foot: number;
		/** tallest the figure may be, over every clip */
		maxHeight: number;
		/** nothing of the figure above this y (the free-game counter / meter); 0 = no limit */
		topLimit: number;
		/** false in a narrow band, or while a splash stands it down */
		visible: boolean;
	};
	const props: Props = $props();
	const app = getContextApp();
	const context = getContext();

	/** the rigs' keyed events -> their cues (Sound.svelte CN_SFX_FILES) */
	const CAST_EVENT_CUES: Record<string, { name: 'cast_nod' | 'cast_pump' | 'cast_land'; volume: number }> = {
		nod: { name: 'cast_nod', volume: 0.45 },
		pump: { name: 'cast_pump', volume: 0.5 },
		land: { name: 'cast_land', volume: 0.55 },
	};

	/** the figure (over all its clips) fills at most this share of the band's width */
	const BAND_FILL = 0.94;
	const FADE_OUT_S = 0.12;
	const FADE_IN_S = 0.35;
	/** a figure that got no `enter` (a path with no entry beat) shows itself on idle after this long */
	const NO_ENTER_FALLBACK_S = 2.5;
	const SHADOW = { color: 0x1b1a1f, alpha: 0.22 };

	/** rig x direction toward the board for this figure (+1 mirrored / drawn facing right, -1 drawn facing left) */
	const dir = $derived(boardDir(props.who) as 1 | -1);

	// Everything lives in one holder in this component's parent (a MainContainer
	// drawn before the board's housing), so the figure is in main-layout units.
	const holder = new Container({ label: 'hh-cast' });
	getContextParent().addToParent(holder);

	let figure = $state<CastSpine43 | null>(null);
	let measure = $state<CastMeasure | null>(null);
	let shadow: Graphics | null = null;
	/** the shadow's spot under the feet at rest (placement) */
	let shadowAt = { x: 0, y: 0 };
	/** the feet's mean rig x on the pose the figure was built on (idle t = 0): the shadow moves with their offset */
	let feetRestX = 0;
	const feetX = (f: CastSpine43) => {
		const feet = f.skeleton.bones.filter((bone) => /^foot/.test(bone.data.name));
		return feet.length ? feet.reduce((sum, bone) => sum + bone.appliedPose.worldX, 0) / feet.length : 0;
	};
	let clip: Graphics | null = null;
	let clips = new Set<string>();
	/** set once the figure has made its entrance (or the fallback let it appear) */
	let entered = $state(false);
	/** an `enter` that arrived while the scene was covered */
	let enterPending = $state(false);
	/**
	 * true from an `enter` until the figure first stands inside its measured reach on the board side:
	 * a rig whose entrance travels in from the board side stays hidden until it has cleared the board,
	 * then fades in (the driver slides in from the screen edge, so for him it opens at once)
	 */
	let enterGate = false;
	const targetAlpha = $derived(props.visible && entered ? 1 : 0);

	// ── a hand-drawn big reaction, when one is registered (game/castBigTimeline.ts; none here) ─────
	type BigRun = { t: number; frames: Texture[]; holds: readonly number[]; sequence: readonly number[]; peakS: number; pumped: boolean };
	/** the sequence playing, or null */
	let big: BigRun | null = null;
	/** a winBig waiting for the rig to settle on idle */
	let bigPending = false;
	/** a watch that arrived during the sequence: played when it ends */
	let bigThen: 'watch' | null = null;
	let bigSprite: Sprite | null = null;
	/** which of the sheet's play orders this band can show (placement decides: 'low' under a tight ceiling) */
	let bigVariant: CastBigVariant = 'high';
	const bigFrames = () => {
		const sheet = CAST_BIG[props.who];
		if (!sheet) return null;
		const frames = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[sheet.key];
		return Array.isArray(frames) && frames.length > 0 ? (frames as Texture[]) : null;
	};
	/** skeleton units per atlas px of the registered sheet */
	const bigUnits = (px: number) => {
		const sheet = CAST_BIG[props.who];
		return sheet ? px * sheet.unitsPerPx * sheet.fit.scale : 0;
	};
	/** the drawings' reach in skeleton units (y up), from the frames' boxes and anchors, oriented like CastMeasure */
	const bigExtents = (frames: Texture[]) => {
		const fit = CAST_BIG[props.who]?.fit ?? { dx: 0, dy: 0, scale: 1 };
		let toward = 0;
		let away = 0;
		let top = 0;
		for (const frame of frames) {
			const anchor = frame.defaultAnchor ?? { x: 0.5, y: 1 };
			// drawn in the rig's orientation: the board side is the image's right when dir > 0, its left when dir < 0
			const right = bigUnits(frame.frame.width * (1 - anchor.x));
			const left = bigUnits(frame.frame.width * anchor.x);
			toward = Math.max(toward, fit.dx + (dir > 0 ? right : left));
			away = Math.max(away, -fit.dx + (dir > 0 ? left : right));
			top = Math.max(top, fit.dy + bigUnits(frame.frame.height * anchor.y));
		}
		return { toward, away, top };
	};
	const startBig = () => {
		const frames = bigFrames();
		if (!figure || !bigSprite || !frames) return;
		bigPending = false;
		const sheet = CAST_BIG[props.who];
		big = {
			t: 0,
			frames,
			holds: castBigHolds(props.who, frames.length, bigVariant),
			sequence: castBigSequence(props.who, frames.length, bigVariant),
			// the rig's win_big keys `pump` (glove slap + crowd "hey"); hidden on idle meanwhile, so the drawings cue it
			peakS: (bigVariant === 'low' ? sheet?.low?.peakS : sheet?.peakS) ?? 0,
			pumped: false,
		};
		// the rig waits hidden at idle t = 0 and comes back on it
		figure.play('idle', [], true, true);
		figure.setRigVisible(false);
		bigSprite.visible = true;
		poseBig();
	};
	const stopBig = (backToRig: boolean) => {
		const after = bigThen;
		big = null;
		bigPending = false;
		bigThen = null;
		if (bigSprite) bigSprite.visible = false;
		if (!figure) return;
		figure.setRigVisible(true);
		if (!backToRig) return;
		// the last drawing hands back to the rig's idle t = 0, no mix (frame 0 = the rest drawing)
		figure.play('idle', [], true, true);
		const watch = after === 'watch' ? pick('watch') : null;
		if (watch) figure.play(watch, then('watch_loop'));
	};
	/** advance the sequence (before the rig's own update in the same tick) */
	const stepBig = (dt: number) => {
		if (bigPending && !big && figure?.settledOn('idle')) {
			startBig();
			return;
		}
		if (!big) return;
		big.t += dt;
		poseBig();
	};
	const poseBig = () => {
		if (!big || !bigSprite) return;
		const frame = Math.floor(big.t * CAST_BIG_FPS + 1e-6);
		if (!big.pumped && big.t >= big.peakS) {
			big.pumped = true;
			const cue = CAST_EVENT_CUES.pump;
			if (props.visible) context.eventEmitter.broadcast({ type: 'soundCue', name: cue.name, volume: cue.volume });
		}
		const step = castBigDrawingAt(big.holds, frame);
		if (step >= big.holds.length) {
			stopBig(true);
			return;
		}
		const texture = big.frames[big.sequence[step]] ?? big.frames[big.frames.length - 1];
		const fit = CAST_BIG[props.who]?.fit ?? { dx: 0, dy: 0, scale: 1 };
		bigSprite.texture = texture;
		bigSprite.anchor.copyFrom(texture.defaultAnchor ?? { x: 0.5, y: 1 });
		// the anchor on skeleton (0, 0) plus the fit; x toward the board is rig dir·x
		bigSprite.position.set(dir * fit.dx, -fit.dy);
		bigSprite.scale.set(bigUnits(1));
	};

	// ── the figure ──────────────────────────────────────────────────────────
	/** QA (dev only): when set, the figure only moves on __HH_CAST__.step() (exact 0.12 s frames) */
	let manualClock = false;
	let advance: ((dt: number) => void) | null = null;

	$effect(() => {
		const who = props.who;
		const pixi = app.stateApp.pixiApplication;
		if (!pixi) return;
		let disposed = false;
		let mounted: CastSpine43 | null = null;
		/** this figure's own clock (ms): wall time normally, stepped by QA when manualClock is on */
		let clockMs = performance.now();
		let lastWall = clockMs;
		let loadedAt = 0;
		let shown = 0;
		let filtered = false;
		const fade = new AlphaFilter({ alpha: 1 });
		const fadeFilters = [fade];
		const step = (dt: number) => {
			if (!mounted) return;
			clockMs += dt * 1000;
			const now = clockMs;
			if (!entered && !enterPending && !stateGame.sceneCovered && (now - loadedAt) / 1000 > NO_ENTER_FALLBACK_S) entered = true;
			stepBig(dt);
			mounted.update(now);
			const view = mounted.view;
			// The figure is ~20 overlapping layers: fading the container's own alpha would let the hidden
			// ones (the far leg behind the trousers, the arm under the sleeve) show through. It is flattened
			// and the whole picture faded as one (AlphaFilter), only while it is neither fully shown nor hidden.
			if (enterGate && measure && mounted.reachAlong(boardDir(who) as 1 | -1) <= measure.toward * 1.02) enterGate = false;
			const goal = enterGate ? 0 : targetAlpha;
			if (shown !== goal) {
				const rate = dt / (goal < shown ? FADE_OUT_S : FADE_IN_S);
				shown = goal < shown ? Math.max(goal, shown - rate) : Math.min(goal, shown + rate);
			}
			if (shadow) {
				shadow.alpha = shown;
				shadow.visible = shown > 0;
				shadow.position.set(shadowAt.x + view.scale.x * (feetX(mounted) - feetRestX), shadowAt.y);
			}
			view.visible = shown > 0;
			if (shown > 0 && shown < 1) {
				fade.alpha = shown;
				if (!filtered) view.filters = fadeFilters;
			} else if (filtered) {
				view.filters = [];
			}
			filtered = shown > 0 && shown < 1;
		};
		const tick = () => {
			const wall = performance.now();
			const dt = Math.min(0.1, (wall - lastWall) / 1000);
			lastWall = wall;
			if (!manualClock) step(dt);
		};
		// QA steps in sub-steps no longer than a 60 fps frame (CastSpine43.update clamps a delta at 0.1 s)
		advance = (seconds: number) => {
			// step(0) still poses the figure (a cue taken since the last step shows its first frame)
			if (seconds <= 0) return step(0);
			let left = seconds;
			while (left > 1e-9) {
				const dt = Math.min(1 / 60, left);
				step(dt);
				left -= dt;
			}
		};
		void loadCast(who)
			.then((loaded) => {
				if (disposed) return;
				// not exported yet (index.json does not list it): nothing is drawn, no cue is taken
				if (!loaded) {
					if (import.meta.env.DEV) (window as unknown as { __HH_CAST__: unknown }).__HH_CAST__ = { who, absent: true };
					return;
				}
				mounted = new CastSpine43(loaded.rig, loaded.data, loaded.texture, `hh-cast-${who}`);
				mounted.onEvent = (name) => {
					const cue = CAST_EVENT_CUES[name];
					if (cue && props.visible) context.eventEmitter.broadcast({ type: 'soundCue', name: cue.name, volume: cue.volume });
				};
				shadow = new Graphics().ellipse(0, 0, 100, 100).fill(SHADOW);
				shadow.label = `hh-cast-shadow-${who}`;
				shadow.visible = false;
				// Nothing of the figure is drawn left of the frame's ink edge beside the frame, or left of the
				// band's edge below it (where the bar may reach further right): an arm thrown toward the board
				// is cut there rather than drawn over the reels (house-rules B6)
				clip = new Graphics();
				clip.label = `hh-cast-clip-${who}`;
				mounted.view.visible = false;
				mounted.view.mask = clip;
				// a drawn big reaction (none registered here) lives in the rig's own view: oriented, faded,
				// masked and hidden exactly like the rig
				bigSprite = new Sprite(Texture.EMPTY);
				bigSprite.label = `hh-cast-big-${who}`;
				bigSprite.visible = false;
				mounted.view.addChild(bigSprite);
				holder.addChild(shadow, clip, mounted.view);
				feetRestX = feetX(mounted);
				pixi.ticker.add(tick);
				clips = loaded.clips;
				measure = loaded.measure;
				clockMs = performance.now();
				loadedAt = clockMs;
				figure = mounted;
				// Cues that came while the rig was loading: only the latest is seen (the cue effect), so an
				// `enter` followed by a `watch` (a spin before the figure arrived) lost the entrance and the
				// figure stood hidden until the NO_ENTER_FALLBACK_S fallback (12-02 「人物很慢才出來」).
				// It makes its entrance now; the latest cue then plays on top.
				if (stateGame.castReaction.seq !== seen && stateGame.castReaction.kind !== 'enter') {
					if (stateGame.sceneCovered || !props.visible) enterPending = true;
					else startEnter();
				}
				// QA (dev only): the live figure, its measured extents and band, a steppable clock
				if (import.meta.env.DEV) {
					(window as unknown as { __HH_CAST__: unknown }).__HH_CAST__ = {
						who,
						absent: false,
						figure: mounted,
						measure: loaded.measure,
						clips: [...loaded.clips],
						sha1: loaded.rig.castPack.sha1 ?? null,
						dir: boardDir(who),
						band: () => ({
							left: props.left,
							right: props.right,
							inkRight: props.inkRight,
							inkBottom: props.inkBottom,
							foot: props.foot,
							maxHeight: props.maxHeight,
							topLimit: props.topLimit,
							visible: props.visible,
						}),
						state: () => ({ entered, enterPending, enterGate, shown, current: mounted?.current() ?? null }),
						/** freeze the figure's clock (true) or let it run on wall time again (false) */
						manual: (on: boolean) => {
							manualClock = on;
							lastWall = performance.now();
						},
						/** advance the figure's clock by `seconds` (manual mode) */
						step: (seconds: number) => advance?.(seconds),
					};
				}
			})
			.catch((error) => console.error(`Side character ${who}:`, error));
		return () => {
			disposed = true;
			pixi.ticker.remove(tick);
			advance = null;
			if (mounted) mounted.view.mask = null;
			big = null;
			bigPending = false;
			bigThen = null;
			bigSprite = null;
			mounted?.destroy();
			shadow?.destroy();
			clip?.destroy();
			shadow = null;
			clip = null;
			figure = null;
		};
	});

	// ── cues ────────────────────────────────────────────────────────────────
	/** the clip to play for `name`: the rig's own, or the nearest one it has */
	const NEAREST: Record<string, string[]> = {
		enter: ['enter', 'idle'],
		watch: ['watch', 'watch_loop'],
		watch_loop: ['watch_loop', 'watch'],
		watch_end: ['watch_end'],
		win_small: ['win_small', 'win_big'],
		win_big: ['win_big', 'win_small'],
		idle: ['idle'],
	};
	const pick = (name: string) => (NEAREST[name] ?? [name]).find((clipName) => clips.has(clipName)) ?? null;
	const watching = () => {
		const current = figure?.current();
		return current !== null && current !== undefined && (current === pick('watch') || current === pick('watch_loop'));
	};
	/** queue = what follows; empty entries (clips the rig lacks) are dropped, the last one loops */
	const then = (...names: string[]) => names.map(pick).filter((name): name is string => name !== null);

	const startEnter = () => {
		if (!figure) return;
		enterPending = false;
		const enter = pick('enter');
		// the figure is hidden when it enters: start on the clip's own first frame
		if (enter) figure.play(enter, then('idle'), enter === 'idle', true);
		// judged on the next update, once the clip's first frame is posed
		enterGate = enter === 'enter';
		entered = true;
	};

	/** winBig with a drawn sheet: settle the rig on idle first, then swap (stepBig) */
	const requestBig = () => {
		if (!figure) return;
		// another big win while the drawings play is the same celebration: it plays on (restarting jumped from the
		// raised cap / flag straight back to the rest drawing; 11-27 — turbo free spins come ~1 s apart)
		if (big) return;
		if (watching()) {
			const end = pick('watch_end');
			if (figure.current() === pick('watch') && pick('watch') !== pick('watch_loop')) figure.queue(then('watch_end', 'idle'));
			else if (end) figure.play(end, then('idle'));
			else figure.play('idle', [], true);
		} else if (!bigPending) {
			// a 0.16 s mix into idle from its start: the swap lands on the rest drawing
			figure.play('idle', [], true);
		}
		bigPending = true;
	};

	const onCue = (kind: CastCue) => {
		if (!figure) return;
		const busy = !!big || bigPending;
		switch (kind) {
			case 'enter':
				if (busy) stopBig(false);
				// not while the cover is up, nor while the figure is stood down (it would play unseen)
				if (stateGame.sceneCovered || !props.visible) enterPending = true;
				else startEnter();
				break;
			case 'watch': {
				if (busy) {
					bigThen = 'watch';
					break;
				}
				if (watching()) break;
				const watch = pick('watch');
				if (watch) figure.play(watch, then('watch_loop'));
				break;
			}
			case 'watchEnd': {
				if (busy) {
					bigThen = null;
					break;
				}
				if (!watching()) break;
				const end = pick('watch_end');
				if (figure.current() === pick('watch') && pick('watch') !== pick('watch_loop')) {
					// still settling into the watch: finish it, then let go
					figure.queue(then('watch_end', 'idle'));
				} else if (end) {
					figure.play(end, then('idle'));
				} else {
					figure.play('idle', [], true);
				}
				break;
			}
			case 'winSmall':
			case 'winBig': {
				if (kind === 'winBig' && bigFrames()) {
					requestBig();
					break;
				}
				// a small win never interrupts the big reaction
				if (busy) break;
				const bigClip = pick('win_big');
				// win_big already playing: the same celebration — a small win does not cut it, a
				// second winBig does not restart it
				if (bigClip && figure.current() === bigClip) break;
				const win = pick(kind === 'winSmall' ? 'win_small' : 'win_big');
				if (!win) break;
				const end = pick('watch_end');
				if (watching() && end) figure.play(end, then(win, 'idle'));
				else figure.play(win, then('idle'));
				break;
			}
			case 'idle':
				if (busy) stopBig(false);
				figure.play('idle', [], true);
				break;
			default:
				break;
		}
	};

	// An `enter` fired in the same tick as the character change (the scene swaps
	// under the cover and the handler cues straight after) is this figure's own.
	let seen = stateGame.castReaction.kind === 'enter' ? stateGame.castReaction.seq - 1 : stateGame.castReaction.seq;
	$effect(() => {
		const { seq, kind } = stateGame.castReaction;
		if (!figure || seq === seen) return;
		seen = seq;
		onCue(kind);
	});
	$effect(() => {
		if (figure && enterPending && !stateGame.sceneCovered && props.visible) startEnter();
	});

	// ── placement ───────────────────────────────────────────────────────────
	// The figure keeps the band's limits over ALL its clips (measured from the rig,
	// game/castRig43.ts): never wider than BAND_FILL of the band, never taller than
	// maxHeight, nothing above topLimit; feet on the floor line, centred in the band.
	$effect(() => {
		if (!figure || !measure) return;
		const sheet = CAST_BIG[props.who];
		const frames = sheet ? bigFrames() : null;
		const drawn = frames ? bigExtents(frames) : null;
		// 'fit': the drawings' reach counts everywhere; 'clip': only against a real ceiling (topLimit: the board's
		// frame in portrait, the free-spin counter in the free games) — a flag waved high must not go over those
		// (house rule: the cast never overlaps the board or the HUD), but in open sky it does not shrink the figure
		const extra = sheet?.place === 'fit' ? drawn : null;
		const toward = Math.max(measure.toward, extra?.toward ?? 0);
		const away = Math.max(measure.away, extra?.away ?? 0);
		const top = Math.max(measure.top, extra?.top ?? 0);
		const band = Math.max(0, props.right - props.left);
		const reach = toward + away;
		const room = props.topLimit > 0 ? props.foot - props.topLimit : Infinity;
		// the size the rig alone allows (v3); a drawn reaction that rises higher than that room plays its low
		// variant when the sheet has one (11-27: Stone kept the v3 size), else the figure shrinks to fit it
		const sRig = Math.max(0, Math.min(props.maxHeight / top, (band * BAND_FILL) / reach, room / top));
		const highFits = !drawn || drawn.top * sRig <= room + 0.5;
		bigVariant = !highFits && sheet?.low ? 'low' : 'high';
		const ceilingTop = bigVariant === 'low' ? top : Math.max(top, drawn?.top ?? 0);
		const s = Math.max(0, Math.min(props.maxHeight / top, (band * BAND_FILL) / reach, room / ceilingTop));
		// The board is left of the band, so the board-side reach is on the screen's left of the feet
		// whichever way the rig is drawn: mirrored (dir +1) its rig +x goes to screen left, unmirrored
		// (dir -1) its rig -x already is screen left.
		figure.view.scale.set(dir > 0 ? -s : s, s);
		figure.view.x = props.left + (band - reach * s) / 2 + toward * s;
		figure.view.y = props.foot;
		if (shadow) {
			shadowAt = { x: figure.view.x, y: props.foot + 4 * s };
			shadow.position.set(shadowAt.x + figure.view.scale.x * (feetX(figure) - feetRestX), shadowAt.y);
			shadow.scale.set(((measure.toward + measure.away) * 0.33 * s) / 100, (24 * s) / 100);
		}
		if (clip) {
			const far = 4 * (props.right - props.left + props.foot + 1000);
			const behindFrame = Math.min(props.inkRight, props.left);
			clip.clear()
				.rect(behindFrame, props.inkBottom - far, far, far)
				.rect(props.left, props.foot - far, far, far * 2)
				.fill(0xffffff);
		}
	});
</script>
