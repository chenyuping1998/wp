<script lang="ts">
	// idle acts start on a beat of the BGM (2026-11-24)
	import { musicClock } from '../game/musicClock';
	import { waveBoard } from '../game/boardWave.svelte';
	/**
	 * One cast figure standing in the band beside the board (2026-11-10): the old
	 * alchemist in the main game, the homunculus in the free games. Spine 4.3
	 * rigs from spine-motion-kit (stand34 robe template, flask motion set) run on
	 * the vendored 4.3 runtime (game/castSpine43.ts); nothing is baked.
	 *
	 * Cues (stateGame.castReaction, SPEC §4 / §2.3–2.4) → clips:
	 *   transIn    trans_in → trans_loop (free games: second set half the time)
	 *   transOut   trans_out; its `cast_release` event (0.2 s) empties the
	 *              figure's place, as in the reference
	 *   transBack  fades back in on trans_back → idle
	 *   win01…03   win_01 / win_02 / win_025 / win_03 → idle (a rig without the
	 *              clip plays the nearest it has)
	 */
	import { AlphaFilter, Graphics, type Texture } from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { featureTimeScale } from '../game/timeScale';
	import { REF_TIMING } from '../game/refTiming';
	import { reelLand } from '../game/reelLand.svelte';

	import { getContext } from '../game/context';
	import { CastSpine43 } from '../game/castSpine43';
	import { CastActFx } from '../game/castActFx';
	import { castLamp } from '../game/castLamp';
	import { barFootprint } from '../game/barFootprint.svelte';
	import { scenePlateLayout, SCENE_FLOOR } from '../game/sceneFloor';
	import symbolManifest from '../game/artBriefSymbols.json';
	import { CAST_PREFIX, loadCast, type CastMeasure, type CastWho } from '../game/castRig43';
	import { stateGame, type CastCue } from '../game/stateGame.svelte';
	import { uiTheme } from 'components-ui-pixi';
 import {castLogoObstacle} from '../game/castLogoObstacle.svelte';

	type Props = {
		who: CastWho;
		/** top of the figure's art box, standard-box y */
		topY: number;
		/** standard-box height of the figure's art box (the ink is 0.82 of it) */
		height: number;
		/** the board ink edge on the figure's side, standard-box x */
		innerEdge: number;
		/** 11-27 (user: the free-game figure the same size as the main game's): the edge the SIZE is taken
		 *  from, when it differs from where the figure would rather stand (the free games' ladder) */
		sizeEdge?: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const context = getContext();
	const std = $derived(context.stateLayoutDerived.mainLayoutStandard());

	// 11-28: every figure stays on through its cast now (Spray Monkey first, at the user's word; the others the same day)
	const KEEP_ON_CAST = true;
	const BOARD_GAP = 40; // standard px kept clear between the housing and anything the figure does
	const SCREEN_GAP = 12;
	// The spin dial stands this far (standard px) above the bar's nominal top. The soles rest just above it,
	// so no control covers the figure at any landscape size (acceptance 2026-11-11: on the bar's edge the dial
	// hid the whole front boot). A soft contact shadow under the feet keeps the figure on the floor.
	const DIAL_RISE = 38;
	// 0.12 → 0.3 (11-23): the figure now dissolves INTO the swarm it just threw, so the snap of the prop stays readable
	const FADE_OUT_S = 0.3;
	const FADE_IN_S = 0.35;

	const textures = $derived.by(() => {
		const assets = app.stateApp.loadedAssets as Record<string, unknown> | undefined;
		if (!assets?.[`${CAST_PREFIX[props.who]}torso`]) return null;
		return (name: string) => assets[name] as Texture | undefined;
	});

	// Clips that run at real speed whatever the turbo (the idle loop and its variations).
	const RESTING_CLIPS = ['idle', 'idle_refined', 'idle_look', 'idle_shift', 'idle_prop'];
	// Quiet board: a variation every 3–6 s, drawn from a shuffled bag so the same
	// one never runs twice in a row; the signature is one draw in four.
	const quietGap = () => 3.5 + Math.random() * 2.5;
	// 12-25: when each gesture's accent falls (s into its clip, design/qa_cast/act_cast_v10.mjs)
	const ACCENT: Record<string, number> = { trans_in: 0.62, trans_in_02: 0.64, react_small: 0.36, win_01: 0.38, win_02: 0.4, win_025: 0.74, win_03: 0.4, cheer: 0.38, convert_yes: 0.37, tease: 0.56, signature: 1.98 };
	/** play it so that the accent falls on the half beat: the run-up is drawn out or hurried a little to meet it */
	const playOnBeat = (clip: string, then: string[]) => {
		if (!figure) return;
		const accent = ACCENT[clip];
		const beat = musicClock.beat();
		if (!accent || !beat || !musicClock.running()) return figure.play(clip, then);
		let shift = musicClock.untilNextAfter(accent, 0.5, 0);
		if (shift > 0.22 && shift - beat / 2 > -0.3 * accent) shift -= beat / 2;
		figure.playAccent(clip, then, accent, shift);
	};
	/** the stances of the conversion run on the music: a second of clip is a beat, held in step with it */
	const stancePace = (at: number, period: number) => {
		const pace = 1 / (musicClock.beat() ?? 60 / 84);
		const beats = musicClock.beats();
		if (beats === null || period <= 0) return pace;
		const off = ((((beats - at) % period) + 1.5 * period) % period) - period / 2;
		return pace * (1 + Math.max(-0.35, Math.min(0.5, off * 0.8)));
	};
	let idleBag: string[] = [];
	const nextIdleAct = (have: Set<string>) => {
		if (!idleBag.length) {
			idleBag = ['idle_look', 'idle_shift', 'idle_prop', 'signature'].filter((n) => have.has(n));
			for (let i = idleBag.length - 1; i > 0; i--) {
				const j = Math.floor(Math.random() * (i + 1));
				[idleBag[i], idleBag[j]] = [idleBag[j], idleBag[i]];
			}
		}
		return idleBag.shift() ?? null;
	};

	let figure = $state<CastSpine43 | null>(null);
	let shadow: Graphics | null = null;
	let measure = $state<CastMeasure | null>(null);
	let clips = new Set<string>();
	let targetAlpha = 1;
	let secondSet = false;

	$effect(() => {
		const who = props.who;
		const texture = textures;
		const pixi = app.stateApp.pixiApplication;
		if (!texture || !pixi) return;
		let disposed = false;
		let mounted: CastSpine43 | null = null;
		let actFx: CastActFx | null = null;
		let impulseSeen = 0;
		let watchAmount = 0;
		let settleAmount = 0;
		let last = performance.now();
		let shown = 1;
		let filtered = false;
        let quietSeconds=0;
		// 11-27: when the figure gestures at rest it conducts the board — the symbols give a little dance (boardWave)
		let conductAt=0;
        let nextQuiet=quietGap();
        const review=import.meta.env.DEV?new URLSearchParams(location.search):null;
        const frozen=review?.has('castTime')??false;
		const fade = new AlphaFilter({ alpha: 1 });
		const fadeFilters = [fade];
		const tick = () => {
			if (!mounted) return;
			const now = performance.now();
			const dt = Math.min(0.1, (now - last) / 1000);
			last = now;
			// the reference plays its cast videos at full length in turbo too (timeScale.ts)
			const clip = mounted.current() ?? '';
			const speed = frozen ? 0 : RESTING_CLIPS.includes(clip) ? 1 : featureTimeScale();
			const cue = stateGame.castCell;
			// 12-25: the stance used to be frozen (timeScale 0) while the cards were turned; it lives on now, on the beat
			const conducting = !frozen && (clip.startsWith('trans_released') || clip.startsWith('trans_out'));
			const track = mounted.state.getTrack(0);
			const stance = !frozen && (clip.startsWith('trans_released') || clip.startsWith('trans_loop'));
			mounted.state.timeScale = stance && track ? stancePace(track.trackTime, track.animation?.duration ?? 0) : speed;
			mounted.conductConversion(conducting ? cue : null, stateGame.castResult, now);
			// the board it watches, and its reactions to the reveal (castSpine43 lookAt / react)
			const focus = stateGame.castFocus;
			mounted.lookAt(focus ? mounted.view.toLocal(focus) : null);
			const resting = RESTING_CLIPS.includes(clip);
			const allowWatch = resting && !frozen && !stateGame.pendingTransfer && targetAlpha === 1 && !stateGame.featureSplashShow && !stateGame.winCelebrationShow;
			const landingAge = (now - reelLand.latest) / 1000;
			const landing = allowWatch && landingAge >= 0 && landingAge < 0.46
				? Math.sin(Math.PI * landingAge / 0.46) ** 2
				: 0;
			watchAmount += ((allowWatch && focus ? 1 : 0) - watchAmount) * (1 - Math.exp(-dt * (allowWatch ? 9 : 18)));
			settleAmount += (landing - settleAmount) * (1 - Math.exp(-dt * 22));
			mounted.watchReel(watchAmount, settleAmount, who === 'homunculus');
			const payoffWeight = !frozen && targetAlpha === 1 && !stateGame.pendingTransfer
				&& !stateGame.featureSplashShow && !stateGame.winCelebrationShow
				? resting ? 1 : clip === 'react_small' ? 0.65 : 0
				: 0;
			mounted.setPayoffWeight(payoffWeight);
			if (stateGame.castImpulse.seq !== impulseSeen) {
				impulseSeen = stateGame.castImpulse.seq;
				const kind = stateGame.castImpulse.kind;
				if (kind === 'payoff' ? payoffWeight > 0 : resting && !frozen) mounted.react(kind);
			}
			mounted.update(now);
			const lamp = mounted.pointOn('prop', 150);
			if (lamp) {
				const g = mounted.view.toGlobal(lamp);
				castLamp.x = g.x;
				castLamp.y = g.y;
				castLamp.at = now;
			}
			// the prop's light by phase (game/castActFx.ts)
			actFx?.update(dt * speed);
			if(conductAt&&performance.now()>=conductAt){conductAt=0;if(context.stateXstateDerived.isIdle()&&!stateGame.winCelebrationShow)waveBoard(0.45);}
            if(mounted.current()==='idle_refined' && context.stateXstateDerived.isIdle() && !stateGame.featureSplashShow && !stateGame.winCelebrationShow && targetAlpha===1){quietSeconds+=dt;if(quietSeconds>nextQuiet&&musicClock.untilNext(1,.05)===0){const pick=nextIdleAct(clips);if(pick)mounted.play(pick,['idle_refined']);if(pick==='signature'||pick==='idle_prop')conductAt=performance.now()+(pick==='signature'?650:500);quietSeconds=0;nextQuiet=quietGap();}}else{quietSeconds=0;}
			const view = mounted.view;
			// The figure is ~22 overlapping layers: fading the container's own alpha lets the hidden ones
			// (legs behind the robe, the sleeve behind the chest) show through. It is flattened first and the
			// whole picture is faded as one (AlphaFilter), only while it is neither fully shown nor fully hidden.
			if (shown !== targetAlpha) {
				const step = dt / (targetAlpha < shown ? FADE_OUT_S : FADE_IN_S);
				shown = targetAlpha < shown ? Math.max(targetAlpha, shown - step) : Math.min(targetAlpha, shown + step);
			}
			if (shadow) shadow.alpha = shown;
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
			mounted = new CastSpine43(loaded.rig, loaded.data, texture, `wa-cast-${who}`);
			const glow = texture('fxGlow');
			if (glow) actFx = new CastActFx(mounted, who, glow, symbolManifest.theme);
			mounted.onEvent = (name) => {
				if (name === 'cast_release') {
					// the swarm leaves from the prop's tip (~150 units along the prop bone)
					const m = mounted;
					const tip = m?.pointOn('prop', 150);
					if (m && tip) {
						const g = m.view.toGlobal(tip);
						stateGame.castRelease = { x: g.x, y: g.y, at: performance.now() };
					}
					// the swarm leaves the prop on the snap
					context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_cast_release' });
					// 11-28 (user: the figure vanishing at the cast looked odd): Spray Monkey's figure stays on and keeps
					// casting (trans_loop) while the conversion plays; the others still dissolve into their swarm
					if (!KEEP_ON_CAST) targetAlpha = 0;
				}
			};
			// behind the board's housing, above the room (same slot the Hard Time rigs used)
			const at = Math.min(2, pixi.stage.children.length);
			shadow = new Graphics().ellipse(0, 0, 100, 100).fill({ color: 0x2a1c10, alpha: 0.2 });
			shadow.label = `wa-cast-shadow-${who}`;
			pixi.stage.addChildAt(shadow, at);
			pixi.stage.addChildAt(mounted.view, at + 1);
			// Only track new impulses once the rig is mounted; a cue must not rebuild it.
			impulseSeen = stateGame.castImpulse.seq;
			pixi.ticker.add(tick);
			mounted.play('idle_refined',[],true,true);
            if(review?.get('castAction')==='signature'){
                mounted.play('signature',frozen?[]:['idle_refined'],false,true);
                const track=mounted.state.getTrack(0);if(track && frozen)track.trackTime=Number(review?.get('castTime')??0)/1000;
                if(frozen)mounted.state.timeScale=0;
            }
            clips = loaded.clips;
			measure = loaded.measure;
			targetAlpha = 1;
			figure = mounted;
		});
		return () => {
			disposed = true;
			pixi.ticker.remove(tick);
			actFx?.destroy();
			actFx = null;
			mounted?.destroy();
			shadow?.destroy();
			shadow = null;
			figure = null;
            castLogoObstacle.box=null;
		};
	});

	// ── cues ────────────────────────────────────────────────────────────────
	const has = (name: string) => clips.has(name);
	/** a clip the figure can be interrupted out of by a reaction */
	const atRest = () => ['idle_refined', 'idle', 'idle_look', 'idle_shift', 'idle_prop', 'signature'].includes(figure?.current() ?? '');
	const firstOf = (...names: string[]) => names.find(has) ?? null;

	const onCue = (kind: CastCue) => {
		if (!figure) return;
		const set = secondSet && has('trans_in_02') ? '_02' : '';
		switch (kind) {
			case 'transIn': {
				// the reference picks its second gesture on half the free-game conversions
				secondSet = stateGame.gameType === 'freegame' && has('trans_in_02') && stateGame.spinRandom() < 0.5;
				const s = secondSet ? '_02' : '';
				targetAlpha = 1;
				playOnBeat(`trans_in${s}`, [`trans_loop${s}`]);
				break;
			}
			case 'transOut': {
				const then = KEEP_ON_CAST ? [`trans_released${set}`] : [];
				const thrown = stateGame.castThrow;
				if (thrown) figure.playAccent(`trans_out${set}`, then, REF_TIMING.transOutDissolve, thrown.release - REF_TIMING.transOutDissolve, thrown.at);
				else figure.play(`trans_out${set}`, then);
				break;
			}
			case 'transBack':
				targetAlpha = 1;
				figure.play('trans_back', ['idle_refined'], false, !KEEP_ON_CAST);
				break;
			case 'winSmall':
				if (atRest()) playOnBeat(firstOf('react_small', 'win_01') ?? 'idle_refined', ['idle_refined']);
				break;
			case 'tease':
				if (atRest() && has('tease')) playOnBeat('tease', ['idle_refined']);
				break;
			case 'winBig': {
				// the banner outranks a nod or an idle variation, never a conversion in progress
				const now = figure.current() ?? '';
				if (now.startsWith('trans_') || targetAlpha !== 1) break;
				playOnBeat(firstOf('cheer', 'win_02', 'win_01') ?? 'idle_refined', ['idle_refined']);
				break;
			}
			case 'ladder': {
				const now = figure.current() ?? '';
				if (now.startsWith('trans_') || targetAlpha !== 1) break;
				// 12-25: its long flourish peaked two seconds later, after everything was over. The cheer peaks on the
				// next beat, where the new multiplier is struck (LadderHud).
				playOnBeat(firstOf('cheer', 'signature', 'win_02') ?? 'idle_refined', ['idle_refined']);
				break;
			}
			case 'convertYes':
			case 'convertGreat':
			case 'convertNo': {
				// the figure answers what its swarm did: after it has landed back in
				// (queued behind trans_back), or straight away if it is already at rest
				const clip = kind === 'convertNo' ? 'convert_no' : 'convert_yes';
				if (!has(clip)) break;
				// a big haul: the nod runs on into the cheer before the idle (round 24)
				const chain = kind === 'convertGreat' && has('cheer') ? [clip, 'cheer', 'idle_refined'] : [clip, 'idle_refined'];
				const now = figure.current() ?? '';
				// 12-25: straight out of the conducting stance, no walk back to rest first
				if (now.startsWith('trans_') || (atRest() && targetAlpha === 1)) playOnBeat(chain[0], chain.slice(1));
				break;
			}
			case 'win01':
			case 'win02':
			case 'win025':
			case 'win03':
			case 'trigger': {
				if(figure.current()==='signature')break;
                const clip = (kind==='win02'||kind==='win03'||kind==='trigger') && has('signature') ? 'signature' :
					kind === 'win01' ? firstOf('win_01')
					: kind === 'win02' ? firstOf('win_02', 'win_01')
					: kind === 'win025' ? firstOf('win_025', 'win_02')
					: firstOf('win_03', 'win_02');
				targetAlpha = 1;
				if (clip) playOnBeat(clip, ['idle_refined']);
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
		const floor = toCanvasY(std.height - uiTheme.barHeight - DIAL_RISE);
		const feet = Math.min(top + measure.height * natural, floor);
		// and the highest thing it ever reaches for (the raised flask, the hop) stays under the corner logo:
		// on wide, short windows the figure gives way rather than the logo
		const fitsUnderLogo = feet >= floor - 1 ? (floor - top) / measure.top : Infinity;
		// sized against the main game's band (sizeEdge), so the free-game figure is as big as the main one;
		// it stands in its own band when it fits there, else as far right as the screen allows, the free
		// games' ladder (drawn above the figure) standing in front of its near edge
		const sizeLeft = toCanvasX((props.sizeEdge ?? props.innerEdge) + BOARD_GAP);
		const sizeBand = Math.max(0, rightLimit - sizeLeft);
		const s = Math.max(0, Math.min(natural, sizeBand / reach, fitsUnderLogo));
		figure.view.scale.set(s);
		figure.view.x = reach * s <= band ? leftLimit + measure.left * s + (band - reach * s) / 2 : Math.max(sizeLeft + measure.left * s, rightLimit - measure.right * s);
		// Reserve a readable upper-right name strip above the portrait feature cast.
        const headerShift=canvas.width<600 && canvas.height>canvas.width && stateGame.gameType==='freegame' ? Math.max(0,78-(feet-measure.top*s)) : 0;
		// Keep the soles on the same gallery floor that the scene draws.
		const pavement = SCENE_FLOOR * scenePlateLayout(canvas.width, canvas.height).scaleY;
		// where it overlaps the bar's end, it steps right just enough to clear it, if the screen has the room
		// What has to clear the bar is the lower body (the bar stands under it), not the arms' widest reach:
		// the boots, with a boot's length of margin toward the toes. It steps right just far enough, shrinking
		// to no less than 85% of its size if the screen's right edge needs it.
		let sz = s;
		const feetLocal = ['footB', 'footF'].map((b) => figure!.pointOn(b, 0)?.x).filter((v): v is number => v !== undefined);
		const bootLeft = (feetLocal.length ? Math.min(...feetLocal) : -measure.left) - 110;
		if (barFootprint.right > 0 && figure.view.x + bootLeft * s < barFootprint.right) {
			const fitS = Math.min(s, (rightLimit - barFootprint.right) / Math.max(1, measure.right - bootLeft));
			if (fitS >= 0.85 * s) {
				sz = fitS;
				figure.view.scale.set(sz);
				figure.view.x = barFootprint.right - bootLeft * sz;
			}
		}
		const clearsBar = barFootprint.right > 0 && figure.view.x + bootLeft * sz >= barFootprint.right - 0.5;
		const onPavement = clearsBar && headerShift === 0 && pavement > feet && pavement < canvas.height - 4;
		figure.view.y = onPavement ? pavement : feet + headerShift;
        castLogoObstacle.box={x:figure.view.x-measure.left*sz,y:figure.view.y-measure.top*sz,width:reach*sz,height:measure.top*sz};
		if (shadow) {
			// only where the whole figure stands in view (portrait shows it waist-up behind the housing)
			shadow.visible = figure.view.y >= floor - 1;
			shadow.position.set(figure.view.x, figure.view.y + 4 * sz);
			shadow.scale.set(2.5 * sz, 0.2 * sz);
		}
	});
</script>
