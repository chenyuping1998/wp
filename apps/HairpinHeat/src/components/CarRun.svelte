<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, BOARD_SIZES, BOARD_DIMENSIONS, reelCenterX, rowCenterY } from '../game/constants';
	import type { Position } from '../game/types';
	import {
		CAR_STAGE,
		CAR_SHEET,
		CAR_KEYS,
		CAR_FPS,
		CAR_BIG,
		CAR_PLATE_ROLL,
		CAR_PLATE_DIM,
		bigCarOn,
		carBeats,
		carLaunchStepAt,
		carDriveDrawingAt,
		fishtailAngle,
		fishtailDrawing,
		plateRollTicks,
	} from '../game/carTimeline';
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
	import { winShow, cellKeyOf } from '../game/winShow.svelte';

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
	 *          middle, and becomes road on the board (onCell, W) once it is wholly uncovered.
	 *          12-09 B3: a small plate (multiplier_plate_0, the same lettering) rides just above the tail rolling
	 *          numbers up toward the multiplier, never reaching it (carTimeline.ts CAR_PLATE_ROLL / plateRollTicks);
	 *          it parks on the plate's spot once it gets there while the car drives on
	 *   exit   on under the board's bottom edge: the car, the road and the smoke are masked to the board
	 *   plate  the rolling plate gives way and the multiplier plate (hud/multiplier_plate_0/1/2 by grade) slams onto
	 *          the middle of the road strip on the result, the number typeset on its plain face in racing red with an
	 *          ink edge (size and shake by grade), holds, then ondone: the handler moves on to the lines
	 *
	 * 12-16 (carTimeline.ts header): every puff and plume is drawn UNDER the car (the drive read as a cut under the
	 * smoke), the cruise is slower, and a bottom-row car fishtails on the spot before it moves (CAR_FISHTAIL).
	 *
	 * 12-02 (CAR_BIG, carTimeline.ts): as the launch starts the whole reel becomes a road stage and the car grows
	 * to CAR_BIG.scale, breaking out over the neighbouring reels, ending in a slam (freeze + board kick); the plate
	 * slam freezes too; after the plate the stage fades so the cells above the landing row read again.
	 *
	 * The road and the plate stay until the next spin clears the feature reels. While lines are
	 * drawn, a road tile on a paying line pulses and the others step back (tinted, never see-through).
	 * 12-09 B4: `dimmed` (FeatureReels, from bookEventHandlerMap dimDryCarPlates: a 10x+ road no paying line used)
	 * fades the plate and its number to grey over CAR_PLATE_DIM.fade (turbo x0.7); it stays grey until cleared.
	 */
	type Props = {
		reel: number;
		row: number;
		multiplier: number;
		cells: Position[];
		second: boolean;
		onCell: (position: Position) => void;
		ondone: () => void;
		/** 12-09 B4: no paying line used this road (10x and up only): the plate goes grey */
		dimmed?: boolean;
	};
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();
	const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;

	const turbo = stateBet.isTurbo;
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
	const tileFx: { burst: PIXI.Sprite; frame: PIXI.Sprite; since: number }[] = [];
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
		// 12-03: a paying road cell gets the same painted win dressing as any other winning cell (SymbolWinAnim):
		// the ray burst opening behind the wordmark and the lit card's gold frame round the tile
		const burst = new PIXI.Sprite(tex('hhWinBurst'));
		burst.anchor.set(0.5);
		burst.visible = false;
		const frame = new PIXI.Sprite(tex('hhWinFrame'));
		frame.anchor.set(0.5);
		frame.width = r.width;
		frame.height = r.height;
		frame.alpha = 0;
		tileFx.push({ burst, frame, since: -1 });
		c.addChild(tile, burst, word, frame);
		road.addChild(c);
		return c;
	});

	// 12-02: the reel's stage (every row; decoration only) and the speed streaks behind the tail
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
	const streaks = new PIXI.Graphics();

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
	// 12-16: the smoke under the car (it used to cover the car through the launch and the first cells)
	driving.addChild(stage, reveal, road, omen, ...sparks, streaks, smoke, carShadow, carEdge, car);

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

	// 12-09 B3: the rolling plate (multiplier_plate_0 at CAR_PLATE_ROLL.scale, the plates' lettering at the x1-x9
	// size): one tick of plateRollTicks at a time, from the move step to the slam; the slam keeps its own plate
	const ride = new PIXI.Container();
	const rideBack = new PIXI.Sprite(tex('hhMultPlate0'));
	rideBack.anchor.set(0.5);
	const rideText = new PIXI.Text({ text: '×1', style: plateNumberStyle(1, CAR_STAGE.plate.fontSize[0]) });
	rideText.anchor.set(0.5);
	ride.addChild(rideBack, rideText);
	ride.visible = false;
	const roll = plateRollTicks(props.multiplier, plateAt - B.move, turbo);
	let rideTick = -1;
	let rideH = 0;
	const rideShow = (tick: number) => {
		rideTick = tick;
		rideText.text = `×${roll.values[tick]}`;
		const size = fitPlate(
			rideBack,
			rideText,
			SYMBOL_SIZE * CAR_STAGE.plate.artHeight[0] * CAR_PLATE_ROLL.scale,
			SYMBOL_WIDTH * PLATE_MAX_CELL * CAR_PLATE_ROLL.scale,
		);
		rideH = size.height;
	};

	// 12-09 B4: grey, mixed in by the filter's alpha over the fade
	const dimFilter = new PIXI.ColorMatrixFilter();
	dimFilter.desaturate();
	dimFilter.brightness(CAR_PLATE_DIM.brightness, true);
	dimFilter.alpha = 0;
	const dimFade = CAR_PLATE_DIM.fade * (turbo ? CAR_PLATE_DIM.turbo : 1);
	let dimFrom = -1;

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
			const lt = B.launchClock(t);
			// 12-16: fishtailing on the spot (a bottom-row car): the rev pair, between step 5 and the move step
			const at = lt === null ? { step, drawing: fishtailDrawing(B.move - t) } : carLaunchStepAt(lt, T.holds);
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
		// 12-16: the fishtail turns the car about its ground point (between the front wheels): the tail swings
		const turn = fishtailAngle(t - B.burnAt, B.burn, t - B.move);
		const turnAbout = (x: number, y: number): [number, number] => {
			if (turn === 0) return [x, y];
			const dx = x - groundX;
			const dy = y - gy;
			const c = Math.cos(turn);
			const s = Math.sin(turn);
			return [groundX + dx * c - dy * s, gy + dx * s + dy * c];
		};
		const [carX, carY] = turnAbout(centreX, centreY);
		car.position.set(carX, carY);
		car.scale.set(sNow);
		carEdge.position.set(carX, carY);
		carEdge.scale.set(sNow * EDGE.scale);
		carShadow.position.set(carX + SHADOW.x * gf, carY + SHADOW.y * gf);
		carShadow.scale.set(sNow * SHADOW.scale);
		for (const s of carParts) s.rotation = turn;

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
		// speed streaks trailing off the tail while the car moves
		streaks.clear();
		if (BIG && moving && visible) {
			const st = CAR_BIG.streaks;
			const len = SYMBOL_SIZE * st.length;
			for (let i = 0; i < st.count; i++) {
				const fx = (i + 0.5) / st.count - 0.5;
				const flick = 0.6 + 0.4 * Math.sin(t * st.speed * 3 + i * 1.7);
				const x = cx + fx * SYMBOL_WIDTH * 1.1;
				const y1 = carTop + len * 0.15;
				const y0 = y1 - len * flick;
				streaks.moveTo(x, y0).lineTo(x, y1).stroke({ width: st.width, color: 0xffffff, alpha: st.alpha * (1 - Math.abs(fx)) });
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
			playPennant(pennants[paved].p, t);
			paved += 1;
		}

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
			// a cell of a WinLines show pays when the runner reaches it (its symbol goes to 'win'), not when the show
			// registers its cells up front (12-03, game/winShow.svelte.ts); other wins still go by winningCells
			const paying =
				context.stateGame.board[cell.reel]?.reelState.symbols[cell.row]?.symbolState === 'win' ||
				(winning.some((w) => w.reel === cell.reel && w.row === cell.row) && !winShow.cells.has(cellKeyOf(cell)));
			tile.tint = winning.length > 0 && !paying ? CAR_STAGE.tileDimTint : 0xffffff;
			tile.scale.set(paying ? 1 + 0.035 * Math.sin(t * Math.PI * 4) : 1);
			// a paying WILD cell waves its pennant as its line comes up
			if (paying && !wasPaying[i]) playPennant(pennants[i].p, t);
			const fx = tileFx[i];
			if (paying && !wasPaying[i]) fx.since = t;
			wasPaying[i] = paying;
			fx.frame.alpha = paying ? Math.min(1, (t - fx.since) / 0.12) : Math.max(0, fx.frame.alpha - 1 / 13);
			const bu = fx.since < 0 ? 1 : (t - fx.since) / 0.64;
			fx.burst.visible = paying && bu >= 0 && bu < 1;
			if (fx.burst.visible) {
				const size = SYMBOL_SIZE * (1.25 + 0.75 * (1 - (1 - bu) ** 3));
				fx.burst.width = size;
				fx.burst.height = size;
				fx.burst.rotation = bu * 0.27;
				fx.burst.alpha = (1 - bu) ** 1.4;
			}
		});
		pennants.forEach(({ word, p }) => updatePennant(p, t, word, ptex));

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

		// the rolling plate: from the move step until the real plate slams in (above the tail, parked on the plate's spot
		// once it gets there, never off the board's top)
		const rideOn = took && pm <= 0 && t >= B.move && roll.times.length > 0;
		ride.visible = rideOn;
		if (rideOn) {
			const u = t - B.move;
			let tick = Math.max(0, rideTick);
			while (tick + 1 < roll.times.length && roll.times[tick + 1] <= u) tick += 1;
			if (tick !== rideTick) rideShow(tick);
			ride.x = plate.x;
			ride.y = Math.min(plate.y, Math.max(rideH / 2 + 4, carTop - CAR_PLATE_ROLL.gap - rideH / 2));
			const pop = clamp01(u / CAR_PLATE_ROLL.popIn);
			ride.scale.set(0.6 + 0.4 * (1 - (1 - pop) ** 3));
		}

		// a 10x+ plate no paying line used goes grey (and stays so until the next spin clears this run)
		if (props.dimmed && dimFrom < 0 && plate.visible) {
			dimFrom = t;
			plate.filters = [dimFilter];
		}
		if (dimFrom >= 0) dimFilter.alpha = clamp01((t - dimFrom) / dimFade);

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
			ride: ride.visible ? (roll.values[rideTick] ?? 0) : 0,
			rideY: ride.visible ? +ride.y.toFixed(1) : null,
			dim: dimFrom >= 0 ? +dimFilter.alpha.toFixed(2) : 0,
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

	root.addChild(boardMask, driving, ride, plate);
	root.zIndex = 1;
	root.label = 'car-run';
</script>
