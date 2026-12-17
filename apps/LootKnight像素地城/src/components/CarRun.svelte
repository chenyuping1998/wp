<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { drawKnightCut, drawKnightGuard, drawKnightImpact } from '../game/knightFx';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, BOARD_SIZES, BOARD_DIMENSIONS, reelCenterX, rowCenterY } from '../game/constants';
	import type { Position } from '../game/types';
	import { CAR_STAGE, CAR_SHEET, CAR_KEYS, CAR_FPS, CAR_BIG, bigCarOn, carBeats, carLaunchStepAt, carDriveDrawingAt } from '../game/carTimeline';
	import {
		createStage,
		cellRect,
		clamp01,
		punch,
		plateNumberStyle,
		multiplierGrade,
		drawKerbFrame,
		fitPlate,
		wildWordOffset,
		PLATE_MAX_CELL,
		PLATE_SINGLE_Y,
		WILD_WORD,
	} from '../game/featureStage';
	import { makePennant, playPennant, updatePennant, pennantTextures } from '../game/wildPennant';
	import { CAST_ART_FACTOR, CAST_BIG_FPS, castIdle, castBigDrawingAt, castCheer } from '../game/castBigTimeline';

	/**
	 * STRAIGHT DASH (carReel; briefs 1123A/1123B, SPEC §2), timing and every trial number in
	 * game/carTimeline.ts. t = 0 is the carReel handler's start (the reels have stopped):
	 *
	 *   take   once the reel's car has finished its landing bounce, CarRun draws the same drawing
	 *          (car_launch_00 = the reel icon, same size, same shadow and edge as SymbolArt draws it)
	 *          in the same place and hides the reel's copy (stateGame.carCells): no seam
	 *   omen   a red-and-white kerb frame crawls round the landing cell, sparks off its corners, pulsing
	 *          (CAR_STAGE.omen: 3 a second), on through the launch
	 *   launch the hand-drawn sheet 'hhCarLaunch' steps through CAR_SHEET.sequence, each drawing on its
	 *          own ground-line anchor at one scale; no code squash or shake. Without the sheet the
	 *          rest drawing stays up (the car never disappears)
	 *   move   from step 6 the car accelerates down the reel, then cruises on the 'hhCarDrive' loop.
	 *          The road strip (every cell to the bottom, laid out in advance) is uncovered by a mask
	 *          from the landing cell's top to just under the car's top edge, so the road comes out
	 *          from under the tail; the mask's edge rides under three tail puffs (fx/smoke_00..11).
	 *          Burnout plumes (fx/burnout_0..7, bottom-anchored, normal blend) rise off the tail where it
	 *          started; each cell gets a fading puff when the edge passes its
	 *          middle, and becomes road on the board (onCell, W) once it is wholly uncovered
	 *   exit   on under the board's bottom edge: the car, the road and the smoke are masked to the board
	 *   plate  the multiplier plate (hud/multiplier_plate_0/1/2 by grade) slams onto the middle of the road
	 *          strip, the number typeset on its plain face in racing red with an ink edge (size and shake by grade),
	 *          holds, then ondone: the handler moves on to the lines
	 *
	 * 12-02 (CAR_BIG, carTimeline.ts): as the launch starts the whole reel becomes a road stage and the car grows
	 * to CAR_BIG.scale, breaking out over the neighbouring reels, ending in a slam (freeze + board kick); the plate
	 * slam freezes too; after the plate the stage fades so the cells above the landing row read again.
	 *
	 * The road and the plate stay until the next spin clears the feature reels. While lines are
	 * drawn, a road tile on a paying line pulses and the others step back (tinted, never see-through).
	 */
	type Props = {
		reel: number;
		row: number;
		multiplier: number;
		cells: Position[];
		second: boolean;
		onCell: (position: Position) => void;
		ondone: () => void;
	};
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();
	const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;

	const turbo = stateBet.isTurbo;
	/** 12-05: the road cells no longer spell WILD (nor wave pennants); the knight lands on the strip instead */
	const WILD_LETTERING = false;
	const n = props.cells.length;
	const B = carBeats(n, turbo, props.second);
	const T = B.T;

	const tex = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;
	const sheet = (key: string) => ((assets[key] as PIXI.Texture[] | undefined) ?? []) as PIXI.Texture[];
	const launchFrames = sheet(CAR_KEYS.launch);
	const driveFrames = sheet(CAR_KEYS.drive);
	const restTexture = launchFrames[0] ?? tex(CAR_KEYS.rest);

	// ── geometry (board units) ───────────────────────────────────────────────
	const cx = reelCenterX(props.reel);
	const cy = rowCenterY(props.row);
	const carH = SYMBOL_SIZE * CAR_STAGE.height;
	/** one scale for every drawing: car_launch_00's sheet height drawn at the car's height */
	const scale = carH / CAR_SHEET.restHeight;
	/** trial px -> board units (the trial's car is 176.4 px; equal to 1 at today's cell size) */
	const k = carH / CAR_STAGE.trialCarH;
	const anchorOf = (texture: PIXI.Texture) => texture.defaultAnchor ?? { x: 0.5, y: 0.5 };
	// the ground point at rest: where drawing 00 sits centred in the cell, exactly as the reel draws it
	const a0 = anchorOf(restTexture);
	const groundX = cx + (a0.x - 0.5) * restTexture.width * scale;
	const groundY = launchFrames[0] ? cy + (a0.y - 0.5) * restTexture.height * scale : cy + carH / 2;
	const stripTop = rowCenterY(props.cells[0]?.row ?? props.row) - SYMBOL_SIZE / 2;
	const boardBottom = BOARD_SIZES.height;
	// 12-02 big car: the size it grows to, and its ground line once grown (a car landed in the top rows is
	// set lower so its tail starts at the board's top edge instead of being cut by it)
	const BIG = bigCarOn();
	const bigScale = BIG ? CAR_BIG.scale : 1;
	const bigH = carH * bigScale;
	const groundYBig = BIG ? Math.max(groundY, bigH * 0.97) : groundY;
	const stopK = turbo ? CAR_BIG.turboStop : 1;
	/** travel (cells) at which the whole car is past the board (trial y_exit) */
	const exitTravel = (boardBottom + bigH + CAR_STAGE.exitPast * k * bigScale - groundYBig) / SYMBOL_SIZE;
	const exitAt = B.timeAt(exitTravel);
	/** the car's top edge is past the board's bottom edge (the car is out of the frame) */
	const clearAt = B.timeAt((boardBottom + bigH - groundYBig) / SYMBOL_SIZE);
	// the trial's plate beat, but never before the car is out of the frame (brief: 車出框後砸下; with
	// turbo's shorter lead-in the trial formula alone would slam it onto a car still on the board)
	const plateAt = Math.max(exitAt - CAR_STAGE.plateLeadIn + T.plateAfterExit, clearAt);
	const doneAt = plateAt + T.plateHold;

	// ── display objects ──────────────────────────────────────────────────────
	// the road: one tile per covered cell, the whole strip laid out now and uncovered by `reveal`
	const road = new PIXI.Container();
	const reveal = new PIXI.Graphics();
	road.mask = reveal;
	road.visible = false;
	const tiles = props.cells.map((cell) => {
		const c = new PIXI.Container();
		const r = cellRect(cell.reel, cell.row);
		c.x = r.x + r.width / 2;
		c.y = r.y + r.height / 2;
		const tile = new PIXI.Sprite(tex('hhRoadTile'));
		tile.anchor.set(0.5);
		tile.width = r.width;
		tile.height = r.height;
		// the hand-drawn WILD wordmark (hud/wild_wordmark.png), about as wide as the W symbol's own
		// lettering (symbols/W.png: 0.65 of the cell width) and, like it, centred in the cell; a cell the
		// plate reaches into moves its lettering away from the plate (placed once the plate is sized, below)
		const word = new PIXI.Sprite(tex('hhWildWordmark'));
		word.anchor.set(0.5);
		word.width = r.width * WILD_WORD.width;
		word.scale.y = word.scale.x;
		word.label = 'wild-word';
		// 12-05 (「最後切回每一格都是 WILD 看起來有點奇怪」): the strip ends on the knight and his multiplier, no lettering
		word.visible = WILD_LETTERING;
		c.addChild(tile, word);
		road.addChild(c);
		return c;
	});

	// The reel's stage shares the strip's mask.
	const stage = new PIXI.Container();
	stage.visible = false;
	// visible rows are 1..BOARD_DIMENSIONS.y (row 0 is the hidden buffer row over the board: rowCenterY)
	for (let row = 1; row <= BOARD_DIMENSIONS.y; row++) {
		const r = cellRect(props.reel, row);
		const tile = new PIXI.Sprite(tex('hhRoadTile'));
		tile.anchor.set(0.5);
		tile.position.set(r.x + r.width / 2, r.y + r.height / 2);
		tile.width = r.width;
		tile.height = r.height;
		tile.tint = CAR_BIG.stageTint;
		stage.addChild(tile);
	}
	const dashBlade = new PIXI.Graphics({ label: 'lk-dash-blade' });
	const dashStone = new PIXI.Graphics({ label: 'lk-dash-stone' });

	// 12-02 the WILD act: a pennant behind each road tile's wordmark (game/wildPennant.ts)
	const ptex = pennantTextures(assets);
	const pennants = tiles.map((c) => {
		const word = c.getChildByLabel('wild-word') as PIXI.Sprite;
		return { word, p: makePennant(c, word) };
	});
	const wasPaying: boolean[] = props.cells.map(() => false);

	const omen = new PIXI.Graphics();
	// sparks off the kerb frame's corners while it pulses (fx/spark_0..5, normal blend)
	const SPARK_KEYS = [0, 1, 2, 3, 4, 5].map((i) => `hhSpark${i}`);
	const sparks = [0, 1, 2, 3].map(() => {
		const sp = new PIXI.Sprite(tex(SPARK_KEYS[0]));
		sp.anchor.set(0.5, 1);
		sp.visible = false;
		return sp;
	});

	const boardMask = new PIXI.Graphics().rect(0, 0, BOARD_SIZES.width, BOARD_SIZES.height).fill(0xffffff);
	const driving = new PIXI.Container();
	driving.mask = boardMask;

	// the car: the drawing with the reel symbol's weight under it (SymbolArt.svelte: a black copy at
	// 1.07 offset (3, 9) at 0.5 alpha, an edge copy at 1.05), so the takeover changes nothing
	const SHADOW = { scale: 1.07, x: 3, y: 9, alpha: 0.5 };
	const EDGE = { scale: 1.05, color: 0x12071f };
	const carShadow = new PIXI.Sprite(restTexture);
	carShadow.tint = 0x000000;
	carShadow.alpha = SHADOW.alpha;
	const carEdge = new PIXI.Sprite(restTexture);
	carEdge.tint = EDGE.color;
	const car = new PIXI.Sprite(restTexture);
	const carParts = [carShadow, carEdge, car];
	carParts.forEach((s) => {
		s.anchor.set(0.5);
		s.visible = false;
	});

	// smoke: the drawn puffs fx/smoke_00..11 (cream cloud, ink outline; normal blend). They stand in for the
	// trial's baked puff (4r x 3r = 240 x 180 board units at scale 1), so each is drawn at SMOKE_FIT of its own
	// size to cover what the baked one covered (the tail puffs hide the road's reveal edge).
	const puffTextures: PIXI.Texture[] = Array.from({ length: 12 }, (_, i) => tex(`hhSmoke${String(i).padStart(2, '0')}`));
	const SMOKE_FIT = 0.68;
	// burnout plumes fx/burnout_0..7 (200 x 300, bottom-anchored; registered as bbFlame0..7), 12 a second
	const burnTextures: PIXI.Texture[] = Array.from({ length: 8 }, (_, i) => tex(`bbFlame${i}`));
	const BURN_FIT = 0.8;
	const smoke = new PIXI.Container();
	const makePuff = () => {
		const s = new PIXI.Sprite(puffTextures[0]);
		s.anchor.set(0.5);
		s.visible = false;
		smoke.addChild(s);
		return s;
	};
	const trailPuffs = CAR_STAGE.trail.dx.map(makePuff);
	const burnPuffs = CAR_STAGE.burnout.dx.map(() => {
		const sp = new PIXI.Sprite(burnTextures[0]);
		sp.anchor.set(0.5, 1);
		sp.visible = false;
		smoke.addChild(sp);
		return sp;
	});
	const cellPuffs = props.cells.map(makePuff);
	const stamp = (s: PIXI.Sprite, texIndex: number, x: number, y: number, sc: number, alpha: number) => {
		if (alpha <= 0 || sc <= 0) return void (s.visible = false);
		s.texture = puffTextures[((texIndex % puffTextures.length) + puffTextures.length) % puffTextures.length];
		s.visible = true;
		s.position.set(x, y);
		s.scale.set(sc * SMOKE_FIT);
		s.alpha = Math.min(1, alpha);
	};
	// the reveal mask lives in the same container as the road so it is in board units
	driving.addChild(stage, reveal, road, omen, ...sparks, carShadow, carEdge, car, dashBlade, smoke, dashStone);

	// the plate: hud/multiplier_plate_0/1/2 (grade 0 / 1 / 2 and up; 200x shares the top plate and goes
	// bigger and harder), the number typeset on its plain face
	const plate = new PIXI.Container();
	const grade = multiplierGrade(props.multiplier);
	const plateBack = new PIXI.Sprite(tex(`hhMultPlate${Math.min(2, grade)}`));
	plateBack.anchor.set(0.5);
	const multText = new PIXI.Text({
		text: `×${props.multiplier}`,
		style: plateNumberStyle(props.multiplier, CAR_STAGE.plate.fontSize[grade]),
	});
	multText.anchor.set(0.5);
	plate.addChild(plateBack, multText);
	plate.visible = false;
	// the plate sits on the middle of the road strip
	const firstCell = cellRect(props.cells[0]?.reel ?? props.reel, props.cells[0]?.row ?? props.row);
	const lastCell = cellRect(props.cells[n - 1]?.reel ?? props.reel, props.cells[n - 1]?.row ?? props.row);
	plate.x = cx;
	// the middle of the strip; on an odd count that is a cell's centre: the plate takes that cell's lower
	// third and the cell's WILD goes up (brief 1123D §4: both read)
	plate.y = (firstCell.y + lastCell.y + lastCell.height) / 2 + SYMBOL_SIZE * (n % 2 === 1 ? PLATE_SINGLE_Y : CAR_STAGE.plate.evenOffset);
	{
		// the plate art at the grade's height, never wider than PLATE_MAX_CELL of a cell (1123D: the 50x
		// and 200x banners used to reach over the neighbouring reels); the number fits the plain face
		const size = fitPlate(plateBack, multText, SYMBOL_SIZE * CAR_STAGE.plate.artHeight[grade], SYMBOL_WIDTH * PLATE_MAX_CELL);
		multText.y = 0;
		plate.x = Math.min(Math.max(cx, size.width / 2 + 4), BOARD_SIZES.width - size.width / 2 - 4);
		tiles.forEach((tile) => {
			const word = tile.getChildByLabel('wild-word');
			if (!word) return;
			word.y = wildWordOffset(plate.y - tile.y, SYMBOL_SIZE, size.height);
		});
	}

	function mulberry(seed: number) {
		let a = seed >>> 0;
		return () => {
			a = (a + 0x6d2b79f5) >>> 0;
			let x = Math.imul(a ^ (a >>> 15), 1 | a);
			x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
			return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
		};
	}

	// QA (opt-in, off unless something sets them; brief 1123B): `window.__HM_CARLOG__ = []` collects
	// one row per drawn frame; `window.__HM_CAR_CLOCK__ = () => seconds` drives this timeline from a
	// clock the capture script steps (contact sheets without dropped frames).
	type QaWindow = { __HM_CARLOG__?: unknown[]; __HM_CAR_CLOCK__?: () => number };
	const qa = (typeof window !== 'undefined' ? window : {}) as QaWindow;
	let clock0: number | undefined;

	// 12-05 the knight lands on the strip's last cell as the plate slams and cheers beside his multiplier
	// (castbig/driver_win_big: the short cheer, then the idle sheet), and stays until the next spin
	const heroBig = sheet('hhCastBigDriver');
	const heroIdle = sheet('lkKnightIdle');
	const hero = new PIXI.Sprite(heroBig[0] ?? PIXI.Texture.EMPTY);
	hero.roundPixels = true;
	hero.visible = false;
	/** board units per art px: the standing knight (145 art px) about HERO_CELLS cells tall */
	const HERO_CELLS = 1.08;
	const heroArt = (SYMBOL_SIZE * HERO_CELLS) / 145;
	const heroFeetY = lastCell.y + lastCell.height - SYMBOL_SIZE * 0.05;
	const heroDrop = { lead: 0.14, height: SYMBOL_SIZE * 0.5 };
	const heroCheer = castCheer(heroBig.length);
	const heroCheerLen = heroCheer.holds.reduce((a, b) => a + b, 0);
	const heroIdleTable = castIdle(heroIdle.length);
	const idleLen = heroIdleTable.holds.reduce((a, b) => a + b, 0);
	const showHero = (t: number) => {
		const since = t - (plateAt - heroDrop.lead);
		if (since < 0 || !heroBig.length) return void (hero.visible = false);
		hero.visible = true;
		// the drop: whole art px, eased in, onto the feet line as the plate lands
		const d = clamp01(since / heroDrop.lead);
		const lift = Math.round(((1 - d * d) * heroDrop.height) / heroArt) * heroArt;
		const f60 = Math.max(0, t - plateAt) * CAST_BIG_FPS;
		let texture: PIXI.Texture | undefined;
		let factor = CAST_ART_FACTOR;
		if (f60 < heroCheerLen) texture = heroBig[heroCheer.sequence[castBigDrawingAt(heroCheer.holds, f60)] ?? 0];
		else if (heroIdle.length) {
			const step = castBigDrawingAt(heroIdleTable.holds, (f60 - heroCheerLen) % idleLen);
			texture = heroIdle[(heroIdleTable.sequence[step] ?? 0) % heroIdle.length];
			factor = 1;
		}
		texture ??= heroBig[0];
		hero.texture = texture;
		const an = texture.defaultAnchor ?? { x: 0.5, y: 0.95 };
		hero.anchor.set(an.x, an.y);
		hero.scale.set(heroArt / factor);
		hero.position.set(Math.round(cx), Math.round(heroFeetY - lift));
	};

	// ── frame ───────────────────────────────────────────────────────────────
	let took = false;
	let tookAt = 0;
	let puffed = 0;
	let paved = 0;
	let step = -1;
	let soundOmen = false;
	let soundLaunch = false;
	let soundPlate = false;
	let finished = false;
	const cellPuffAt: number[] = [];

	const pave = (i: number) => {
		const cell = props.cells[i];
		context.stateGame.carCells = [...context.stateGame.carCells, { reel: cell.reel, row: cell.row }];
		props.onCell(cell);
	};

	// hit-stop (12-02): the timeline's own clock stops for a moment on the big car's slam and the plate's;
	// everything on this stage holds its frame (wall time goes on)
	let held = 0;
	let holdFrom = -1;
	let holdLen = 0;
	const warp = (tw: number) => {
		if (holdFrom >= 0) {
			if (tw < holdFrom + holdLen) return holdFrom - held;
			held += holdLen;
			holdFrom = -1;
		}
		return tw - held;
	};
	let slammed = false;
	let stageFade = -1;

	const root = createStage((tReal) => {
		let tw = tReal;
		if (qa.__HM_CAR_CLOCK__) {
			const c = qa.__HM_CAR_CLOCK__();
			clock0 ??= c;
			tw = c - clock0;
		}
		const t = warp(tw);
		const hold = (len: number) => {
			if (len > 0 && holdFrom < 0) {
				holdFrom = tw;
				holdLen = len;
			}
		};

		// takeover: once the reel has stopped and its car finished the landing bounce (at the latest when
		// the launch starts), this one, identical and in the same place, replaces it. The beat goes out
		// first, while the reel's car is still the one on screen (QA grabs that frame).
		if (!took) {
			const reelState = context.stateGame.board[props.reel]?.reelState;
			const state = reelState?.symbols[props.row]?.symbolState;
			const settled = reelState?.motion !== 'spinning' && state !== 'land' && state !== 'spin';
			if (settled || t >= B.launch) {
				took = true;
				tookAt = t;
				context.eventEmitter.broadcast({ type: 'carBeat', beat: 'takeover', reel: props.reel });
				carParts.forEach((s) => (s.visible = true));
				context.stateGame.carCells = [...context.stateGame.carCells, { reel: props.reel, row: props.row }];
			}
		}

		// omen: a red frame pulsing round the landing cell until the car is up to speed. Not before the
		// takeover: drawn under CarRun's car, it would sit over the reel's car and change at the swap
		omen.clear();
		const omenAt = Math.max(B.omen, tookAt);
		if (took && t >= omenAt && t < B.go) {
			if (!soundOmen) {
				soundOmen = true;
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'wild_charge', volume: 0.8 });
				context.eventEmitter.broadcast({ type: 'carBeat', beat: 'omen', reel: props.reel });
			}
			const r = cellRect(props.reel, props.row);
			const a = clamp01((t - omenAt) / 0.15) * clamp01((B.go - t) / CAR_STAGE.omen.fadeOut);
			const beat = 0.5 + 0.5 * Math.sin((t - omenAt) * Math.PI * 2 * CAR_STAGE.omen.hz);
			drawKerbFrame(omen, { x: r.x + 2, y: r.y + 2, width: r.width - 4, height: r.height - 4 }, t - omenAt, a, 1 + 0.35 * beat);
			// a spark leaps off each corner on every pulse
			const corners = [
				[r.x, r.y, -0.7],
				[r.x + r.width, r.y, 0.7],
				[r.x + r.width, r.y + r.height, 2.4],
				[r.x, r.y + r.height, -2.4],
			];
			const pulse = (t - omenAt) * CAR_STAGE.omen.hz;
			const life = pulse - Math.floor(pulse);
			sparks.forEach((sp, i) => {
				const [sx, sy, rot] = corners[i];
				sp.texture = tex(SPARK_KEYS[(Math.floor(pulse) + i) % SPARK_KEYS.length]);
				sp.visible = a > 0.01 && life < 0.6;
				sp.position.set(sx, sy);
				sp.rotation = rot;
				sp.scale.set(0.42 * (0.7 + 0.5 * life));
				sp.alpha = a * (1 - life / 0.6);
			});
		} else {
			sparks.forEach((sp) => (sp.visible = false));
		}

		// the car: rest -> launch steps -> drive loop -> gone under the board
		let texture = restTexture;
		let drawing = 0;
		if (t >= B.launch && t < B.go) {
			if (!soundLaunch) {
				soundLaunch = true;
				// turbo (and the second car) launch ~0.55x as long: the launch file's tyre
				// bark sits at +0.55 s, so play it faster to land on the first move (1125I)
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'volley_expand', volume: 0.85, rate: turbo || props.second ? 1.5 : 1 });
				context.eventEmitter.broadcast({ type: 'carBeat', beat: 'launch', reel: props.reel });
			}
			const at = carLaunchStepAt(t - B.launch, T.holds);
			drawing = at.drawing;
			texture = launchFrames[at.drawing] ?? restTexture;
			if (at.step !== step) {
				step = at.step;
				context.eventEmitter.broadcast({ type: 'carBeat', beat: 'step', reel: props.reel, index: at.step, drawing: at.drawing });
			}
		} else if (t >= B.go) {
			drawing = carDriveDrawingAt(t - B.go, driveFrames.length);
			texture = driveFrames[drawing] ?? launchFrames[launchFrames.length - 1] ?? restTexture;
			if (step < T.holds.length) {
				step = T.holds.length;
				context.eventEmitter.broadcast({ type: 'carBeat', beat: 'cruise', reel: props.reel });
			}
		}
		// 12-02: grow from the reel size to the big car as the launch starts (ease out with an overshoot)
		const gu = BIG ? clamp01((t - B.launch) / CAR_BIG.grow) : 0;
		const ge = gu <= 0 ? 0 : gu >= 1 ? 1 : 1 + (1 + CAR_BIG.overshoot * 10) * Math.pow(gu - 1, 3) + CAR_BIG.overshoot * 10 * Math.pow(gu - 1, 2);
		const gf = 1 + (bigScale - 1) * ge;
		const kNow = k * gf;
		if (BIG && !slammed && gu >= 1) {
			slammed = true;
			hold(CAR_BIG.slamStop * stopK);
			context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: CAR_BIG.slamShake });
			context.eventEmitter.broadcast({ type: 'carBeat', beat: 'slam', reel: props.reel });
		}
		const travel = B.travel(t) * SYMBOL_SIZE;
		const gy = groundY + (groundYBig - groundY) * Math.min(1, ge) + travel;
		const an = launchFrames[0] ? anchorOf(texture) : { x: 0.5, y: 0.5 };
		// the drawing's own centre from its ground anchor (fallback rest picture: centred)
		const sNow = scale * gf;
		const centreX = launchFrames[0] ? groundX + (0.5 - an.x) * texture.width * sNow : cx;
		const centreY = launchFrames[0] ? gy + (0.5 - an.y) * texture.height * sNow : cy + travel;
		const visible = took && t < exitAt;
		for (const s of carParts) {
			s.texture = texture;
			s.visible = visible;
		}
		car.position.set(centreX, centreY);
		car.scale.set(sNow);
		carEdge.position.set(centreX, centreY);
		carEdge.scale.set(sNow * EDGE.scale);
		carShadow.position.set(centreX + SHADOW.x * gf, centreY + SHADOW.y * gf);
		carShadow.scale.set(sNow * SHADOW.scale);

		// the stage: in as the car grows, out after the plate has slammed (its cells above the landing row read again)
		if (BIG && took) {
			const inA = clamp01((t - B.launch) / CAR_BIG.stageIn);
			const outA = stageFade < 0 ? 1 : 1 - clamp01((t - stageFade) / CAR_BIG.stageOut);
			stage.alpha = inA * outA;
			stage.visible = stage.alpha > 0.005;
		}

		// the road comes out from under the tail: uncovered from the strip's top to just under the car's top
		const moving = t >= B.move;
		const carTop = gy - carH * gf;
		const revealY = moving ? Math.min(boardBottom, Math.max(stripTop, carTop + CAR_STAGE.revealBelowTop * kNow)) : stripTop;
		// Keep the blade on the knight's leading side, inside the strip. The
		// cut lengthens as he accelerates and its fragments follow his travel.
		dashBlade.clear();
		dashStone.clear();
		const fxPx = Math.max(2, Math.round(3 * kNow));
		if (visible && t >= B.launch) {
			const swordX = centreX - 21 * kNow;
			const swordY = centreY + 19 * kNow;
			if (t < B.move) {
				const windup = clamp01((t - B.launch) / Math.max(0.01, B.move - B.launch));
				drawKnightGuard(dashBlade, centreX + 11 * kNow, centreY - 2 * kNow, fxPx, windup);
			} else {
				const length = SYMBOL_SIZE * (0.20 + 0.28 * clamp01((t - B.move) / 0.14));
				drawKnightCut(dashBlade, { x: swordX + length * 0.36, y: swordY - length },
					{ x: swordX, y: swordY + 2 * fxPx }, fxPx, 0.5 + 0.1 * Math.sin(t * 66), 0.78);
			}
		}
		reveal.clear();
		road.visible = revealY > stripTop;
		if (road.visible) reveal.rect(cx - SYMBOL_WIDTH / 2, stripTop, SYMBOL_WIDTH, revealY - stripTop).fill(0xffffff);
		// the edge passes a cell's middle: a puff is left there and a sound plays; the cell becomes road on
		// the board once it is wholly uncovered (a half-covered cell must not show the W under it)
		while (puffed < n && revealY > rowCenterY(props.cells[puffed].row)) {
			cellPuffAt[puffed] = t;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'wild_pop', volume: 0.7 });
			context.eventEmitter.broadcast({ type: 'carBeat', beat: 'cell', reel: props.reel, index: puffed });
			puffed += 1;
		}
		while (paved < n && revealY >= rowCenterY(props.cells[paved].row) + SYMBOL_SIZE / 2 - 0.01) {
			pave(paved);
			if (WILD_LETTERING) playPennant(pennants[paved].p, t);
			paved += 1;
		}

		cellPuffAt.forEach((born, i) => {
			const x = cx + (i % 2 ? 1 : -1) * SYMBOL_WIDTH * 0.17;
			drawKnightImpact(dashStone, x, rowCenterY(props.cells[i].row), fxPx,
				(t - born) / (turbo ? 0.22 : 0.31), true);
		});

		// smoke
		const frame60 = Math.floor(t * CAR_FPS);
		// three puffs over the road's edge, riding the tail; their places re-rolled every few frames
		const tr = CAR_STAGE.trail;
		const wob = mulberry(Math.floor(frame60 / tr.every) * 7919 + props.reel * 131 + 1);
		const wu = (a: number, b: number) => a + (b - a) * wob();
		trailPuffs.forEach((s, j) => {
			if (!moving || !visible) return void (s.visible = false);
			const x = cx + tr.dx[j] * kNow + wu(-tr.jx, tr.jx) * kNow;
			const y = carTop + tr.dy * kNow + wu(-tr.jy, tr.jy) * kNow;
			stamp(s, j + Math.floor(frame60 / tr.cycle), x, y, (tr.scale + wu(0, tr.scaleJitter)) * kNow, 1);
		});
		// burnout off the tail where the car stood, from the move step on
		const bo = CAR_STAGE.burnout;
		const boLen = bo.base * T.smokeK + bo.extra;
		const restTop = groundY + (groundYBig - groundY) * Math.min(1, ge) - carH * gf;
		burnPuffs.forEach((s, j) => {
			const uRaw = (t - B.smoke) / boLen;
			if (uRaw < 0 || uRaw >= 1) return void (s.visible = false);
			const uu = Math.max(0, uRaw - j * bo.stagger);
			// the plume stands on the tail (its foot a little under the old puff centre), rises and swells
			const sc = (bo.scale0 + bo.scaleGrow * uu) * kNow * BURN_FIT;
			const alpha = 1 - uu * uu;
			if (alpha <= 0 || sc <= 0) return void (s.visible = false);
			s.visible = true;
			s.texture = burnTextures[(Math.floor((t - B.smoke) * 12) + j * 3) % burnTextures.length];
			s.position.set(cx + bo.dx[j] * kNow * (1 + uu), restTop + carH * gf * (1 - bo.y) - bo.rise * kNow * uu + 300 * sc * 0.35);
			s.scale.set(sc);
			s.alpha = Math.min(1, alpha);
		});
		// the puff left at each cell
		const cp = CAR_STAGE.cellPuff;
		cellPuffs.forEach((s, i) => {
			const born = cellPuffAt[i];
			const u = born === undefined ? -1 : (t - born) / T.cellPuff;
			if (u < 0 || u >= 1) return void (s.visible = false);
			const row0 = props.cells[i].row - 1;
			const top = rowCenterY(props.cells[i].row) - SYMBOL_SIZE / 2;
			stamp(s, row0 + 1, cx + (row0 % 2 ? cp.dx : -cp.dx) * kNow, top + SYMBOL_SIZE * cp.y - cp.rise * kNow * u, (cp.scale0 + cp.scaleGrow * u) * kNow, (1 - u) ** 1.5);
		});

		// road tiles: during the win lines a paying tile pulses, the others step back by tint
		// (the same rule ReelSymbol dims by: a cell in the 'win' state or the runner's cell stays lit)
		const winning = context.stateGame.winningCells;
		tiles.forEach((tile, i) => {
			const cell = props.cells[i];
			const paying =
				context.stateGame.board[cell.reel]?.reelState.symbols[cell.row]?.symbolState === 'win' ||
				winning.some((w) => w.reel === cell.reel && w.row === cell.row);
			tile.tint = winning.length > 0 && !paying ? CAR_STAGE.tileDimTint : 0xffffff;
			tile.scale.set(paying ? 1 + 0.035 * Math.sin(t * Math.PI * 4) : 1);
			// a paying WILD cell waves its pennant as its line comes up
			if (WILD_LETTERING && paying && !wasPaying[i]) playPennant(pennants[i].p, t);
			wasPaying[i] = paying;
		});
		pennants.forEach(({ word, p }) => updatePennant(p, t, word, ptex));

		showHero(t);
		// the plate slams onto the strip
		const pm = punch(t - plateAt, T.platePunch);
		plate.visible = pm > 0;
		plate.scale.set(Math.max(0.01, pm));
		if (pm > 0 && !soundPlate) {
			soundPlate = true;
			if (BIG) hold(CAR_BIG.plateStop * stopK);
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'volley_multiplier', volume: 0.9 });
			const strength = CAR_STAGE.plate.shake[grade];
			if (strength > 0) context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength });
			context.eventEmitter.broadcast({ type: 'carBeat', beat: 'plate', reel: props.reel });
		}

		if (BIG && stageFade < 0 && t >= plateAt + T.platePunch) stageFade = t;

		qa.__HM_CARLOG__?.push({
			reel: props.reel,
			t: +t.toFixed(4),
			step,
			drawing,
			sheet: t >= B.go ? 'drive' : 'launch',
			tex: texture.label ?? '',
			gy: +gy.toFixed(2),
			revealY: +revealY.toFixed(2),
			visible,
			plate: plate.visible,
			carTop: +(gy - carH).toFixed(2),
		});

		if (t >= doneAt && !finished) {
			finished = true;
			// every cell is road by now (a slow frame never skips one)
			while (paved < n) {
				pave(paved);
				paved += 1;
			}
			props.ondone();
		}
	});

	root.addChild(boardMask, driving, hero, plate);
	root.zIndex = 1;
	root.label = 'car-run';
</script>
