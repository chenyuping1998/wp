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
	 *   ready     (12-14, every spin while the reels run; Sumo Monkey's charge) ready → ready_loop (held): the
	 *             figure crouches, leans in and clenches the free hand. It counts as watching: everything
	 *             below that says "watching" / watch_end means this family too, with ready_end as its end
	 *             (stand up, fist opens). A rig without the clips plays watch instead.
	 *   watch     watch → watch_loop (held); no-op while already watching (crouched included: a car / duel /
	 *             finish reel after the spin keeps the crouch)
	 *   watchEnd  watch_end → idle (only from watch / watch_loop); ready_end → idle from the crouch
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
	 *
	 * 12-26 (game/castSet.ts, Stone: 重做成完整 Spine): a figure whose rig carries the big moves plays them as clips where the
	 * v25 set swaps in drawn sheets. Everything around them is the same — what starts, waits, follows or is dropped, the sizes,
	 * the times, the sounds; a run just has a `clip` instead of drawings (startClip / poseClip).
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
	import {
		CAST_BIG,
		CAST_BIG_FPS,
		CAST_DRAWN,
		type CastDrawnSheet,
		castBigDrawingAt,
		castBigDuration,
		drawnHoldAt,
		drawnHolds,
		drawnSequence,
		drawnShortHolds,
		type CastBigVariant,
		type DrawnMove,
	} from '../game/castBigTimeline';
	import { SPINE_CONTINUE, SPINE_MISS_MIX, SPINE_MOVES, SPINE_PEAK, SPINE_TEASE } from '../game/castSet';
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

	// ── hand-drawn sequences (game/castBigTimeline.ts: CAST_BIG = the big reaction, CAST_DRAWN = win / trigger) ──
	/**
	 * One run plays a SEGMENT of a sheet's play order: the whole of it ('full'), its start up to the tease hold
	 * ('tease': it stays on the held drawing, breathing, until `trigger` carries it on or `teaseMiss` plays it back
	 * to drawing 0), or the rest of it from the hold. A run that ends 'rig' hands back to the rig's idle t = 0 (the
	 * rest drawing), so a next run can start from drawing 0 without a pop.
	 */
	/** full: the whole move; tease: on to the trigger's hold; short: the whole move on the sheet's short holds */
	type DrawnMode = 'full' | 'tease' | 'short';
	type BigRun = {
		t: number;
		move: DrawnMove;
		frames: Texture[];
		sequence: readonly number[];
		holds: readonly number[];
		/** the segment: steps of `sequence` from..to (inclusive), played forward (dir 1) or backward (dir -1) */
		from: number;
		to: number;
		dir: 1 | -1;
		end: 'rig' | 'hold';
		/** frames the segment's first step is held instead of its table value (continuing from the hold) */
		firstHold: number | null;
		/** the step whose drawing lands the high point: the rig's `pump` sound fires on it (forward runs only) */
		peakStep: number;
		pumped: boolean;
		/** 12-16: a base-game win under 1x on the sheet's short holds (its peak sound is the nod's) */
		short: boolean;
		/** the trigger sheet's hold step (tease runs) */
		holdAt: number;
		/** 12-26: the rig clip that plays this run (null = drawings) and how long it lasts */
		clip: string | null;
		seconds: number;
		/** set while the tease is still on its way to the hold: what to do once it gets there */
		after: 'continue' | 'release' | null;
	};
	/** the sequence playing, or null */
	let big: BigRun | null = null;
	/** a drawn run waiting for the rig to settle on idle */
	let bigPending: { move: DrawnMove; mode: DrawnMode } | null = null;
	/** a cue that arrived during the sequence: played when it ends */
	let bigThen: 'watch' | 'ready' | 'trigger' | 'winDrawn' | 'winShort' | 'winSmall' | 'winBig' | null = null;
	let bigSprite: Sprite | null = null;
	/** which of each sheet's play orders this band can show (placement decides: 'low' under a tight ceiling) */
	let drawnVariant: Partial<Record<DrawnMove, CastBigVariant>> = {};
	/** QA: the size the rig alone allows vs the size the drawn moves leave (dev __HH_CAST__.state().size) */
	let sizeNote: Record<string, number | null> = {};
	/** how far over the rig's own top a drawn move may reach before it counts against a ceiling (see placement) */
	const TOP_SLACK = 1.02;
	/** a tease never holds longer than this (a lost cue must not freeze the figure) */
	const TEASE_HOLD_MAX_S = 12;
	const sheetOf = (move: DrawnMove) => CAST_DRAWN[props.who]?.[move] ?? (move === 'big' ? CAST_BIG[props.who] : undefined);
	const framesOf = (move: DrawnMove) => {
		const sheet = sheetOf(move);
		if (!sheet) return null;
		const frames = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[sheet.key];
		return Array.isArray(frames) && frames.length > 0 ? (frames as Texture[]) : null;
	};
	/** 12-26: this figure's rig plays the big moves itself */
	let spineSet = false;
	/** how far each of its clips reaches (rig units), stamped by design/build_cast_spine.py */
	let clipReach: Record<string, { toward: number; away: number; top: number }> = {};
	/** the figure can show `move`: a rig clip, or a loaded drawn sheet */
	const hasMove = (move: DrawnMove) => (spineSet ? clips.has(SPINE_MOVES[move].high) : framesOf(move) !== null);
	const spineClip = (move: DrawnMove, mode: DrawnMode = 'full') => {
		const m = SPINE_MOVES[move];
		if (mode === 'short' && m.short) return m.short;
		return drawnVariant[move] === 'low' && m.low ? m.low : m.high;
	};
	/** skeleton units per atlas px of a registered sheet */
	const unitsOf = (move: DrawnMove, px: number) => {
		const sheet = sheetOf(move);
		return sheet ? px * sheet.unitsPerPx * sheet.fit.scale : 0;
	};
	/** a sheet's reach in skeleton units (y up), from the frames' boxes and anchors, oriented like CastMeasure */
	const drawnExtents = (move: DrawnMove, frames: Texture[], used?: readonly number[]) => {
		const fit = sheetOf(move)?.fit ?? { dx: 0, dy: 0, scale: 1 };
		let toward = 0;
		let away = 0;
		let top = 0;
		for (const frame of used ? [...new Set(used)].map((i) => frames[i]).filter((f) => !!f) : frames) {
			const anchor = frame.defaultAnchor ?? { x: 0.5, y: 1 };
			// drawn in the rig's orientation: the board side is the image's right when dir > 0, its left when dir < 0
			const right = unitsOf(move, frame.frame.width * (1 - anchor.x));
			const left = unitsOf(move, frame.frame.width * anchor.x);
			toward = Math.max(toward, fit.dx + (dir > 0 ? right : left));
			away = Math.max(away, -fit.dx + (dir > 0 ? left : right));
			top = Math.max(top, fit.dy + unitsOf(move, frame.frame.height * anchor.y));
		}
		return { toward, away, top };
	};
	/** 12-26: the same run on the rig's own clip; `at` / `mix`: from inside the clip (the trigger carrying on from the tease) */
	const startClip = (move: DrawnMove, mode: DrawnMode, at = 0, mix = 0) => {
		bigPending = null;
		if (!figure) return;
		const tease = mode === 'tease';
		const clip = tease ? SPINE_TEASE.in : spineClip(move, mode);
		big = {
			t: at,
			move,
			frames: [],
			sequence: [],
			holds: [],
			from: 0,
			to: 0,
			dir: 1,
			end: tease ? 'hold' : 'rig',
			firstHold: null,
			peakStep: 0,
			pumped: false,
			short: mode === 'short',
			holdAt: 0,
			clip,
			seconds: figure.clipSeconds(clip),
			after: null,
		};
		// it leaves the rest pose at once, no blend: a blend would hold the arm back while its drawings change
		figure.playMove(clip, tease ? SPINE_TEASE.hold : null, at, mix);
	};
	const poseClip = () => {
		if (!big || big.t < big.seconds) return;
		if (big.end === 'rig') return stopBig(true);
		// the held tease: what was asked for on the way runs now, else it breathes on (the hold clip loops)
		if (big.after === 'continue') return continueFromHold();
		if (big.after === 'release' || big.t - big.seconds > TEASE_HOLD_MAX_S) return releaseHold();
	};
	const startDrawn = (move: DrawnMove, mode: DrawnMode) => {
		if (spineSet) return startClip(move, mode);
		const frames = framesOf(move);
		const sheet = sheetOf(move);
		bigPending = null;
		if (!figure || !bigSprite || !frames || !sheet) return;
		const variant = drawnVariant[move] ?? 'high';
		const sequence = drawnSequence(sheet, frames.length, variant);
		const fullHolds = drawnHolds(sheet, frames.length, variant);
		const shortHolds = mode === 'short' ? drawnShortHolds(sheet, frames.length, variant) : null;
		const holds = shortHolds ?? fullHolds;
		const peakS = (variant === 'low' ? sheet.low?.peakS : sheet.peakS) ?? 0;
		const holdAt = Math.min(sequence.length - 1, drawnHoldAt(frames.length));
		big = {
			t: 0,
			move,
			frames,
			sequence,
			holds,
			from: 0,
			to: mode === 'tease' ? holdAt : sequence.length - 1,
			dir: 1,
			end: mode === 'tease' ? 'hold' : 'rig',
			firstHold: null,
			// the rig's win_big keys `pump` (glove slap + crowd "hey"); hidden on idle meanwhile, so the drawings cue it
			// the peak is a drawing (step), found on the full timing: the short run hits the same drawing
			peakStep: castBigDrawingAt(fullHolds, Math.floor(peakS * CAST_BIG_FPS + 1e-6)),
			pumped: false,
			short: !!shortHolds,
			holdAt,
			clip: null,
			seconds: 0,
			after: null,
		};
		// the rig waits hidden at idle t = 0 and comes back on it
		figure.play('idle', [], true, true);
		figure.setRigVisible(false);
		bigSprite.visible = true;
		poseBig(0);
	};
	/** the tease's held run carries on to the end of the trigger move */
	const continueFromHold = () => {
		if (!big || big.move !== 'trigger' || big.end !== 'hold') return;
		if (big.t < segmentSeconds(big)) {
			big.after = 'continue';
			return;
		}
		if (big.clip) return startClip('trigger', 'full', SPINE_CONTINUE.at, SPINE_CONTINUE.mix);
		big = { ...big, t: 0, from: big.holdAt, to: big.sequence.length - 1, dir: 1, end: 'rig', firstHold: 4, after: null };
		poseBig(0);
	};
	/** the tease came to nothing: from where it is, back to drawing 0 (the rig's rest) */
	const releaseHold = () => {
		if (!big || big.move !== 'trigger' || big.end !== 'hold') return;
		if (big.clip) {
			const miss = SPINE_TEASE.miss;
			big = { ...big, t: 0, clip: miss, seconds: figure?.clipSeconds(miss) ?? 0, dir: -1, end: 'rig', after: null };
			figure?.playMove(miss, null, 0, SPINE_MISS_MIX);
			return;
		}
		const at = big.t < segmentSeconds(big) ? segmentStep(big) : big.holdAt;
		big = { ...big, t: 0, from: at, to: 0, dir: -1, end: 'rig', firstHold: 4, after: null };
		poseBig(0);
	};
	const segmentSteps = (run: BigRun) => {
		const steps: number[] = [];
		for (let i = run.from; run.dir > 0 ? i <= run.to : i >= run.to; i += run.dir) steps.push(i);
		return steps;
	};
	const segmentHolds = (run: BigRun) => segmentSteps(run).map((step, i) => (i === 0 && run.firstHold !== null ? run.firstHold : run.holds[step]));
	const segmentSeconds = (run: BigRun) => (run.clip ? run.seconds : castBigDuration(segmentHolds(run)));
	const segmentStep = (run: BigRun) => {
		const steps = segmentSteps(run);
		return steps[Math.min(steps.length - 1, castBigDrawingAt(segmentHolds(run), Math.floor(run.t * CAST_BIG_FPS + 1e-6)))];
	};
	const stopBig = (backToRig: boolean) => {
		const after = bigThen;
		big = null;
		bigPending = null;
		bigThen = null;
		if (bigSprite) bigSprite.visible = false;
		if (!figure) return;
		figure.setRigVisible(true);
		if (!backToRig) return;
		// the last drawing hands back to the rig's idle t = 0, no mix (frame 0 = the rest drawing)
		figure.play('idle', [], true, true);
		// a win that came while the missed tease was playing back (winInfo follows reveal at once): it plays now
		if (after === 'winDrawn' || after === 'winShort' || after === 'winSmall' || after === 'winBig') {
			onCue(after);
			return;
		}
		if (after === 'trigger' && hasMove('trigger')) {
			startDrawn('trigger', 'full');
			return;
		}
		const watch = after === 'watch' ? pick('watch') : after === 'ready' ? pick('ready') : null;
		if (watch) figure.play(watch, after === 'ready' ? then('ready_loop') : then('watch_loop'));
	};
	/** advance the sequence (before the rig's own update in the same tick) */
	const stepBig = (dt: number) => {
		if (bigPending && !big && figure?.settledOn('idle')) {
			startDrawn(bigPending.move, bigPending.mode);
			return;
		}
		if (!big) return;
		big.t += dt;
		poseBig(dt);
	};
	const poseBig = (dt: number) => {
		if (big?.clip) return poseClip();
		if (!big || !bigSprite) return;
		const steps = segmentSteps(big);
		const holds = segmentHolds(big);
		const total = castBigDuration(holds);
		let i = castBigDrawingAt(holds, Math.floor(big.t * CAST_BIG_FPS + 1e-6));
		let breath = 0;
		if (i >= steps.length) {
			if (big.end === 'rig') {
				stopBig(true);
				return;
			}
			// holding the tease: what was asked for on the way runs now, else breathe on the held drawing
			if (big.after === 'continue') return continueFromHold();
			if (big.after === 'release') return releaseHold();
			const held = big.t - total;
			if (held > TEASE_HOLD_MAX_S) return releaseHold();
			i = steps.length - 1;
			breath = Math.sin((held / 1.7) * Math.PI * 2);
		}
		const step = steps[i];
		if (!big.pumped && big.dir > 0 && big.end === 'rig' && step >= big.peakStep && big.peakStep > 0) {
			big.pumped = true;
			// a win under 1x gets the glove creak, not the crowd's "hey"
			const cue = big.short ? CAST_EVENT_CUES.nod : CAST_EVENT_CUES.pump;
			if (props.visible) context.eventEmitter.broadcast({ type: 'soundCue', name: cue.name, volume: cue.volume });
		}
		const texture = big.frames[big.sequence[step]] ?? big.frames[big.frames.length - 1];
		const fit = sheetOf(big.move)?.fit ?? { dx: 0, dy: 0, scale: 1 };
		bigSprite.texture = texture;
		bigSprite.anchor.copyFrom(texture.defaultAnchor ?? { x: 0.5, y: 1 });
		// the anchor on skeleton (0, 0) plus the fit; x toward the board is rig dir·x
		bigSprite.position.set(dir * fit.dx, -fit.dy);
		// the held tease breathes: about 1 % taller / 0.4 % narrower about the soles, one breath in 1.7 s (12-09 B1)
		bigSprite.scale.set(unitsOf(big.move, 1) * (1 - 0.004 * breath), unitsOf(big.move, 1) * (1 + 0.011 * breath));
		void dt;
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
					// a big move's high point: the glove slap and the crowd, or the creak for a win under 1x (as the drawings cue it)
					const cue = name === SPINE_PEAK ? (big?.short ? CAST_EVENT_CUES.nod : CAST_EVENT_CUES.pump) : CAST_EVENT_CUES[name];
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
				spineSet = loaded.spine;
				clipReach = loaded.rig.castPack.clips ?? {};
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
						state: () => ({
							entered,
							enterPending,
							enterGate,
							shown,
							current: mounted?.current() ?? null,
							// 12-09: the drawn run (move, segment, step) and the variant each sheet plays at this size
							drawn: big ? { move: big.move, end: big.end, dir: big.dir, step: big.clip ?? segmentStep(big), t: big.t } : null,
							drawnPending: bigPending,
							variants: { ...drawnVariant },
							size: { ...sizeNote },
						}),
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
			bigPending = null;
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
		ready: ['ready', 'watch', 'watch_loop'],
		ready_loop: ['ready_loop', 'watch_loop', 'watch'],
		ready_end: ['ready_end', 'watch_end'],
		win_small: ['win_small', 'win_big'],
		win_big: ['win_big', 'win_small'],
		idle: ['idle'],
	};
	const pick = (name: string) => (NEAREST[name] ?? [name]).find((clipName) => clips.has(clipName)) ?? null;
	/** the held clips of the two watching families: [first, loop, end] (12-14: the spin's crouch, the reels' lean) */
	const FAMILIES = [
		['ready', 'ready_loop', 'ready_end'],
		['watch', 'watch_loop', 'watch_end'],
	] as const;
	/** the family the figure is in now (its first or loop clip is playing), or null */
	const family = () => {
		const current = figure?.current();
		if (current === null || current === undefined) return null;
		return FAMILIES.find(([first, loop]) => current === pick(first) || current === pick(loop)) ?? null;
	};
	const watching = () => family() !== null;
	/** the end clip of the family playing (watch_end / ready_end) */
	const endClip = () => {
		const f = family();
		return f ? pick(f[2]) : pick('watch_end');
	};
	/** still in the family's first clip (a one-shot with its own loop after it): its end is queued, not cut in */
	const inFirstClip = () => {
		const f = family();
		return !!f && figure?.current() === pick(f[0]) && pick(f[0]) !== pick(f[1]);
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

	/** a drawn run: settle the rig on idle first, then swap (stepBig) */
	const requestDrawn = (move: DrawnMove, mode: DrawnMode) => {
		if (!figure) return;
		// another big win while the drawings play is the same celebration: it plays on (restarting jumped from the
		// raised cap / flag straight back to the rest drawing; 11-27 — turbo free spins come ~1 s apart). Nothing
		// cuts a drawn run or one about to start; cues that must follow one queue on bigThen.
		if (big || bigPending) return;
		if (watching()) {
			const end = endClip();
			if (inFirstClip() && end) figure.queue([end, ...then('idle')]);
			else if (end) figure.play(end, then('idle'));
			else figure.play('idle', [], true);
		} else {
			// a 0.16 s mix into idle from its start: the swap lands on the rest drawing
			figure.play('idle', [], true);
		}
		bigPending = { move, mode };
	};
	/** a cue that must follow the drawn run: a later, lesser one never replaces it (turbo free spins: the next spin's
	 *  watch came during the drawn win and wiped the retrigger queued behind it, 12-09) */
	const THEN_RANK = { watch: 0, ready: 0, winSmall: 1, winShort: 1, winDrawn: 1, winBig: 2, trigger: 3 } as const;
	const queueThen = (kind: NonNullable<typeof bigThen>) => {
		if (!bigThen || THEN_RANK[kind] >= THEN_RANK[bigThen]) bigThen = kind;
	};
	/** the tease is holding (or on its way to the hold, or about to start) */
	const teasing = () => (big?.move === 'trigger' && big.end === 'hold') || bigPending?.mode === 'tease';
	/** the rig's own watch_end → idle (a cue a figure without the drawn sheet falls back on) */
	const letGo = () => {
		if (!figure || !watching()) return;
		const end = endClip();
		if (inFirstClip() && end) figure.queue([end, ...then('idle')]);
		else if (end) figure.play(end, then('idle'));
		else figure.play('idle', [], true);
	};

	const onCue = (kind: CastCue) => {
		if (!figure) return;
		const busy = !!big || !!bigPending;
		switch (kind) {
			case 'enter':
				if (busy) stopBig(false);
				// not while the cover is up, nor while the figure is stood down (it would play unseen)
				if (stateGame.sceneCovered || !props.visible) enterPending = true;
				else startEnter();
				break;
			// 12-14: the charge while the reels run (every spin but the SLASH SPIN board, which frames its reels)
			case 'ready': {
				if (teasing()) break;
				if (busy) {
					queueThen('ready');
					break;
				}
				if (watching()) break;
				const ready = pick('ready');
				if (ready) figure.play(ready, ready === pick('ready_loop') ? [] : then('ready_loop'), ready === pick('ready_loop'));
				break;
			}
			case 'watch': {
				// the held tease is itself the figure watching
				if (teasing()) break;
				if (busy) {
					queueThen('watch');
					break;
				}
				if (watching()) break;
				const watch = pick('watch');
				if (watch) figure.play(watch, then('watch_loop'));
				break;
			}
			case 'watchEnd': {
				if (busy) {
					if (bigThen === 'watch' || bigThen === 'ready') bigThen = null;
					break;
				}
				letGo();
				break;
			}
			// 12-09 B1: the scatter tease — the hand goes to the goggles (trigger drawing 2) and holds
			case 'tease': {
				if (!hasMove('trigger')) {
					if (!busy && !watching()) {
						const watch = pick('watch');
						if (watch) figure.play(watch, then('watch_loop'));
					}
					break;
				}
				if (busy) break;
				requestDrawn('trigger', 'tease');
				break;
			}
			case 'teaseMiss': {
				if (bigPending?.mode === 'tease') {
					// it never got going: the rig is settling on idle already
					bigPending = null;
					figure.play('idle', [], true);
					break;
				}
				if (big?.move === 'trigger' && big.end === 'hold') {
					if (big.t < segmentSeconds(big)) big.after = 'release';
					else releaseHold();
					break;
				}
				if (!busy) letGo();
				break;
			}
			// free games won / extended: on from the held goggles, else the whole move
			case 'trigger': {
				if (!hasMove('trigger')) {
					// no drawn move: the rig's big reaction stands in
					if (busy) break;
					const win = pick('win_big');
					if (!win) break;
					const end = endClip();
					if (watching() && end) figure.play(end, then(win, 'idle'));
					else figure.play(win, then('idle'));
					break;
				}
				if (bigPending?.mode === 'tease') {
					bigPending = { move: 'trigger', mode: 'full' };
					break;
				}
				if (big?.move === 'trigger') {
					if (big.end === 'hold') continueFromHold();
					break;
				}
				if (busy) {
					queueThen('trigger');
					break;
				}
				requestDrawn('trigger', 'full');
				break;
			}
			case 'idle':
				if (busy) stopBig(false);
				figure.play('idle', [], true);
				break;
			case 'winDrawn':
			case 'winShort':
			case 'winSmall':
			case 'winBig':
				// the missed tease is still playing back to rest (~10 frames): the win waits for it, not dropped
				if (big?.move === 'trigger' && big.dir < 0) {
					queueThen(kind);
					break;
				}
				onWin(kind);
				break;
			default:
				break;
		}
	};
	const onWin = (kind: 'winDrawn' | 'winShort' | 'winSmall' | 'winBig') => {
		if (!figure) return;
		const busy = !!big || !!bigPending;
		switch (kind) {
			case 'winDrawn': {
				if (hasMove('win')) {
					// a small win never interrupts a drawn run (the tease hold, the big reaction)
					if (!busy) requestDrawn('win', 'full');
					break;
				}
				onCue('winSmall');
				break;
			}
			// 12-16: a base-game win under 1x — the fist pump on shorter holds; a figure without it nods
			case 'winShort': {
				const sheet = sheetOf('win');
				const frames = framesOf('win');
				if (spineSet ? clips.has(SPINE_MOVES.win.short ?? '') : sheet && frames && drawnShortHolds(sheet, frames.length, drawnVariant.win ?? 'high')) {
					if (!busy) requestDrawn('win', 'short');
					break;
				}
				onCue('winSmall');
				break;
			}
			case 'winSmall':
			case 'winBig': {
				if (kind === 'winBig' && hasMove('big')) {
					// during another drawn run (the small win, the trigger) it follows it; during the big one it is the same
					if ((big && big.move !== 'big') || (bigPending && bigPending.move !== 'big')) queueThen('winBig');
					else requestDrawn('big', 'full');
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
				const end = endClip();
				if (watching() && end) figure.play(end, then(win, 'idle'));
				else figure.play(win, then('idle'));
				break;
			}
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
		const loadedReach = spineSet ? clipReach : null;
		// 'fit' sheets: the drawings' reach counts everywhere; 'clip': only against a real ceiling (topLimit: the
		// board's frame in portrait, the free-spin counter in the free games) — a flag waved high must not go over
		// those (house rule: the cast never overlaps the board or the HUD), but in open sky it does not shrink the figure
		const sheets = (['big', 'win', 'trigger'] as const)
			.map((move) => ({ move, sheet: sheetOf(move), frames: framesOf(move) }))
			.filter((d): d is { move: DrawnMove; sheet: CastDrawnSheet; frames: Texture[] } => !spineSet && !!d.sheet && !!d.frames);
		let toward = measure.toward;
		let away = measure.away;
		let top = measure.top;
		for (const d of sheets) {
			if (d.sheet.place !== 'fit') continue;
			const e = drawnExtents(d.move, d.frames);
			toward = Math.max(toward, e.toward);
			away = Math.max(away, e.away);
			top = Math.max(top, e.top);
		}
		const band = Math.max(0, props.right - props.left);
		const reach = toward + away;
		const room = props.topLimit > 0 ? props.foot - props.topLimit : Infinity;
		// the size the rig alone allows (v3); a drawn move that rises higher than that room plays its low variant
		// when the sheet has one (11-27: Stone kept the v3 size), else the figure shrinks to fit it
		const sRig = Math.max(0, Math.min(props.maxHeight / top, (band * BAND_FILL) / reach, room / top));
		const variants: Partial<Record<DrawnMove, CastBigVariant>> = {};
		let ceilingTop = top;
		for (const d of sheets) {
			const high = drawnExtents(d.move, d.frames, drawnSequence(d.sheet, d.frames.length, 'high')).top;
			// a drawing at most TOP_SLACK over the rig's own top rises into the margin kept under the ceiling (portrait:
			// 1.2 % of the screen, ~3 % of the figure; free games: HUD_GAP) and does not shrink the figure (12-09: the
			// rival's new uppercut is 1.6 % over her head)
			const over = high > top * TOP_SLACK;
			const useLow = over && high * sRig > room + 0.5 && !!d.sheet.low;
			variants[d.move] = useLow ? 'low' : 'high';
			// a low variant is drawn to stay at the rig's own height (as 11-27: its drawings do not count)
			ceilingTop = Math.max(ceilingTop, useLow || !over ? top : high);
		}
		// 12-26: the rig's own big moves, the same rule: under a ceiling the one that would rise past it plays its low clip
		if (loadedReach)
			for (const move of ['big', 'win', 'trigger'] as const) {
				const { high: name, low } = SPINE_MOVES[move];
				const high = loadedReach[name]?.top ?? 0;
				const over = high > top * TOP_SLACK;
				const useLow = over && high * sRig > room + 0.5 && !!low;
				variants[move] = useLow ? 'low' : 'high';
				ceilingTop = Math.max(ceilingTop, useLow || !over ? top : high);
			}
		drawnVariant = variants;
		sizeNote = { sRig: +sRig.toFixed(4), room: Number.isFinite(room) ? Math.round(room) : null, top: Math.round(top), ceilingTop: Math.round(ceilingTop) };
		const s = Math.max(0, Math.min(props.maxHeight / top, (band * BAND_FILL) / reach, room / ceilingTop));
		sizeNote = { ...sizeNote, s: +s.toFixed(4) };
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
