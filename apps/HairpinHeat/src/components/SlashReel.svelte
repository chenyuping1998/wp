<script lang="ts">
	import { onDestroy } from 'svelte';
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { UI_COLORS } from '../game/palette';
	import { reelCenterX, BOARD_SIZES, SYMBOL_HEIGHT, SYMBOL_WIDTH } from '../game/constants';
	import { SLASH_TIME, SLASH_TURBO_RATE, SLASH_PEOPLE, slashPeopleOn } from '../game/slashTimeline';
	import { castSpineOn, SPINE_MOVES } from '../game/castSet';
	import { CastFilm } from '../game/castFilm';
	import { loadCast } from '../game/castRig43';
	import { CAST_BIG, CAST_BIG_FPS, castBigSequence, castBigHolds, castBigDrawingAt } from '../game/castBigTimeline';
	import { CAR_SHEET, CAR_STAGE, carLaunchStepAt, carDriveDrawingAt } from '../game/carTimeline';
	import {
		createStage,
		growRect,
		reelRect,
		clamp01,
		smooth,
		punch,
		multiplierGrade,
		plateNumberStyle,
		fitPlate,
		wildWordOffset,
		PLATE_MAX_CELL,
		PLATE_SINGLE_Y,
		WILD_WORD,
	} from '../game/featureStage';
	import { makePennant, playPennant, updatePennant, pennantTextures } from '../game/wildPennant';

	/**
	 * EXTRA SPIN reel (duelReel KILL, expanded; brief 1123D §2): a car crosses the chequered finish line.
	 * The reel is paved with the road (fx/road_tile.png, one tile per cell), the finish line
	 * (finish/line.png) lies across it about a third of the way down (0.36), the banner (finish/banner.png) spans the
	 * top. The car is this scene's driver: the red car in the base game, the blue rival in the free games
	 * (the extra spin only happens in the super free games, so in practice it is always blue).
	 * Every beat, sound cue and the ondone call keep slashTimeline.ts's times (the chain of reels,
	 * slashStartAt, depends on them). t = 0 when the KILL cell starts to grow (`lead` after the reels stop for
	 * the first KILL of the board); turbo runs this clock at SLASH_TURBO_RATE (1.4x):
	 *
	 *   0      the cell grows into the whole reel: road, line, banner; the car stands at the top, its tail under the banner
	 *   0.45   (`doorsOpen`) the launch: *_timeline.json steps 0-8 (drawings 0 1 2 3 2 3 4 5 6), burnout off
	 *          the tail; from step 6 (+0.6 s) the car accelerates down the road on one constant push, then
	 *          the drive loop
	 *   1.55   (`cut`) the car's nose (its ground anchor) crosses the line, exactly: white flash, a gold sweep
	 *          along the line, shake, the flag waves (FlagWave, over the housing), streamers and confetti
	 *          burst off both ends of the line
	 *   ~2.3   the car is out under the reel's bottom edge
	 *   2.42   (`multiplier`) WILD lettering on every cell, the multiplier plate slams onto the middle cell's
	 *          lower third (that cell's WILD goes up), the banner lifts away
	 *   +0.56  done: the next KILL starts
	 */
	/*
	 * 12-02 (SLASH_PEOPLE, slashTimeline.ts; Stone 問答「混合」): the car gives way to the scene's driver over the
	 * whole reel (the rival in the free games), her hand-drawn flag wave timed so its peak is the cut; she fades
	 * before the plate. `?lap=car` (dev) plays the car.
	 */
	type Props = { reel: number; row: number; multiplier: number; lead: number; ondone: () => void };
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();
	const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const tex = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;
	const sheet = (key: string) => ((assets[key] as PIXI.Texture[] | undefined) ?? []) as PIXI.Texture[];

	const rate = stateBet.isTurbo ? SLASH_TURBO_RATE : 1;
	const S = SLASH_TIME;
	const H = SYMBOL_HEIGHT;
	const reel = reelRect(props.reel);
	const cx = reelCenterX(props.reel);
	const RH = BOARD_SIZES.height;
	const RW = reel.width;
	/** the finish line's centre: about a third of the way down the reel (0.36: far enough under the standing
	 *  car that it has a run at the line, near enough that it is out under the reel before the plate) */
	const LINE_Y = RH * 0.36;

	const stage = new PIXI.Container();
	const clip = new PIXI.Graphics();
	stage.mask = clip;
	// the road: one tile per cell, top to bottom (the tile repeats seamlessly), WILD lettering from the result
	const rows = Math.ceil(RH / H);
	const tiles = Array.from({ length: rows }, (_, i) => {
		const c = new PIXI.Container();
		c.position.set(cx, i * H + H / 2);
		const tile = new PIXI.Sprite(tex('hhRoadTile'));
		tile.anchor.set(0.5);
		tile.width = SYMBOL_WIDTH;
		tile.height = H;
		const word = new PIXI.Sprite(tex('hhWildWordmark'));
		word.anchor.set(0.5);
		word.width = SYMBOL_WIDTH * WILD_WORD.width;
		word.scale.y = word.scale.x;
		word.alpha = 0;
		c.addChild(tile, word);
		return { c, word };
	});
	// 12-02 the WILD act: each cell's pennant pops (top to bottom) as its WILD lettering comes up
	const ptex = pennantTextures(assets);
	const pennants = tiles.map((tl) => ({ word: tl.word, p: makePennant(tl.c, tl.word), played: false }));
	const line = new PIXI.Sprite(tex('hhFinishLine'));
	line.anchor.set(0.5);
	line.width = RW;
	line.scale.y = line.scale.x;
	line.position.set(cx, LINE_Y);
	const banner = new PIXI.Sprite(tex('hhFinishBanner'));
	banner.anchor.set(0.5, 0);
	banner.width = RW;
	banner.scale.y = banner.scale.x;

	// the car: this scene's driver, CarRun's size and anchors (one scale, each drawing on its ground point)
	const blue = context.stateGame.gameType === 'freegame';
	const prefix = blue ? 'hhRival' : 'hhCar';
	const launch = sheet(`${prefix}Launch`);
	const drive = sheet(`${prefix}Drive`);
	const rest = launch[0] ?? tex(`${prefix}Rest`);
	const carH = H * CAR_STAGE.height;
	const scale = carH / CAR_SHEET.restHeight;
	const carShadow = new PIXI.Sprite(rest);
	carShadow.tint = 0x000000;
	carShadow.alpha = 0.45;
	const carEdge = new PIXI.Sprite(rest);
	carEdge.tint = 0x12071f;
	const car = new PIXI.Sprite(rest);
	/** standing: the car's tail tucked under the banner (its top 15 % above the reel's edge), the driver in view */
	const startY = carH * 0.85;
	const moveAt = S.doorsOpen + CAR_SHEET.holds.slice(0, CAR_SHEET.moveStep).reduce((a, b) => a + b, 0) / 60;
	/** one constant push from moveAt that puts the nose on the line exactly at the cut */
	const accel = (2 * (LINE_Y - startY)) / (S.cut - moveAt) ** 2;
	const groundAt = (t: number) => (t < moveAt ? startY : startY + 0.5 * accel * (t - moveAt) ** 2);
	const launchEnd = S.doorsOpen + CAR_SHEET.holds.reduce((a, b) => a + b, 0) / 60;

	// burnout plumes off the tail (fx/burnout_*), streamers + confetti off the line's ends
	const burnTex = Array.from({ length: 8 }, (_, i) => tex(`bbFlame${i}`));
	const burn = [-1, 1].map(() => {
		const s = new PIXI.Sprite(burnTex[0]);
		s.anchor.set(0.5, 1);
		s.visible = false;
		return s;
	});
	const PARTY_KEYS = ['hhStreamer0', 'hhConfetti0', 'hhStreamer1', 'hhConfetti1', 'hhStreamer2', 'hhConfetti2'];
	const party = Array.from({ length: 14 }, (_, i) => {
		const s = new PIXI.Sprite(tex(PARTY_KEYS[i % PARTY_KEYS.length]));
		s.anchor.set(0.5);
		s.visible = false;
		const fromLeft = i % 2 === 0;
		// seeded by index: each reel throws the same, mirrored on odd reels
		const a = ((i * 37) % 11) / 11;
		const b = ((i * 53) % 13) / 13;
		return {
			s,
			x0: cx + (fromLeft ? -1 : 1) * RW * 0.46,
			vx: (fromLeft ? 1 : -1) * (40 + 140 * a) * (props.reel % 2 ? -1 : 1) * (fromLeft === (props.reel % 2 === 1) ? -1 : 1),
			vy: -(380 + 260 * b),
			spin: (a - 0.5) * 9,
			delay: (i % 4) * 0.03,
			size: (i % 2 ? 0.3 : 0.36) * (0.8 + 0.4 * b),
		};
	});
	const partyLayer = new PIXI.Container();
	partyLayer.addChild(...party.map((p) => p.s));

	const fx = new PIXI.Graphics();
	// 12-03 (D8): the painted gold card frame as a nine-slice round the reel (was two code-drawn rects)
	const FRAME_K = 0.36;
	const frame = new PIXI.NineSliceSprite({ texture: tex('hhWinFrame'), leftWidth: 48, rightWidth: 48, topHeight: 48, bottomHeight: 48 });
	frame.scale.set(FRAME_K);
	const grade = multiplierGrade(props.multiplier);
	const plate = new PIXI.Container();
	const plateBack = new PIXI.Sprite(tex(`hhMultPlate${Math.min(2, grade)}`));
	plateBack.anchor.set(0.5);
	const mult = new PIXI.Text({ text: `×${props.multiplier}`, style: plateNumberStyle(props.multiplier, CAR_STAGE.plate.fontSize[grade]) });
	mult.anchor.set(0.5);
	plate.addChild(plateBack, mult);
	plate.visible = false;
	const plateSize = fitPlate(plateBack, mult, H * CAR_STAGE.plate.artHeight[grade], SYMBOL_WIDTH * PLATE_MAX_CELL);
	const midRow = Math.floor(rows / 2);
	plate.position.set(cx, midRow * H + H / 2 + H * PLATE_SINGLE_Y);
	tiles.forEach((tile) => (tile.word.y = wildWordOffset(plate.y - tile.c.y, H, plateSize.height)));
	// ── 12-02 the person over the reel ──
	const PEOPLE = slashPeopleOn();
	const who = blue ? 'rival' : 'driver';
	// 12-26 (castSet.ts): the figure's own rig, drawn into one picture, instead of the drawn sheet; until it has loaded
	// (it loads with the opening card) the still stands in
	let film: CastFilm | null = null;
	let gone = false;
	const FILM_CLIP = SPINE_MOVES.big.low ?? SPINE_MOVES.big.high;
	const spine = castSpineOn(who);
	const figFrames = spine ? [tex(blue ? 'hhRival' : 'hhDriver')] : sheet(blue ? 'hhCastBigRival' : 'hhCastBigDriver');
	const figSeq = castBigSequence(who, figFrames.length);
	const figHolds = castBigHolds(who, figFrames.length);
	const peak = CAST_BIG[who]?.peakS ?? 0.5;
	/** the reaction starts so that its peak (flag / cap at the top) is the cut */
	const figStart = Math.max(S.expand, S.cut - peak);
	const figShadow = new PIXI.Sprite(figFrames[0] ?? PIXI.Texture.EMPTY);
	figShadow.tint = 0x000000;
	const fig = new PIXI.Sprite(figFrames[0] ?? PIXI.Texture.EMPTY);
	figShadow.visible = fig.visible = false;
	if (PEOPLE) for (const s of [carShadow, carEdge, car]) s.renderable = false;
	if (PEOPLE && spine)
		void loadCast(who).then(
			(loaded) => {
				const renderer = app.stateApp.pixiApplication?.renderer;
				if (loaded?.spine && renderer && !gone) film = new CastFilm(who, loaded, renderer as PIXI.Renderer, `hh-lap-${who}`);
			},
			() => {},
		);
	onDestroy(() => {
		gone = true;
		if (!film) return;
		for (const s of [figShadow, fig]) s.texture = PIXI.Texture.EMPTY;
		film.destroy();
		film = null;
	});

	// the burnout is drawn over the car and the banner (as CarRun draws its smoke over the car): the car's tail
	// stands under the banner, so under them the plume was hidden (1123D stepped capture)
	stage.addChild(...tiles.map((t) => t.c), line, carShadow, carEdge, car, banner, figShadow, fig, ...burn, fx);

	let finished = false;
	let cutSound = false;
	let flipSound = false;
	let doorSound = false;
	let startleSound = false;
	let flagged = false;
	let frameBehind = false;

	const root = createStage((wall) => {
		const t = (wall - props.lead) * rate;
		root.visible = t >= 0;
		if (t < 0) return;
		const r = growRect(props.reel, props.row, t / S.expand);
		clip.clear();
		// people: she may break out over the neighbouring reels' edges (wider than the reel at full height)
		const padX = PEOPLE ? r.width * 0.3 : 0;
		clip.rect(r.x - padX, r.y, r.width + 2 * padX, r.height).fill(0xffffff);

		// shake on the cut
		const k = t - S.cut;
		stage.x = k >= 0 && k < S.shake ? 4 * Math.exp(-k * 14) * Math.cos(k * 90) : 0;

		// sound beats on the reel's own clock (the source's cue names, borrowed until the car sounds: INTERIM)
		if (!doorSound && t >= S.doorsOpen) {
			doorSound = true;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'door_slide', volume: 0.8 });
		}
		if (!startleSound && t >= S.startled) {
			startleSound = true;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'slash_startle', volume: 0.9 });
		}
		if (!cutSound && t >= S.cut - 0.07) {
			cutSound = true;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'slash_cut', volume: 1 });
		}
		if (!flagged && t >= S.cut) {
			flagged = true;
			context.eventEmitter.broadcast({ type: 'flagWave', seconds: S.multiplier + 0.3 - S.cut, speed: rate });
		}

		// the car: rest -> launch steps -> drive loop, its ground point on groundAt(t)
		let texture = rest;
		if (t >= S.doorsOpen && t < launchEnd) texture = launch[carLaunchStepAt(t - S.doorsOpen, CAR_SHEET.holds).drawing] ?? rest;
		else if (t >= launchEnd) texture = drive[carDriveDrawingAt(t - launchEnd, drive.length)] ?? rest;
		const gy = groundAt(t);
		const an = texture.defaultAnchor ?? { x: 0.5, y: 1 };
		for (const s of [carShadow, carEdge, car]) {
			s.texture = texture;
			s.anchor.set(an.x, an.y);
			s.visible = gy - carH * 1.2 < RH;
		}
		car.scale.set(scale);
		car.position.set(cx, gy);
		carEdge.scale.set(scale * 1.05);
		carEdge.position.set(cx, gy + carH * 0.025);
		carShadow.scale.set(scale * 1.07);
		carShadow.position.set(cx + 3, gy + 9);

		// the person: rest drawing, then the big reaction from figStart; rises in with the expand, fades for the plate
		if (PEOPLE) {
			let step = 0;
			if (t >= figStart) step = castBigDrawingAt(figHolds, (t - figStart) * CAST_BIG_FPS);
			const drawing = step < figSeq.length ? figSeq[step] : (figSeq[0] ?? 0);
			const ft = film?.texture ?? figFrames[drawing] ?? figFrames[0];
			const P = SLASH_PEOPLE;
			const a = 1 - clamp01((t - (S.multiplier + P.fadeStart)) / P.fade);
			if (ft) {
				const an = film?.anchor ?? ft.defaultAnchor ?? { x: 0.5, y: 1 };
				// one scale for every drawing: the rest drawing's height (a raised flag must not shrink her)
				if (film && a > 0.01) film.pose(t >= figStart ? FILM_CLIP : 'idle', t >= figStart ? t - figStart : 0);
				const kk = (RH * P.height) / (film?.rest ?? figFrames[0]?.height ?? ft.height);
				const breathe = film ? 1 : 1 + P.breathe.amp * Math.sin((wall * 2 * Math.PI) / P.breathe.period);
				const gy = RH - P.groundInset + (1 - smooth(clamp01(t / P.rise))) * RH * 0.4;
				for (const sp of [figShadow, fig]) {
					sp.texture = ft;
					sp.anchor.set(an.x, an.y);
					sp.scale.set(kk, kk * breathe);
					sp.visible = a > 0.01;
				}
				fig.alpha = a;
				figShadow.alpha = 0.35 * a;
				fig.position.set(cx, gy);
				figShadow.position.set(cx + 4, gy + 6);
			}
		}

		// burnout off the tail while it launches (the plume's foot on the tail, rising)
		const bo = PEOPLE ? -1 : (t - (moveAt - 0.15)) / 0.55;
		burn.forEach((s, i) => {
			if (bo < 0 || bo >= 1) return void (s.visible = false);
			s.visible = true;
			s.texture = burnTex[(Math.floor(t * 12) + i * 3) % burnTex.length];
			s.scale.set(0.42 + 0.3 * bo);
			s.position.set(cx + (i ? 1 : -1) * 48, startY - carH * 0.55 - 30 * bo);
			s.alpha = 1 - bo * bo;
		});

		// flash, then a gold sweep along the line (red is reserved, palette.ts)
		fx.clear();
		let fl = 0;
		if (k >= -S.flashIn && k < S.flashOut) fl = k < 0 ? 1 + k / S.flashIn : 1 - k / S.flashOut;
		if (fl > 0) fx.rect(reel.x, 0, RW, RH).fill({ color: 0xffffff, alpha: clamp01(fl) * 0.8 });
		if (k >= 0 && k < S.slashArc * 2) {
			const p = clamp01(k / S.slashArc);
			const fade = 1 - clamp01((k - S.slashArc) / S.slashArc);
			fx.moveTo(reel.x, LINE_Y).lineTo(reel.x + RW * p, LINE_Y).stroke({ width: 12, color: UI_COLORS.gold, alpha: fade });
			fx.moveTo(reel.x, LINE_Y).lineTo(reel.x + RW * p, LINE_Y).stroke({ width: 5, color: UI_COLORS.paper, alpha: fade });
		}

		// streamers + confetti off the line's two ends (out of the reel's clip: they fly over its edge)
		party.forEach((p) => {
			const u = k - p.delay;
			if (u < 0 || u > 1.2) return void (p.s.visible = false);
			p.s.visible = true;
			p.s.position.set(p.x0 + p.vx * u, LINE_Y + p.vy * u + 0.5 * 900 * u * u);
			p.s.rotation = p.spin * u;
			p.s.scale.set(p.size);
			p.s.alpha = 1 - clamp01((u - 0.8) / 0.4);
		});

		// reel frame. 12-26: once the reel is full height the figure stands in front of it (the thin gold line used to
		// cut across the elbow and the flag); while the reel grows the line stays on top, over the figure's clipped edge
		if (PEOPLE && !frameBehind && t >= S.expand) {
			frameBehind = true;
			stage.addChildAt(frame, stage.getChildIndex(figShadow));
		}
		// inside the stage it must not take the cut's shake
		frame.position.set(frameBehind ? r.x - stage.x : r.x, r.y);
		frame.width = r.width / FRAME_K;
		frame.height = r.height / FRAME_K;

		// result: WILD on every cell, the banner lifts away, the plate slams onto the middle cell
		const res = clamp01((t - (S.multiplier - 0.1)) / 0.15);
		tiles.forEach((tile, i) => {
			tile.word.alpha = res;
			const pn = pennants[i];
			if (!pn.played && res > 0.6) {
				pn.played = true;
				playPennant(pn.p, t + 0.06 * i);
			}
			updatePennant(pn.p, t, tile.word, ptex);
		});
		banner.position.set(cx, 4 - smooth((t - S.multiplier + 0.1) / 0.25) * 80);
		banner.alpha = 1 - smooth((t - S.multiplier + 0.1) / 0.25);
		const pm = punch(t - S.multiplier, S.multiplierFlip);
		plate.visible = pm > 0;
		plate.scale.set(Math.max(0.01, pm));
		if (pm > 0 && !flipSound) {
			flipSound = true;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'slash_multiplier', volume: 0.9 });
			const strength = CAR_STAGE.plate.shake[grade];
			if (strength > 0) context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength });
		}

		if (t >= S.multiplier + S.next && !finished) {
			finished = true;
			props.ondone();
		}
	});
	root.addChild(stage, clip, frame, partyLayer, plate);
	root.zIndex = 1;
	root.label = 'slash-reel';
</script>
