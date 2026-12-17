<script lang="ts">
	/**
	 * One cast figure standing in the band beside the board: the ace hitter in the
	 * main game, the final-rival captain in the free games (Tan Lines). Spine 4.3
	 * rigs from spine-motion-kit (stand34 robe template, flask motion set) run on
	 * the vendored 4.3 runtime (game/castSpine43.ts); nothing is baked.
	 *
	 * Cues (stateGame.castReaction, SPEC §4 / §2.3–2.4) → clips:
	 *   transIn    trans_in → trans_loop (free games: second set half the time)
	 *   transOut   trans_out; its `cast_release` event (0.2 s) empties the
	 *              figure's place, as in the reference
	 *   transBack  fades back in on trans_back → idle
	 *   win01…03   win_01 / win_02 / win_025 / win_03 → idle (a figure without the
	 *              clip plays the nearest act it has)
	 * A clip that is hand-drawn (castDrawn.ts, SPEC §3 method A, as in Fishnet
	 * Fatale) shows its drawings over the hidden rig on its own clock, then hands
	 * back to the rig's idle from its first frame (the last drawing is the rig's
	 * rest, so the swap is the same picture). A cue with neither a drawn clip nor
	 * a rig clip leaves the idle running. Without trans_out the figure still
	 * leaves at REF_TIMING.transOutDissolve, where `cast_release` would fire.
	 */
	import { AlphaFilter, Graphics, Sprite, Texture } from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { featureScaled, featureTimeScale } from '../game/timeScale';
	import { REF_TIMING } from '../game/refTiming';

	import { getContext } from '../game/context';
	import { CastSpine43 } from '../game/castSpine43';
	import { CAST_PREFIX, loadCast, type CastMeasure, type CastWho } from '../game/castRig43';
	import { castDrawn, drawnAt, drawnLength, type DrawnClip, type DrawnFrame } from '../game/castDrawn';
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
	};
	const props: Props = $props();
	const app = getContextApp();
	const context = getContext();
	const std = $derived(context.stateLayoutDerived.mainLayoutStandard());

	const BOARD_GAP = 40; // standard px kept clear between the housing and anything the figure does
	const SCREEN_GAP = 12;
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
	let measure = $state<CastMeasure | null>(null);
	let clips = new Set<string>();
	let targetAlpha = 1;
	let secondSet = false;
	/** performance.now() at which the figure leaves when the rig has no trans_out to fire `cast_release` */
	let releaseAt: number | null = null;
	const drawn = $derived(castDrawn(props.who));
	/** the hand-drawn clip on show (its clock runs in seconds of feature time) and what follows it */
	let drawnPlay: { clip: DrawnClip; t: number; then: string[]; fadeIn: boolean } | null = null;
	/** the act's last drawing fading out over the rig it handed back to */
	let drawnTail: { frame: DrawnFrame; t: number } | null = null;
	/** seconds the drawing takes to fade in over the rig and out again: the idle is at any phase when an act starts
	 * and restarts at its first frame when it ends, a few px off the rest picture (the ponytail tip up to 28 rig px) */
	const CROSSFADE_S = 0.08;
	let drawnSprite: Sprite | null = null;

	$effect(() => {
		const who = props.who;
		const texture = textures;
		const pixi = app.stateApp.pixiApplication;
		if (!texture || !pixi) return;
		let disposed = false;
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
			let opacity = 1;
			if (drawnPlay) {
				const before = drawnPlay.t;
				drawnPlay.t += dt * featureTimeScale();
				for (const ev of drawnPlay.clip.events ?? []) {
					if (ev.t >= before && ev.t < drawnPlay.t && ev.name === 'cast_release') targetAlpha = 0;
				}
				if (!drawnPlay.clip.loop && drawnPlay.t >= drawnLength(drawnPlay.clip)) {
					const [next, ...rest] = drawnPlay.then;
					const last = drawnPlay.clip.frames[drawnPlay.clip.frames.length - 1];
					drawnPlay = null;
					if (next) start(next, rest, false, true);
					if (!drawnPlay) drawnTail = { frame: last, t: 0 };
				}
				if (drawnPlay) {
					frame = drawnAt(drawnPlay.clip, drawnPlay.t);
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
			if (frame && texture) {
				if (sprite.texture !== texture) sprite.texture = texture;
				sprite.anchor.set(frame.ax, frame.ay);
				sprite.scale.set(view.scale.x * frame.scale);
				sprite.position.copyFrom(view.position);
			}
			const drawing = !!(frame && texture);
			// the rig shows under a drawing that is still fading in or out
			const covered = drawing && opacity >= 1;
			// The figure is ~22 overlapping layers: fading the container's own alpha lets the hidden ones
			// (legs behind the robe, the sleeve behind the chest) show through. It is flattened first and the
			// whole picture is faded as one (AlphaFilter), only while it is neither fully shown nor fully hidden.
			if (shown !== targetAlpha) {
				const step = dt / (targetAlpha < shown ? FADE_OUT_S : FADE_IN_S);
				shown = targetAlpha < shown ? Math.max(targetAlpha, shown - step) : Math.min(targetAlpha, shown + step);
			}
			if (shadow) shadow.alpha = shown;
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
			drawnSprite = new Sprite(Texture.EMPTY);
			drawnSprite.label = `wa-cast-drawn-${who}`;
			drawnSprite.visible = false;
			pixi.stage.addChildAt(shadow, at);
			pixi.stage.addChildAt(mounted.view, at + 1);
			pixi.stage.addChildAt(drawnSprite, at + 2);
			pixi.ticker.add(tick);
			clips = loaded.clips;
			measure = loaded.measure;
			targetAlpha = 1;
			figure = mounted;
		});
		return () => {
			disposed = true;
			pixi.ticker.remove(tick);
			mounted?.destroy();
			shadow?.destroy();
			shadow = null;
			drawnSprite?.destroy();
			drawnSprite = null;
			drawnPlay = null;
			drawnTail = null;
			figure = null;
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
			drawnPlay = { clip, t: 0, then, fadeIn: !fromDrawing && !drawnPlay && !snap };
			drawnTail = null;
			return;
		}
		drawnPlay = null;
		// the rig queues only its own clips (a drawn clip cannot follow a rig clip; none does)
		const queue = then.filter((n) => clips.has(n));
		const loops = queue.length === 0 && (name === 'idle' || name.startsWith('trans_loop'));
		figure.play(name, queue, loops, snap || name === 'idle');
	}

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
			case 'transBack':
				releaseAt = null;
				targetAlpha = 1;
				if (has('trans_back')) start('trans_back', ['idle'], true);
				break;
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
				if (clip) start(clip, ['idle']);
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
		const feet = Math.min(top + measure.height * natural, floor);
		// and the highest thing it ever reaches for (the raised flask, the hop) stays under the corner logo:
		// on wide, short windows the figure gives way rather than the logo
		const fitsUnderLogo = feet >= floor - 1 ? (floor - top) / measure.top : Infinity;
		const s = Math.max(0, Math.min(natural, band / reach, fitsUnderLogo));
		figure.view.scale.set(s);
		figure.view.x = leftLimit + measure.left * s + (band - reach * s) / 2;
		figure.view.y = feet;
		if (shadow) {
			// only where the whole figure stands in view (portrait shows it waist-up behind the housing)
			shadow.visible = figure.view.y >= floor - 1;
			shadow.position.set(figure.view.x, figure.view.y + 4 * s);
			shadow.scale.set(2.5 * s, 0.2 * s);
		}
	});
</script>
