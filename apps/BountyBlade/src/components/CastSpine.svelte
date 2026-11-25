<script lang="ts">
	/**
	 * One side character as a spine-motion-kit Spine 4.3 rig (game/castSpine43.ts,
	 * the vendored 4.3 runtime), standing in the band right of the board and
	 * facing it. Ported from a sibling app's working cast player.
	 *
	 * Facing: both rigs are drawn looking toward the viewer's RIGHT; they stand
	 * right of the board, so the game MIRRORS both (scale.x negative). The rig's
	 * +x reach is therefore the reach toward the board (CastMeasure.toward).
	 *
	 * Cues (stateGame.castReaction, fired by the book handlers and the tease /
	 * entry presentation; no timing of the round lives here) → clips:
	 *   enter     enter → idle; waits while the MG <-> FG cover is up
	 *             (stateGame.sceneCovered) and fades the figure in with it
	 *   watch     watch → watch_loop (held); no-op while already watching
	 *   watchEnd  watch_end → idle (only from watch / watch_loop)
	 *   winSmall  win_small → idle
	 *   winBig    the hand-drawn big reaction (game/castBigTimeline.ts) instead of
	 *             the rig's win_big: the rig first settles on idle (through
	 *             watch_end when watching, else a 0.16 s mix into idle t = 0),
	 *             then its drawings are hidden and the sequence plays in the rig's
	 *             own mirrored view, drawing 0 = the rig's rest drawing; after the
	 *             last drawing the rig shows again at idle t = 0 with no mix. During
	 *             it `watch` waits until it ends, another `winBig` restarts it,
	 *             `winSmall` is dropped, `enter` / `idle` cancel it. Its code
	 *             effects (ronin: a flash hiding the draw, a crescent from the
	 *             scabbard up to the raised sword, a sparkle on the tip at the
	 *             salute; kunoichi: a kunai thrown toward the board that vanishes
	 *             with a glint at the band's inner edge) are drawn in the same view
	 *             and kept inside the band.
	 *             (A sheet that failed to load falls back to the rig's win_big.)
	 * A cue that arrives while another reaction plays replaces it with the rig's
	 * default 0.16 s mix, except that watching always leaves through watch_end.
	 * A clip a rig does not have is replaced by the nearest one it has.
	 * Clips always play at their own speed (turbo too); nothing waits for them.
	 */
	import { onDestroy } from 'svelte';
	import { AlphaFilter, Container, FillGradient, Graphics, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { CastSpine43 } from '../game/castSpine43';
	import { CAST_PREFIX, loadCast, type CastMeasure, type CastWho } from '../game/castRig43';
	import { stateGame, type CastCue } from '../game/stateGame.svelte';
	import {
		CAST_BIG_FIT,
		CAST_BIG_FPS,
		CAST_BIG_PLACE,
		CAST_BIG_UNITS_PER_PX,
		castBigDrawingAt,
		castBigFrameOf,
		castBigFx,
		castBigHolds,
		type CastBigFx,
		type CastBigKunai,
		type CastBigDraw,
	} from '../game/castBigTimeline';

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
		/** false in portrait, in a narrow band, or while a splash stands it down */
		visible: boolean;
	};
	const props: Props = $props();
	const app = getContextApp();

	/** the figure (over all its clips) fills at most this share of the band's width */
	const BAND_FILL = 0.94;
	const FADE_OUT_S = 0.12;
	const FADE_IN_S = 0.35;
	/** a figure that got no `enter` (a path with no entry beat) shows itself on idle after this long */
	const NO_ENTER_FALLBACK_S = 2.5;
	const SHADOW = { color: 0x1b1a1f, alpha: 0.22 };

	// Everything lives in one holder in this component's parent (a MainContainer
	// drawn before the board's housing), so the figure is in main-layout units.
	const holder = new Container({ label: 'bb-cast' });
	getContextParent().addToParent(holder);

	const textures = $derived.by(() => {
		const assets = app.stateApp.loadedAssets as Record<string, unknown> | undefined;
		if (!assets?.[`${CAST_PREFIX[props.who]}torso`]) return null;
		return (name: string) => assets[name] as Texture | undefined;
	});

	let figure = $state<CastSpine43 | null>(null);
	let measure = $state<CastMeasure | null>(null);
	let shadow: Graphics | null = null;
	let clip: Graphics | null = null;
	let clips = new Set<string>();
	/** set once the figure has made its entrance (or the fallback let it appear) */
	let entered = $state(false);
	/** an `enter` that arrived while the scene was covered */
	let enterPending = $state(false);
	/**
	 * true from an `enter` until the figure first stands inside its measured
	 * reach: a rig whose entrance travels in from the board side (the ronin's
	 * does) stays hidden until it has cleared the board, then fades in
	 */
	let enterGate = false;
	const targetAlpha = $derived(props.visible && entered ? 1 : 0);

	// ── the hand-drawn big reaction (game/castBigTimeline.ts) ──────────────────
	const BIG_SHEET: Record<CastWho, string> = { ronin: 'bbCastBigRonin', kunoichi: 'bbCastBigKunoichi' };
	type BigRun = { t: number; frames: Texture[]; holds: readonly number[]; fx: CastBigFx | null };
	/** the sequence playing, or null */
	let big: BigRun | null = null;
	/** a winBig waiting for the rig to settle on idle */
	let bigPending = false;
	/** a watch that arrived during the sequence: played when it ends */
	let bigThen: 'watch' | null = null;
	/** QA (dev only): the sequence clock is held */
	let bigFrozen = false;
	let bigSprite: Sprite | null = null;
	let bigFx: Graphics | null = null;
	let kunai: Sprite | null = null;
	const bigFrames = () => {
		const frames = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[BIG_SHEET[props.who]];
		return Array.isArray(frames) && frames.length > 0 ? (frames as Texture[]) : null;
	};
	/** drawing atlas px (x toward the board, y up) -> the rig view's local units (y down) */
	const bigPoint = (x: number, y: number): [number, number] => {
		const fit = CAST_BIG_FIT[props.who];
		const k = CAST_BIG_UNITS_PER_PX[props.who] * fit.scale;
		return [fit.dx + x * k, -(fit.dy + y * k)];
	};
	const bigUnits = (px: number) => px * CAST_BIG_UNITS_PER_PX[props.who] * CAST_BIG_FIT[props.who].scale;
	/** the drawings' reach in skeleton units (y up), from the frames' boxes and anchors */
	const bigExtents = (frames: Texture[]) => {
		const fit = CAST_BIG_FIT[props.who];
		let toward = 0;
		let away = 0;
		let top = 0;
		for (const frame of frames) {
			const anchor = frame.defaultAnchor ?? { x: 0.5, y: 1 };
			toward = Math.max(toward, fit.dx + bigUnits(frame.frame.width * (1 - anchor.x)));
			away = Math.max(away, -fit.dx + bigUnits(frame.frame.width * anchor.x));
			top = Math.max(top, fit.dy + bigUnits(frame.frame.height * anchor.y));
		}
		return { toward, away, top };
	};

	const startBig = () => {
		const frames = bigFrames();
		if (!figure || !bigSprite || !frames) return;
		bigPending = false;
		big = { t: 0, frames, holds: castBigHolds(props.who, frames.length), fx: castBigFx(props.who, frames.length) };
		// the rig waits hidden at idle t = 0 (no blink before 2.6 s) and comes back on it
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
		bigFx?.clear();
		if (kunai) kunai.visible = false;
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
			// drawing 0 gets its whole hold
			startBig();
			return;
		}
		if (!big) return;
		if (!bigFrozen) big.t += dt;
		poseBig();
	};
	const poseBig = () => {
		if (!big || !bigSprite) return;
		const frame = Math.floor(big.t * CAST_BIG_FPS + 1e-6);
		const index = castBigDrawingAt(big.holds, frame);
		if (index >= big.frames.length) {
			stopBig(true);
			return;
		}
		const texture = big.frames[index];
		bigSprite.texture = texture;
		bigSprite.anchor.copyFrom(texture.defaultAnchor ?? { x: 0.5, y: 1 });
		const [x, y] = bigPoint(0, 0);
		bigSprite.position.set(x, y);
		bigSprite.scale.set(bigUnits(1));
		drawBigFx(frame, index);
	};

	/**
	 * rig-view x (toward the board) of the band's inner edge at rig-view height
	 * `y` (y down): where the figure's own mask cuts it — the frame's ink edge
	 * beside the frame, the band's edge below it (the bar may reach further right).
	 * No effect reaches past it; `bandOnly` = the band's own edge (props.left) at any height.
	 */
	const bandEdgeX = (y: number, bandOnly = false) => {
		if (!figure) return Infinity;
		const s = Math.abs(figure.view.scale.y) || 1;
		const screenY = figure.view.y + y * s;
		const edge = screenY < props.inkBottom && !bandOnly ? Math.min(props.inkRight, props.left) : props.left;
		return (figure.view.x - edge) / s;
	};
	/** layout px kept clear of that edge */
	const EDGE_CLEAR_PX = 4;
	/** rig-view x of the band's outer (screen) edge */
	const bandOuterX = () => {
		if (!figure) return -Infinity;
		const s = Math.abs(figure.view.scale.y) || 1;
		return (figure.view.x - props.right) / s;
	};
	const drawBigFx = (frame: number, index: number) => {
		bigFx?.clear();
		if (kunai) kunai.visible = false;
		if (!big?.fx || !bigFx) return;
		if (big.fx.kind === 'draw') drawDraw(big.fx, frame, index);
		else drawKunai(big.fx, frame);
	};

	/** white bloom for the ronin's draw flash: solid in the middle (it hides the draw), gone at the rim */
	const flashFill = new FillGradient({
		type: 'radial',
		center: { x: 0.5, y: 0.5 },
		innerRadius: 0,
		outerCenter: { x: 0.5, y: 0.5 },
		outerRadius: 0.5,
		colorStops: [
			{ offset: 0, color: 'rgba(255,255,255,1)' },
			{ offset: 0.45, color: 'rgba(255,255,255,0.95)' },
			{ offset: 0.75, color: 'rgba(255,255,255,0.55)' },
			{ offset: 1, color: 'rgba(255,255,255,0)' },
		],
		textureSpace: 'local',
	});
	onDestroy(() => flashFill.destroy());

	/** Catmull-Rom through `points`, `per` samples per span */
	const smoothPath = (points: readonly (readonly [number, number])[], per: number) => {
		const out: [number, number][] = [];
		for (let i = 0; i < points.length - 1; i++) {
			const p0 = points[Math.max(0, i - 1)];
			const p1 = points[i];
			const p2 = points[i + 1];
			const p3 = points[Math.min(points.length - 1, i + 2)];
			for (let k = 0; k < per; k++) {
				const t = k / per;
				const t2 = t * t;
				const t3 = t2 * t;
				const at = (a: number, b: number, c: number, d: number) => 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3);
				out.push([at(p0[0], p1[0], p2[0], p3[0]), at(p0[1], p1[1], p2[1], p3[1])]);
			}
		}
		out.push([points[points.length - 1][0], points[points.length - 1][1]]);
		return out;
	};

	/** a four-point sparkle (and a thinner diagonal cross) at view point (x, y) */
	const sparkle = (g: Graphics, x: number, y: number, r: number, spin: number, alpha: number) => {
		const star = (radius: number, thin: number, turn: number) => {
			const points: number[] = [];
			for (let i = 0; i < 8; i++) {
				const a = turn + (i * Math.PI) / 4;
				const rr = i % 2 === 0 ? radius : radius * thin;
				points.push(x + Math.cos(a) * rr, y + Math.sin(a) * rr);
			}
			return points;
		};
		g.poly(star(r * 0.55, 0.18, spin + Math.PI / 4)).fill({ color: 0xffffff, alpha: alpha * 0.7 });
		g.poly(star(r, 0.16, spin)).fill({ color: 0xffffff, alpha });
		g.circle(x, y, r * 0.22).fill({ color: 0xfff6d8, alpha });
	};

	/**
	 * ronin: the draw as one lightning stroke. A white flash on the scabbard
	 * mouth hides the two draw drawings; a steel-white crescent follows the blade
	 * tip from the scabbard mouth up to the raised sword (growing with the
	 * drawings, fading from `fadeFrom`); a sparkle on the tip when the salute lands.
	 */
	const drawDraw = (fx: CastBigDraw, frame: number, index: number) => {
		if (!bigFx) return;
		const holds = big!.holds;
		const grown = fx.grow[index] ?? (index > Math.max(...Object.keys(fx.grow).map(Number)) ? 1 : 0);
		const fade = 1 - Math.max(0, frame - castBigFrameOf(holds, fx.fadeFrom)) / fx.fadeFrames;
		if (grown > 0 && fade > 0) {
			const path = smoothPath(fx.path, 12);
			const n = Math.max(2, Math.round((path.length - 1) * grown) + 1);
			const [px, py] = fx.pivot;
			const outer: [number, number][] = [];
			const inner: [number, number][] = [];
			for (let i = 0; i < n; i++) {
				const [x, y] = path[i];
				const a = path[Math.max(0, i - 1)];
				const b = path[Math.min(path.length - 1, i + 1)];
				let nx = -(b[1] - a[1]);
				let ny = b[0] - a[0];
				const len = Math.hypot(nx, ny) || 1;
				nx /= len;
				ny /= len;
				// the body of the crescent trails on the swing's outer side, so the
				// blade itself (inside the path) stays readable
				if (nx * (px - x) + ny * (py - y) > 0) {
					nx = -nx;
					ny = -ny;
				}
				const u = i / Math.max(1, n - 1);
				// sharp at the scabbard and at the head, widest a little ahead of the middle
				const w = fx.width * Math.pow(Math.sin(Math.PI * Math.pow(u, 0.75)), 0.85);
				outer.push(bigPoint(x, y));
				inner.push(bigPoint(x + nx * w, y + ny * w));
			}
			bigFx.poly([...outer, ...inner.reverse()].flat()).fill({ color: 0xdfe8f5, alpha: 0.85 * fade });
			// bright edge along the tip's own path, from a third of the way up
			const edge = outer.slice(Math.floor(n * 0.3));
			if (edge.length > 1) {
				bigFx.moveTo(edge[0][0], edge[0][1]);
				for (const [x, y] of edge.slice(1)) bigFx.lineTo(x, y);
				bigFx.stroke({ width: bigUnits(2.5), color: 0xffffff, alpha: fade, cap: 'round', join: 'round' });
			}
		}
		const flashAt = castBigFrameOf(holds, fx.flash.drawing);
		if (frame >= flashAt && frame < flashAt + fx.flash.frames) {
			const [cx, cy] = bigPoint(...fx.flash.centre);
			// never past the band (either edge); a little dimmer on its last frame
			const rx = Math.min(bigUnits(fx.flash.rx), bandEdgeX(cy, true) - cx, cx - bandOuterX());
			const ry = bigUnits(fx.flash.ry);
			if (rx > 0) bigFx.ellipse(cx, cy, rx, ry).fill({ fill: flashFill, alpha: frame === flashAt + fx.flash.frames - 1 ? 0.6 : 1 });
		}
		const glintAt = castBigFrameOf(holds, fx.glint.drawing);
		const g = frame - glintAt;
		if (g >= 0 && g < fx.glint.frames) {
			const q = (g + 1) / fx.glint.frames;
			const r = bigUnits(fx.glint.radius) * (q < 0.3 ? q / 0.3 : 1 - (q - 0.3) / 0.7);
			const [x, y] = bigPoint(...fx.glint.at);
			sparkle(bigFx, x, y, r, q * 0.6, 1);
		}
	};

	/**
	 * kunoichi: on the release drawing a kunai leaves the open hand toward the
	 * board, short and fast, and vanishes with a glint at the band's inner edge
	 */
	const drawKunai = (fx: CastBigKunai, frame: number) => {
		if (!bigFx || !kunai || !figure) return;
		const k = frame - castBigFrameOf(big!.holds, fx.release);
		if (k < 0) return;
		const [hx, hy] = bigPoint(...fx.hand);
		const length = bigUnits(fx.length);
		const glint = bigUnits(fx.glintRadius);
		// the tip starts ahead of the hand (ring in the palm) and stops one glint inside the band
		const startX = hx + length * 0.3;
		const s = Math.abs(figure.view.scale.y) || 1;
		const endX = bandEdgeX(hy + bigUnits(fx.drop)) - glint - EDGE_CLEAR_PX / s;
		const drop = bigUnits(fx.drop);
		// too little room to read as a throw (the hand is already at the edge): no
		// hovering kunai, only the glint where it leaves the band
		const room = endX - startX;
		const flies = room >= length * 0.6;
		if (k < fx.flightFrames && flies) {
			const p = 1 - Math.pow(1 - (k + 1) / fx.flightFrames, 1.4);
			const x = startX + room * p;
			const y = hy + drop * p;
			kunai.visible = true;
			kunai.position.set(x, y);
			// flies level with a slight drop (a short room must not tip it up on end)
			kunai.rotation = Math.atan2(drop, Math.max(room, length * 2));
			const trail = Math.max(startX, x - room * 0.45);
			bigFx.moveTo(trail, hy + drop * ((trail - startX) / room)).lineTo(x - length * 0.9, y).stroke({ width: 3 / s, color: 0xffffff, alpha: 0.55 });
			return;
		}
		const q = (k - (flies ? fx.flightFrames : 0)) / fx.glintFrames;
		if (q < 0 || q >= 1) return;
		const r = glint * (q < 0.3 ? q / 0.3 : 1 - (q - 0.3) / 0.7);
		const gx = endX;
		const gy = hy + drop;
		const star: number[] = [];
		for (let i = 0; i < 8; i++) {
			const a = (i * Math.PI) / 4;
			const rr = i % 2 === 0 ? r : r * 0.22;
			star.push(gx + Math.cos(a) * rr, gy + Math.sin(a) * rr);
		}
		bigFx.poly(star).fill({ color: 0xffffff, alpha: 0.95 });
		bigFx.circle(gx, gy, r * 0.3).fill({ color: 0xfff6d8, alpha: 0.9 });
	};

	$effect(() => {
		const who = props.who;
		const texture = textures;
		const pixi = app.stateApp.pixiApplication;
		if (!texture || !pixi) return;
		let disposed = false;
		let mounted: CastSpine43 | null = null;
		let last = performance.now();
		let loadedAt = 0;
		let shown = 0;
		let filtered = false;
		const fade = new AlphaFilter({ alpha: 1 });
		const fadeFilters = [fade];
		const tick = () => {
			if (!mounted) return;
			const now = performance.now();
			const dt = Math.min(0.1, (now - last) / 1000);
			last = now;
			if (!entered && !enterPending && !stateGame.sceneCovered && (now - loadedAt) / 1000 > NO_ENTER_FALLBACK_S) entered = true;
			stepBig(dt);
			mounted.update(now);
			const view = mounted.view;
			// The figure is ~25 overlapping layers: fading the container's own alpha
			// would let the hidden ones (the far leg behind the hakama, the far sleeve
			// behind the chest) show through. It is flattened and the whole picture
			// faded as one (AlphaFilter), only while it is neither fully shown nor hidden.
			if (enterGate && measure && mounted.reachX() <= measure.toward * 1.02) enterGate = false;
			const goal = enterGate ? 0 : targetAlpha;
			if (shown !== goal) {
				const step = dt / (goal < shown ? FADE_OUT_S : FADE_IN_S);
				shown = goal < shown ? Math.max(goal, shown - step) : Math.min(goal, shown + step);
			}
			if (shadow) {
				shadow.alpha = shown;
				shadow.visible = shown > 0;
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
		void loadCast(who).then((loaded) => {
			if (disposed) return;
			mounted = new CastSpine43(loaded.rig, loaded.data, texture, `bb-cast-${who}`);
			shadow = new Graphics().ellipse(0, 0, 100, 100).fill(SHADOW);
			shadow.label = `bb-cast-shadow-${who}`;
			shadow.visible = false;
			// `enter` travels in from off its spot (the ronin from the board side): he
			// steps out from behind the frame (cut at its ink edge beside the frame,
			// at the band's edge below it, where the bar may reach further right)
			clip = new Graphics();
			clip.label = `bb-cast-clip-${who}`;
			mounted.view.visible = false;
			mounted.view.mask = clip;
			// the big reaction's drawings and effects live in the rig's own mirrored view:
			// flipped, faded, masked and hidden exactly like the rig
			bigSprite = new Sprite(Texture.EMPTY);
			bigSprite.label = `bb-cast-big-${who}`;
			bigSprite.visible = false;
			bigFx = new Graphics();
			bigFx.label = `bb-cast-big-fx-${who}`;
			kunai = new Sprite((app.stateApp.loadedAssets as Record<string, Texture | undefined> | undefined)?.bbKunaiSide ?? Texture.EMPTY);
			kunai.label = `bb-cast-big-kunai-${who}`;
			// the tip on the position; length matched to the kunai drawn in her hand
			kunai.anchor.set(0.99, 0.5);
			const kunaiFx = castBigFx('kunoichi', 14);
			if (kunaiFx?.kind === 'kunai') kunai.scale.set(bigUnits(kunaiFx.length) / Math.max(1, kunai.texture.width));
			kunai.visible = false;
			mounted.view.addChild(bigSprite, bigFx, kunai);
			holder.addChild(shadow, clip, mounted.view);
			pixi.ticker.add(tick);
			clips = loaded.clips;
			measure = loaded.measure;
			loadedAt = performance.now();
			figure = mounted;
			// QA (dev only): the live figure, its measured extents and band
			if (import.meta.env.DEV) {
				(window as unknown as { __BB_CAST__: unknown }).__BB_CAST__ = {
					who,
					figure: mounted,
					measure: loaded.measure,
					clips: [...loaded.clips],
					band: () => ({ left: props.left, right: props.right, foot: props.foot, topLimit: props.topLimit, visible: props.visible }),
					state: () => ({ entered, enterPending, shown, current: mounted?.current() ?? null }),
					big: () => {
						const frames = bigFrames();
						const frame = big ? Math.floor(big.t * CAST_BIG_FPS + 1e-6) : null;
						return {
							active: !!big,
							pending: bigPending,
							then: bigThen,
							frozen: bigFrozen,
							frame,
							drawing: big && frame !== null ? castBigDrawingAt(big.holds, frame) : null,
							drawings: frames?.length ?? 0,
							holds: frames ? castBigHolds(who, frames.length) : null,
							kunai: kunai?.visible ? kunai.getBounds() : null,
						};
					},
					bigExtents: () => {
						const frames = bigFrames();
						return frames ? bigExtents(frames) : null;
					},
					/** QA: place the figure with (true) or without (false) the big reaction's extents */
					fitBig: (on: boolean | null) => {
						fitOverride = on;
					},
					/** hold the sequence on `frame` (started if it is not playing); null lets it run again */
					bigAt: (frame: number | null) => {
						if (frame === null) {
							bigFrozen = false;
							return;
						}
						if (!big) startBig();
						if (!big) return;
						bigFrozen = true;
						big.t = (frame + 0.5) / CAST_BIG_FPS;
						poseBig();
					},
				};
			}
		});
		return () => {
			disposed = true;
			pixi.ticker.remove(tick);
			if (mounted) mounted.view.mask = null;
			big = null;
			bigPending = false;
			bigThen = null;
			bigSprite = null;
			bigFx = null;
			kunai = null;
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

	/** winBig with the hand-drawn sheet: settle the rig on idle first, then swap (stepBig) */
	const requestBig = () => {
		if (!figure) return;
		if (big) {
			// another big win restarts it
			big.t = 0;
			poseBig();
			return;
		}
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
				if (stateGame.sceneCovered) enterPending = true;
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
		if (figure && enterPending && !stateGame.sceneCovered) startEnter();
	});

	// ── placement ───────────────────────────────────────────────────────────
	/**
	 * Whether the big reaction's drawings count in the placement extents
	 * (CAST_BIG_PLACE per figure; QA can override it in dev to show both)
	 */
	let fitOverride = $state<boolean | null>(null);
	// The figure keeps the band's limits over ALL its clips (measured from the rig,
	// game/castRig43.ts): never wider than BAND_FILL of the band, never taller than
	// maxHeight, nothing above topLimit; feet on the floor line, centred in the band.
	$effect(() => {
		if (!figure || !measure) return;
		const fitBig = fitOverride ?? CAST_BIG_PLACE[props.who] === 'fit';
		const frames = fitBig ? bigFrames() : null;
		const extra = frames ? bigExtents(frames) : null;
		const toward = Math.max(measure.toward, extra?.toward ?? 0);
		const away = Math.max(measure.away, extra?.away ?? 0);
		const top = Math.max(measure.top, extra?.top ?? 0);
		const band = Math.max(0, props.right - props.left);
		const reach = toward + away;
		const underHud = props.topLimit > 0 ? (props.foot - props.topLimit) / top : Infinity;
		const s = Math.max(0, Math.min(props.maxHeight / top, (band * BAND_FILL) / reach, underHud));
		// mirrored: the toward-board reach is on the screen's left of the feet
		figure.view.scale.set(-s, s);
		figure.view.x = props.left + (band - reach * s) / 2 + toward * s;
		figure.view.y = props.foot;
		if (shadow) {
			shadow.position.set(figure.view.x, props.foot + 4 * s);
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
