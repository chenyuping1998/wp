<script lang="ts">
	import { drawKnightCut, drawKnightGuard, drawKnightImpact } from '../game/knightFx';
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { REF_TIMING } from '../game/refTiming';
	import { duelSpeed } from '../game/timeScale';
	import { hitFeel } from '../game/hitFeel';
	import { UI_COLORS } from '../game/palette';
	import { reelCenterX, rowCenterY, SYMBOL_HEIGHT, SYMBOL_WIDTH } from '../game/constants';
	import { DUEL_FPS, DUEL_REEL, DUEL_TIME, DUEL_FALL_HOLD, DUEL_CUT_FRAME, DUEL_PEOPLE, DUEL_FX, duelPeopleOn, duelDuration, type DuelWinner } from '../game/duelTimeline';
	import { castBigSequence, castBigHolds, castBigDrawingAt, CAST_BIG_FPS, CAST_ART_FACTOR } from '../game/castBigTimeline';
	import { CAR_SHEET, CAR_STAGE, carLaunchStepAt, carDriveDrawingAt } from '../game/carTimeline';
	import {
		createStage,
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
	 * DUEL (duelReel VS, expanded; brief 1123D §1, Stone's layout A): the red car and the blue car race
	 * side by side down one reel. The road is fx/road_tile.png, one tile per cell; the cars stay put and
	 * the road scrolls up under them. The handler awaits exactly duelDuration() as before and the result beat
	 * keeps duelTimeline.ts's time; only the decision (flash + shake + flag + the cut cue and the fall cue
	 * after it) moved later, Stone 2026-11-24, so the race reads (RACE.race); t = 0 is the moment the
	 * cell starts to grow, after the 0.2 s swirl on the cell; turbo runs this clock at duelSpeed() (1.8x).
	 *
	 *   0.00  the cell grows into the reel (0.22 s); both cars drive in over the reel's top edge on their
	 *         drive loops and stop in their grid boxes (finish/grid_slot.png painted on the road) at 0.45
	 *   0.40  each multiplier plate slams in over its own car (the right one 0.08 s later)
	 *   0.60  revving on the spot: launch steps 0-5 of *_timeline.json (drawings 0 1 2 3 2 3, holds
	 *         8 10 5 5 4 4 frames), burnout plumes off both tails
	 *   1.20  reel-wide white flash: the start
	 *   1.25  GO (duelTimeline `strike`): launch steps 6-8 (drawings 4 5 6), then the drive loops; the road
	 *         accelerates up under the cars, speed streaks along the lanes. The lead changes hands twice
	 *         (0.4 cell): the winner noses ahead, then the loser, then the winner, level at the decision
	 *   1.95  the decision (GO + RACE.race 0.7 s; the source's cut was at 1.60): flash + shake; the flag
	 *         waves (FlagWave, over the housing); the winner floors it and leaves under the reel's bottom
	 *         edge (gone by ~2.55); the loser locks up: it fishtails (sway grows only once the two cars are a
	 *         car apart, so they never touch), lays skid marks (fx/skid_*) and a big cloud of smoke and drops
	 *         back out over the top edge (gone by ~2.85, the last smoke by ~3.10); its plate fades
	 *   ~3.05 the road has slowed to a stop exactly on the cell grid (the same tiles CarRun lays)
	 *   3.18  result (duelTimeline `portrait` beat): WILD lettering on every cell, the winner's plate slams
	 *         onto the reel's middle cell (lower third; that cell's WILD goes up), holds 1.9 s, ondone
	 *
	 * 12-02 (DUEL_PEOPLE, duelTimeline.ts; Stone 問答「混合」): the race above is now the two drivers face to
	 * face — the driver over the red panel in the top half, the rival over the blue one in the bottom half;
	 * the decision is the winner's hand-drawn big reaction growing to fill the reel, the loser greying out of
	 * its half; the winner fades to the WILD road before the end. Same clock, cues, freeze, flash, flag and
	 * result plate. `?duel=cars` (dev) plays the race.
	 *
	 * Sides: the book does not say who wins; duelPick.pickDuelWinner draws it (seeded, replays identical).
	 * `top` = the red car (left lane), `bottom` = the blue rival (right lane). The reel then stays as road +
	 * plate (a WILD reel) until the next spin, like the car's road.
	 */
	type Props = {
		reel: number;
		row: number;
		multiplier: number;
		winner: DuelWinner;
		loserMultiplier: number;
		ondone: () => void;
	};
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();
	const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const tex = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;
	const sheet = (key: string) => ((assets[key] as PIXI.Texture[] | undefined) ?? []) as PIXI.Texture[];

	const speed = duelSpeed();
	const SWIRL = REF_TIMING.duel.swirl;
	const RW = DUEL_REEL.width;
	const RH = DUEL_REEL.height;
	const H = SYMBOL_HEIGHT;
	const FPS = DUEL_FPS;
	const T = DUEL_TIME;
	const tCut = T.strike + DUEL_CUT_FRAME / FPS;
	const fallFrames = DUEL_FALL_HOLD.reduce((a, b) => a + b, 0);
	/** the result beat (WILD on every cell, the winner's plate) and the handler's length stay the source's */
	const tPort = tCut + (fallFrames + T.portraitDelayFrames) / FPS;
	const tEnd = duelDuration();

	/** the race's own beats (duel clock), between duelTimeline's fixed ones */
	const RACE = {
		/** cars drive in from over the top edge, stop on the grid */
		enterEnd: 0.45,
		/** revving: launch steps 0..5 end exactly at the flash */
		revSteps: 6,
		// (12-12: steps 0..5 = rest, crouch, deep crouch and their in-betweens; 6 = the push-off)
		/** road speed at full race (board units / s) and when it gets there */
		roadMax: 1500,
		roadFull: T.strike + 0.3,
		/** GO -> the decision (Stone 2026-11-24: the race runs ~0.7 s instead of the source's strike -> cut
		 *  0.35 s; the time comes out of the empty road after both cars have left, the result beat is unchanged) */
		race: 0.7,
		/** the road brakes from here and stops on the cell grid by roadStop */
		roadBrake: 2.5,
		roadStop: 3.05,
		/** the lead swings: amplitude in cells and half-swings over the race (3 = winner ahead, loser ahead,
		 *  winner ahead: two changes of lead, level again at the decision) */
		lead: 0.4,
		leadHalves: 3,
		/** the winner's run out under the reel / the loser's drop back over the top (s after the decision) */
		winOut: 0.6,
		loseOut: 0.85,
		/** the loser's smoke cloud: puffs, stagger, life (all gone before the WILD lettering comes up) */
		cloud: { n: 6, stagger: 0.07, life: 0.75 },
		/** the loser's fishtail: x amplitude (units), rotation (rad), cycles a second */
		sway: { x: 5, rot: 0.07, hz: 5 },
	} as const;
	/** the decision: flash + shake + the flag + the cut cue; the winner floors it, the loser locks up */
	const tDecide = T.strike + RACE.race;
	const revHolds = CAR_SHEET.holds.slice(0, RACE.revSteps);
	const revStart = T.flash - revHolds.reduce((a, b) => a + b, 0) / FPS;

	const reel = reelRect(props.reel);
	const x0 = reel.x;
	const cx = reelCenterX(props.reel);
	const cell = { y: rowCenterY(props.row) - H / 2, h: H };

	const winnerTop = props.winner === 'top';
	const LANE = RW / 2;
	const laneX = (side: 'left' | 'right') => x0 + LANE * (side === 'left' ? 0.5 : 1.5);
	const winSide = winnerTop ? 'left' : 'right';
	const loseSide = winnerTop ? 'right' : 'left';

	// ── cars ─────────────────────────────────────────────────────────────────
	type Car = {
		side: 'left' | 'right';
		launch: PIXI.Texture[];
		drive: PIXI.Texture[];
		rest: PIXI.Texture;
		shadow: PIXI.Sprite;
		edge: PIXI.Sprite;
		body: PIXI.Sprite;
		mult: number;
	};
	const makeCar = (side: 'left' | 'right', prefix: 'hhCar' | 'hhRival', mult: number): Car => {
		const launch = sheet(`${prefix}Launch`);
		const drive = sheet(`${prefix}Drive`);
		const rest = launch[0] ?? tex(`${prefix}Rest`);
		const shadow = new PIXI.Sprite(rest);
		shadow.tint = 0x000000;
		shadow.alpha = 0.45;
		const edge = new PIXI.Sprite(rest);
		edge.tint = 0x12071f;
		const body = new PIXI.Sprite(rest);
		return { side, launch, drive, rest, shadow, edge, body, mult };
	};
	const red = makeCar('left', 'hhCar', winnerTop ? props.multiplier : props.loserMultiplier);
	const blue = makeCar('right', 'hhRival', winnerTop ? props.loserMultiplier : props.multiplier);
	const cars = [red, blue];
	const carOf = (side: 'left' | 'right') => (side === 'left' ? red : blue);
	// one scale for both cars and every drawing (CarRun's rule): the widest half of any drawing from its
	// ground anchor fills 0.47 of the lane (rest drawing ~0.42 of the reel, the widest launch drawing still
	// ~7 units clear of the other lane), so a car never leaves its half of the reel
	const halfWidth = (t: PIXI.Texture) => {
		const ax = t.defaultAnchor?.x ?? 0.5;
		return Math.max(ax, 1 - ax) * t.width;
	};
	const drawings = cars.flatMap((c) => [...c.launch, ...c.drive, c.rest]);
	const widest = Math.max(1, ...drawings.map(halfWidth));
	const scale = (LANE * 0.47) / widest;
	const carH = CAR_SHEET.restHeight * scale;
	/** the tallest drawing above its ground anchor (rival_launch_03 rears up to 361 px, the rest is 308):
	 *  the plates ride over this, so a rearing car never reaches into its plate */
	const carTop = Math.max(...drawings.map((t) => (t.defaultAnchor?.y ?? 1) * t.height)) * scale;
	/** ground line (the anchor's y) of a car standing in its grid box */
	const gridY = RH * 0.66;

	// ── road (scrolls up: the cars hold still) ───────────────────────────────
	const stage = new PIXI.Container();
	const swirl = new PIXI.Graphics();
	const clip = new PIXI.Graphics();
	stage.mask = clip;
	const roadLayer = new PIXI.Container();
	const rows = Math.ceil(RH / H) + 1;
	const tiles = Array.from({ length: rows }, () => {
		const c = new PIXI.Container();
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
		roadLayer.addChild(c);
		return { c, tile, word };
	});
	// 12-02 the WILD act: each cell's pennant pops (top to bottom) as its WILD lettering comes up
	const ptex = pennantTextures(assets);
	const pennants = tiles.map((tl) => ({ word: tl.word, p: makePennant(tl.c, tl.word), played: false }));

	// grid boxes painted on the road, open end up (the cars roll in from the top); world units
	const grid = (['left', 'right'] as const).map((side) => {
		const s = new PIXI.Sprite(tex('hhGridSlot'));
		s.anchor.set(0.5, 1);
		s.width = LANE * 0.96;
		s.scale.y = s.scale.x;
		s.alpha = 0.9;
		roadLayer.addChild(s);
		return { s, x: laneX(side), y: gridY + 10 };
	});
	// skid marks laid by the loser's locked wheels (world units), drawn horizontal: turned a quarter
	const skids: { s: PIXI.Sprite; wy: number }[] = [];
	const skidLayer = new PIXI.Container();
	// speed streaks along the lanes (fx/streak_*, a quarter turn, thick end up)
	const streaks = Array.from({ length: 6 }, (_, i) => {
		const s = new PIXI.Sprite(tex(`hhStreak${i}`));
		s.anchor.set(0.5);
		s.rotation = -Math.PI / 2;
		s.scale.set(0.42);
		s.visible = false;
		return { s, x: x0 + RW * [0.06, 0.5, 0.94, 0.28, 0.72, 0.5][i], phase: i / 6 };
	});

	// smoke (fx/smoke_00..11, cream cloud with ink edge, normal blend) and burnout plumes (fx/burnout_0..7)
	const puffTex = Array.from({ length: 12 }, (_, i) => tex(`hhSmoke${String(i).padStart(2, '0')}`));
	const burnTex = Array.from({ length: 8 }, (_, i) => tex(`bbFlame${i}`));
	const smokeLayer = new PIXI.Container();
	const burn = cars.flatMap(() =>
		[-1, 1].map(() => {
			const s = new PIXI.Sprite(burnTex[0]);
			s.anchor.set(0.5, 1);
			s.visible = false;
			smokeLayer.addChild(s);
			return s;
		}),
	);
	const cloud = Array.from({ length: RACE.cloud.n }, () => {
		const s = new PIXI.Sprite(puffTex[0]);
		s.anchor.set(0.5);
		s.visible = false;
		smokeLayer.addChild(s);
		return s;
	});

	// plates
	const makePlate = (multiplier: number, size: number) => {
		const c = new PIXI.Container();
		const back = new PIXI.Sprite(tex(`hhMultPlate${Math.min(2, multiplierGrade(multiplier))}`));
		back.anchor.set(0.5);
		const num = new PIXI.Text({ text: `×${multiplier}`, style: plateNumberStyle(multiplier, size) });
		num.anchor.set(0.5);
		c.addChild(back, num);
		c.visible = false;
		return { c, back, num };
	};
	/**
	 * The two plates over the cars (Stone 2026-11-26 「對決的雙方倍數不夠明顯 加速時看不出來」). The long
	 * laurel banner squeezed into half a reel came out 28 units tall with ~13 px digits at 1440x900, and the
	 * two banners touched and read as one strip. Each car now carries a compact badge as wide as LANE_PLATE
	 * of its lane: cream face, ink edge, an inner rim in its own car's colour (red car = racing red, blue
	 * car = racing blue) so the number belongs to a car. The "×" is set smaller than the digits (they get the
	 * width) and both numbers share one scale, the largest that fits both faces: ×10 never reads smaller
	 * than ×4 beside it.
	 */
	const LANE_PLATE = { w: 0.9, h: 0.44, radius: 12, ink: 5, rim: 5, capsH: 0.6, numW: 0.86, times: 0.62 } as const;
	const laneNumber = (multiplier: number) => {
		const num = new PIXI.Container();
		const style = plateNumberStyle(multiplier, 64);
		const times = new PIXI.Text({ text: '×', style });
		const digits = new PIXI.Text({ text: `${multiplier}`, style });
		times.anchor.set(0, 0.5);
		digits.anchor.set(0, 0.5);
		times.scale.set(LANE_PLATE.times);
		// optical spacing: the stroked glyphs' side bearings overlap a little
		const gap = -Number(style.fontSize) * 0.04;
		const total = times.width + gap + digits.width;
		times.x = -total / 2;
		digits.x = times.x + times.width + gap;
		times.y = digits.height * 0.04;
		num.addChild(times, digits);
		return { num, width: total, caps: digits.height * 0.43 };
	};
	const makeLanePlate = (multiplier: number, rim: number) => {
		const c = new PIXI.Container();
		const w = LANE * LANE_PLATE.w;
		const h = H * LANE_PLATE.h;
		const back = new PIXI.Graphics()
			.roundRect(-w / 2, -h / 2, w, h, LANE_PLATE.radius)
			.fill(UI_COLORS.ink)
			.roundRect(-w / 2 + LANE_PLATE.ink, -h / 2 + LANE_PLATE.ink, w - 2 * LANE_PLATE.ink, h - 2 * LANE_PLATE.ink, LANE_PLATE.radius - 3)
			.fill(rim)
			.roundRect(
				-w / 2 + LANE_PLATE.ink + LANE_PLATE.rim,
				-h / 2 + LANE_PLATE.ink + LANE_PLATE.rim,
				w - 2 * (LANE_PLATE.ink + LANE_PLATE.rim),
				h - 2 * (LANE_PLATE.ink + LANE_PLATE.rim),
				LANE_PLATE.radius - 6,
			)
			.fill(UI_COLORS.paper);
		const { num, width, caps } = laneNumber(multiplier);
		// the display face's caps measure ~0.43 of its text box (featureStage.fitPlate)
		const fit = Math.min((h * LANE_PLATE.capsH) / Math.max(1, caps), (w * LANE_PLATE.numW) / Math.max(1, width));
		c.addChild(back, num);
		c.visible = false;
		return { c, back, num, fit };
	};
	const plateL = makeLanePlate(red.mult, UI_COLORS.vermilion);
	const plateR = makeLanePlate(blue.mult, UI_COLORS.indigo);
	const laneFit = Math.min(plateL.fit, plateR.fit);
	plateL.num.scale.set(laneFit);
	plateR.num.scale.set(laneFit);
	const plateWin = makePlate(props.multiplier, CAR_STAGE.plate.fontSize[multiplierGrade(props.multiplier)]);
	// over each car
	const laneSize = { width: LANE * LANE_PLATE.w, height: H * LANE_PLATE.h };
	/** the plates' highest centre: under the frame's ink + gold lines (they draw over the frame) */
	const laneTopY = laneSize.height / 2 + 15;
	// the result plate: CarRun's size by grade, never wider than PLATE_MAX_CELL of the reel
	const winSize = fitPlate(plateWin.back, plateWin.num, H * CAR_STAGE.plate.artHeight[multiplierGrade(props.multiplier)], SYMBOL_WIDTH * PLATE_MAX_CELL);
	const midRow = Math.floor(RH / H / 2);
	// 12-05 (「乘倍數字往上移一些，不要擋到人物的臉」): with the drivers the winner stands in the lower half (its head
	// ~2.2 cells down a 5-cell reel) and the plate on the middle cell covered the face: it sits over the head instead
	const plateWinY = duelPeopleOn() ? H * 1.3 : midRow * H + H / 2 + H * PLATE_SINGLE_Y;

	// ── 12-02 people (DUEL_PEOPLE) ───────────────────────────────────────────
	const PEOPLE = duelPeopleOn();
	const P = DUEL_PEOPLE;
	const panels = new PIXI.Graphics();
	type Fig = { side: DuelWinner; frames: PIXI.Texture[]; guard: PIXI.Texture[]; lose: PIXI.Texture[]; attack: PIXI.Texture[]; seq: readonly number[]; holds: readonly number[]; shadow: PIXI.Sprite; body: PIXI.Sprite };
	const makeFig = (side: DuelWinner, key: string, who: 'driver' | 'rival'): Fig => {
		const frames = sheet(key);
		const guard = sheet(who === 'driver' ? 'lkKnightWatch' : 'lkBossWatch');
		const lose = sheet(who === 'driver' ? 'hhCastLoseDriver' : 'hhCastLoseRival');
		const attack = sheet(who === 'driver' ? 'lkKnightDuel' : 'lkBossDuel');
		const seq = castBigSequence(who, frames.length);
		const holds = castBigHolds(who, frames.length);
		const shadow = new PIXI.Sprite(frames[0] ?? PIXI.Texture.EMPTY);
		shadow.tint = 0x000000;
		shadow.alpha = 0.35;
		const body = new PIXI.Sprite(frames[0] ?? PIXI.Texture.EMPTY);
		body.label = 'lk-duel-' + side;
		body.roundPixels = true;
		shadow.visible = body.visible = false;
		return { side, frames, guard, lose, attack, seq, holds, shadow, body };
	};
	const figTop = makeFig('top', 'hhCastBigDriver', 'driver');
	const figBot = makeFig('bottom', 'hhCastBigRival', 'rival');
	const figs = [figTop, figBot];
	const peopleLayer = new PIXI.Container();
	// ── 12-05 duel effects (DUEL_FX, wp/library/pixelfx) ─────────────────────
	type FxPlay = { s: PIXI.Sprite; frames: PIXI.Texture[] };
	const mkFx = (key: string): FxPlay => {
		const frames = sheet(key);
		const s = new PIXI.Sprite(frames[0] ?? PIXI.Texture.EMPTY);
		s.visible = false;
		s.roundPixels = true;
		return { s, frames };
	};
	const knightWins = props.winner === 'top';
	const fxAuraTop = mkFx('lkDuelAuraKnight');
	const fxAuraBot = mkFx('lkDuelAuraBoss');
	const fxLoser = mkFx(knightWins ? 'lkDuelBossPoof' : 'lkDuelKnightHit');
	const fxWin = mkFx(knightWins ? 'lkDuelWinKnight' : 'lkDuelWinBoss');
	/** frame `index` of `fx` at (x, y), `scale` units per effect pixel; hidden outside 0..n-1 unless it loops */
	const showFx = (fx: FxPlay, index: number, x: number, y: number, scale: number, opts: { loop?: boolean; alpha?: number; flipX?: boolean; anchor?: { x: number; y: number } } = {}) => {
		const n = fx.frames.length;
		if (!n || index < 0 || (!opts.loop && index >= n) || (opts.alpha ?? 1) <= 0.01) return void (fx.s.visible = false);
		const texture = fx.frames[index % n];
		fx.s.texture = texture;
		const an = opts.anchor ?? texture.defaultAnchor ?? { x: 0.5, y: 0.5 };
		fx.s.anchor.set(an.x, an.y);
		fx.s.position.set(Math.round(x), Math.round(y));
		fx.s.scale.set(scale * (opts.flipX ? -1 : 1), scale);
		fx.s.alpha = opts.alpha ?? 1;
		fx.s.visible = true;
	};
	const FX = DUEL_FX;
	const tGuard = tDecide - 0.64;
	const tWindup = tDecide - 0.38;
	const tRelease = tDecide - 0.13;
	const tRecover = tDecide + 0.19;
	const spell = new PIXI.Graphics({ label: 'lk-duel-spell' });
	const knightSteel = new PIXI.Graphics({ label: 'lk-duel-weapon-fx' });
	let shieldContact: { x: number; y: number } | undefined;
	/** units per art pixel of a figure as placed this frame (its sheet carries the 112×160 grid ×3) */
	const artPx = (f: Fig) => Math.abs(f.body.scale.x) * CAST_ART_FACTOR;
	const updateDuelFx = (t: number) => {
		const frameAt = (start: number) => Math.floor((t - start) * FX.fps);
		// auras behind both figures until the decision
		const auraA = FX.aura.alpha * (1 - clamp01((t - tDecide) / FX.aura.fadeOut));
		for (const [fx, f, loop] of [[fxAuraTop, figTop, true], [fxAuraBot, figBot, false]] as const) {
			if (!f.body.visible) { fx.s.visible = false; continue; }
			showFx(fx, frameAt(FX.aura.from), f.body.x, f.body.y, artPx(f) * FX.aura.size, { loop, alpha: auraA });
		}
		const unit = artPx(figTop);
		knightSteel.clear();
		const pixel = Math.max(2, Math.round(unit * 3));
		// The watch sheet's ready drawing (2) holds the shield lower and
		// closer to the body than the normal spin's wide stance.
		const shieldX = figTop.body.x + unit * 8;
		const shieldY = figTop.body.y - Math.abs(figTop.body.scale.y) * 59;
		if (!knightWins && (t < tDecide || !shieldContact)) shieldContact = { x: shieldX, y: shieldY + unit * 7 };
		if (knightWins) {
			const from = { x: figTop.body.x - 33 * unit, y: figTop.body.y - 46 * unit };
			// The slash reaches the front of the boss's cast exactly on decision.
			const to = { x: figBot.body.x - 6 * artPx(figBot), y: RH / 2 + 7 * unit };
			drawKnightCut(knightSteel, from, to, pixel, (t - tRelease) / 0.20);
			drawKnightImpact(knightSteel, to.x, to.y, pixel, (t - tDecide) / 0.27, true);
		} else {
			drawKnightGuard(knightSteel, shieldX, shieldY, pixel, (t - tRelease) / 0.21);
			if (shieldContact) drawKnightImpact(knightSteel, shieldContact.x, shieldContact.y, pixel, (t - tDecide) / 0.23);
		}
		// The boss's bolt travels upward from its raised staff to the knight before the hit reaction.
		spell.clear();
		if (!knightWins && t >= tRelease && t < tDecide + 0.13) {
			const travel = clamp01((t - tRelease) / (tDecide - tRelease));
			const fade = 1 - clamp01((t - tDecide) / 0.13);
			const startX = figBot.body.x + 21 * artPx(figBot);
			const startY = figBot.body.y - 112 * artPx(figBot);
			const endX = shieldContact?.x ?? shieldX;
			const endY = shieldContact?.y ?? shieldY;
			const x = Math.round(startX + (endX - startX) * travel);
			const y = Math.round(startY + (endY - startY) * travel);
			const pixel = Math.max(2, Math.round(unit * 4));
			spell.rect(x - pixel, y - pixel, pixel * 3, pixel * 3).fill({ color: 0x864bdd, alpha: fade });
			spell.rect(x, y - pixel * 2, pixel, pixel * 6).fill({ color: 0xb889ff, alpha: fade });
			spell.rect(x, y, pixel, pixel).fill({ color: 0xffeaff, alpha: fade });
		}
		// the loser's hit / puff
		const loser = knightWins ? figBot : figTop;
		const lu = artPx(loser);
		const ly = knightWins ? loser.body.y : loser.body.y - FX.loser.chest * lu;
		showFx(fxLoser, frameAt(tDecide + FX.loser.at), loser.body.x, ly, lu * FX.loser.size);
		// the winner's light behind it as it takes the reel
		const winner = knightWins ? figTop : figBot;
		const wu = artPx(winner);
		const W = knightWins ? FX.winner : FX.winnerBoss;
		showFx(fxWin, frameAt(tDecide + P.growDelay), winner.body.x, winner.body.y - W.chest * wu, wu * W.size, { loop: true, alpha: W.alpha });
	};
	peopleLayer.addChild(panels, fxAuraTop.s, fxAuraBot.s, fxWin.s, figTop.shadow, figTop.body, figBot.shadow, figBot.body, spell, knightSteel, fxLoser.s);
	peopleLayer.visible = PEOPLE;
	/** the winner's share of the reel after the decision (0 = its half, 1 = the whole reel) */
	const winGrow = (t: number) => (t <= tDecide ? 0 : smooth(clamp01((t - tDecide - P.growDelay) / P.grow)));
	/** the people layer's alpha. 12-05 (「對決完的畫面可以不切回 WILD，停在勝者跟乘幾倍的畫面」): the winner and the
	 *  result plate stay until the next spin; it used to fade to the WILD road before the end */
	const peopleAlpha = (_t: number) => 1;
	const placeFig = (f: Fig, t: number, wall: number) => {
		const winner = f.side === props.winner;
		const top = f.side === 'top';
		const g = winGrow(t);
		const rest = f.frames[0];
		let texture = rest;
		if (winner && t >= tWindup && f.attack.length >= 16) {
			// 12-12 round 2: the drawn attack (the knight's leaping chop / the boss's cast), the hit drawing (8) on
			// the decision, then the victory pose held until the next spin
			const step = castBigDrawingAt(P.attackHolds, (t - tWindup) * CAST_BIG_FPS);
			texture = f.attack[Math.min(15, step)] ?? rest;
		} else if (winner && t >= tRecover) {
			const step = castBigDrawingAt(f.holds, (t - tRecover) * CAST_BIG_FPS);
			texture = f.frames[f.seq[step]] ?? rest;
		} else if (!winner && t >= tDecide && f.lose.length > 1) {
			const step = castBigDrawingAt(P.loseHolds[f.lose.length] ?? P.loseHolds[5], (t - tDecide) * CAST_BIG_FPS);
			texture = f.lose[Math.min(f.lose.length - 1, 1 + step)] ?? texture;
		} else if (winner && t >= tWindup) {
			// Both sheets share the same foot registration. Take only wind-up, release and follow-through poses.
			const poses = f.frames.length >= 12 ? [2, 4, 6, 7, 10] : [1, 2, 3, 4, 6];
			const pose = t < tRelease - 0.10 ? 0 : t < tRelease ? 1 : t < tDecide ? 2 : t < tDecide + 0.10 ? 3 : 4;
			texture = f.frames[poses[pose]] ?? rest;
		} else if (t >= tGuard && f.guard.length > 1) {
			const ready = f.guard.length >= 4 ? 2 : 1;
			texture = f.guard[t - tGuard < 0.09 ? 1 : ready] ?? rest;
		}
		if (!texture) return void (f.body.visible = f.shadow.visible = false);
		const an = texture.defaultAnchor ?? { x: 0.5, y: 1 };
		const halfGround = (top ? RH / 2 : RH) - P.groundInset;
		const halfH = (RH / 2) * P.halfHeight;
		let h = halfH;
		let gy = halfGround;
		let x = cx - RW * P.halfShift * (winner ? 1 - g : 1);
		let alpha = 1;
		let tint = 0xffffff;
		if (winner) {
			h = halfH + (RH * P.fullHeight - halfH) * g;
			gy = halfGround + (RH - P.groundInset - halfGround) * g;
		} else if (t > tDecide) {
			// it acts in full colour first; greys only as it leaves (with the winner's growth)
			alpha = 1 - g;
			gy = halfGround + (top ? -1 : 1) * (RH / 2) * g;
			if (g > 0.01) tint = P.loserTint;
		}
		// slide in with the expand
		const e = smooth(clamp01(t / P.enter));
		gy += (top ? -1 : 1) * (RH / 2) * (1 - e);
		if (t >= tGuard && t < tRecover) {
			const toward = top ? 1 : -1;
			if (winner && t >= tWindup) {
				const lunge = t < tDecide
					? smooth(clamp01((t - tRelease) / (tDecide - tRelease)))
					: 1 - smooth(clamp01((t - tDecide) / (tRecover - tDecide)));
				gy += toward * halfH * 0.19 * lunge;
			} else if (!winner && t >= tDecide) {
				gy -= toward * halfH * 0.12 * (1 - smooth(clamp01((t - tDecide) / (tRecover - tDecide))));
			}
		}
		const breathe = 1 + P.breathe.amp * Math.sin((wall * 2 * Math.PI) / P.breathe.period + (top ? 0 : 1.3));
		// one scale for every drawing of the figure: the rest drawing's height is the figure's height (a raised
		// arm makes a drawing taller; per-drawing heights would shrink the body whenever the arm goes up)
		const k = h / (f.frames[0]?.height ?? texture.height);
		for (const s of [f.shadow, f.body]) {
			s.texture = texture;
			s.anchor.set(an.x, an.y);
			s.visible = alpha > 0.01;
			s.alpha = alpha * (s === f.shadow ? 0.35 : 1);
			s.scale.set(k, k * breathe);
		}
		f.body.tint = tint;
		f.body.position.set(x, gy);
		f.shadow.position.set(x + 4, gy + 6);
	};
	const drawPanels = (t: number, yTop: number, yBot: number) => {
		panels.clear();
		const g = winGrow(t);
		const winTop = props.winner === 'top';
		// the winner's colour takes the reel; the loser's half shrinks toward its own edge
		const mid = RH / 2;
		const split = winTop ? mid + (RH - mid) * g : mid - mid * g;
		const a = P.panelAlpha;
		const y0 = Math.max(yTop, 0);
		const y1 = Math.min(yBot, RH);
		if (split > y0) panels.rect(x0, y0, RW, Math.min(split, y1) - y0).fill({ color: UI_COLORS.vermilion, alpha: a });
		if (split < y1) panels.rect(x0, Math.max(split, y0), RW, y1 - Math.max(split, y0)).fill({ color: UI_COLORS.indigo, alpha: a });
		// the seam between the two halves until the decision
		if (t < tDecide + 0.1) panels.rect(x0, split - 3, RW, 6).fill({ color: UI_COLORS.ink, alpha: 0.9 });
	};

	const lines = new PIXI.Graphics();
	const flash = new PIXI.Graphics();
	stage.addChild(roadLayer, skidLayer, ...streaks.map((s) => s.s));
	for (const car of cars) stage.addChild(car.shadow, car.edge, car.body);
	// the two car plates over the frame lines and the white flashes: the numbers stay readable through the start
	stage.addChild(smokeLayer, peopleLayer, plateWin.c, lines, flash, plateL.c, plateR.c);

	// ── road travel: piecewise speed, integrated once, rescaled so it ends on the cell grid ─────────────
	const roadV = (t: number) => {
		if (t < T.strike) return 0;
		if (t < RACE.roadFull) return RACE.roadMax * smooth((t - T.strike) / (RACE.roadFull - T.strike));
		if (t < RACE.roadBrake) return RACE.roadMax;
		if (t < RACE.roadStop) return RACE.roadMax * (1 - smooth((t - RACE.roadBrake) / (RACE.roadStop - RACE.roadBrake)));
		return 0;
	};
	const DT = 1 / 240;
	const travelTable: number[] = [0];
	for (let t = 0; t < RACE.roadStop + DT; t += DT) travelTable.push(travelTable[travelTable.length - 1] + roadV(t) * DT);
	const rawEnd = travelTable[travelTable.length - 1];
	const roadK = (Math.ceil(rawEnd / H) * H) / Math.max(1, rawEnd);
	/** road travelled at duel time t (board units), exactly a whole number of cells once stopped */
	const road = (t: number) => {
		if (t <= 0) return 0;
		const i = Math.min(travelTable.length - 1, Math.floor(t / DT));
		return travelTable[i] * roadK;
	};

	// ── where each car is ────────────────────────────────────────────────────
	/** the winner's lead over the loser (board units, + = winner lower = ahead) */
	const lead = (t: number) => {
		if (t < T.strike || t > tDecide) return 0;
		return RACE.lead * H * Math.sin((Math.PI * RACE.leadHalves * (t - T.strike)) / (tDecide - T.strike));
	};
	const carGround = (side: 'left' | 'right', t: number) => {
		const winner = side === winSide;
		if (t < RACE.enterEnd) {
			// rolling in from over the top edge, braking into the box
			const u = smooth(t / RACE.enterEnd);
			return -carH * 0.2 + (gridY + carH * 0.2) * (1 - (1 - u) ** 2);
		}
		const half = lead(t) / 2;
		if (t <= tDecide) return gridY + (winner ? half : -half);
		const u = t - tDecide;
		if (winner) {
			const dist = RH + carH * 1.2 - gridY;
			return gridY + dist * (u / RACE.winOut) ** 2;
		}
		const back = Math.max(0, u - 0.05);
		const dist = gridY + carH * 0.2;
		return gridY - dist * (back / RACE.loseOut) ** 2;
	};
	/** the launch sheet's drawing per step (the knight's sheet has a drawing a step, the boss's fewer) */
	const seqOf = (car: Car) => (car.launch.length >= CAR_SHEET.sequence.length ? CAR_SHEET.sequence : CAR_SHEET.rivalSequence);
	/** drawing for a car at duel time t */
	const drawingOf = (car: Car, t: number) => {
		const winner = car.side === winSide;
		const fromDrive = (s: number) => car.drive[carDriveDrawingAt(s, car.drive.length)] ?? car.rest;
		if (t < RACE.enterEnd - 0.04) return fromDrive(t);
		if (t < revStart) return car.rest;
		if (t < T.strike) {
			const at = carLaunchStepAt(t - revStart, revHolds, seqOf(car));
			return car.launch[at.drawing] ?? car.rest;
		}
		const goHolds = CAR_SHEET.holds.slice(RACE.revSteps);
		const goLen = goHolds.reduce((a, b) => a + b, 0) / FPS;
		if (t < T.strike + goLen) {
			const at = carLaunchStepAt(t - T.strike, goHolds, seqOf(car), RACE.revSteps);
			return car.launch[at.drawing] ?? car.rest;
		}
		// the loser's wheels lock: it holds its last drive drawing while it slides
		if (!winner && t > tDecide + 0.05) return car.drive[0] ?? car.rest;
		return fromDrive(t - T.strike - goLen);
	};

	const placeCar = (car: Car, texture: PIXI.Texture, x: number, gy: number, rot: number, visible: boolean) => {
		const an = texture.defaultAnchor ?? { x: 0.5, y: 1 };
		for (const s of [car.shadow, car.edge, car.body]) {
			s.texture = texture;
			s.anchor.set(an.x, an.y);
			s.rotation = rot;
			s.visible = visible;
		}
		car.body.scale.set(scale);
		car.body.position.set(x, gy);
		car.edge.scale.set(scale * 1.05);
		car.edge.position.set(x, gy + carH * 0.025);
		car.shadow.scale.set(scale * 1.07);
		car.shadow.position.set(x + 3, gy + 9);
	};
	const placePlate = (p: { c: PIXI.Container }, x: number, y: number, k: number, alpha: number) => {
		p.c.visible = k > 0.01 && alpha > 0.01;
		p.c.position.set(x, y);
		p.c.scale.set(Math.max(0.01, k));
		p.c.alpha = clamp01(alpha);
	};

	let finished = false;
	let flashSound = false;
	let multSound = false;
	let flagged = false;
	let lastSkid = -1;
	// the source's cue beats on the duel's own clock (borrowed sounds until the car sounds: INTERIM);
	// turbo plays it at duelSpeed() and drops two of them as before
	const turboCues = speed > 1;
	const cues: { at: number; name: 'duel_expand' | 'sword_draw' | 'sword_cut' | 'duel_fall' | 'duel_winner'; volume: number; done: boolean }[] = [
		{ at: 0, name: 'duel_expand', volume: 0.9, done: false },
		{ at: T.strike, name: 'sword_draw', volume: 0.85, done: turboCues },
		{ at: tDecide - 0.1, name: 'sword_cut', volume: 1, done: false },
		{ at: tDecide + 0.5, name: 'duel_fall', volume: 0.9, done: turboCues },
		{ at: tPort, name: 'duel_winner', volume: 0.9, done: false },
	];

	/**
	 * Turbo keeps the stand-off readable (house-rules A7: a highlight keeps 0.6-0.8 of its length): from the
	 * plates slamming in to the start flash the clock runs at PLATE_TURBO_SPEED instead of duelSpeed()
	 * (1.8x): 0.64 s instead of 0.44 s with both numbers up. Everything else keeps 1.8x; the duel ends
	 * on its own clock (ondone), so turbo grows by ~0.2 s. At 1x nothing changes.
	 */
	const PLATE_TURBO_SPEED = 1.25;
	const plateRate = Math.min(speed, PLATE_TURBO_SPEED);
	const wallPlates = (T.multipliers + SWIRL) / speed;
	const wallFlash = wallPlates + (T.flash - T.multipliers) / plateRate;
	const baseClock = (wall: number) =>
		wall <= wallPlates
			? wall * speed - SWIRL
			: wall <= wallFlash
				? T.multipliers + (wall - wallPlates) * plateRate
				: T.flash + (wall - wallFlash) * speed;
	/**
	 * Hit stop (game/hitFeel.ts, 12-01 trial): the duel clock holds still for `stopWall` wall seconds at `tStop`
	 * (the decision + duelStopAfter); the cut flash, the reel shake and the flag run on wall time, so the
	 * picture rattles while it is frozen. With HIT_FEEL_OFF (stopWall 0) this is the 11-27 clock exactly.
	 */
	const HF = hitFeel();
	const stopWall = speed > 1 ? HF.duelStopTurbo : HF.duelStop;
	const tStop = tDecide + HF.duelStopAfter;
	const wallDecide = wallFlash + (tDecide - T.flash) / speed;
	const wallStop = wallFlash + (tStop - T.flash) / speed;
	const duelClock = (wall: number) =>
		wall <= wallStop ? baseClock(wall) : wall < wallStop + stopWall ? tStop : baseClock(wall - stopWall);
	/** duel seconds since the decision on the wall clock (the freeze counts): the cut flash */
	const sinceDecide = (wall: number) => (wall - wallDecide) * speed;
	/** the reel shake starts with the freeze (it rattles while frozen); without a freeze, on the decision as before */
	const wallShake = stopWall > 0 ? wallStop : wallDecide;
	/** the flag waits for the freeze to let go (everything holds still in it) and still comes down with the result */
	const wallFlag = stopWall > 0 ? wallStop + stopWall : wallDecide;
	const flagSeconds = tPort + 0.4 - (stopWall > 0 ? tStop : tDecide);
	let plateImpact = false;

	const root = createStage((wall) => {
		const t = duelClock(wall);
		for (const cue of cues) {
			if (!cue.done && t >= cue.at) {
				cue.done = true;
				context.eventEmitter.broadcast({ type: 'soundCue', name: cue.name, volume: cue.volume });
			}
		}

		// the swirl on the VS cell before it grows
		swirl.clear();
		if (t < 0) {
			const k = (t + SWIRL) / SWIRL;
			for (let i = 0; i < 3; i++) {
				const a = k * Math.PI * 3 + (i * Math.PI * 2) / 3;
				swirl.arc(cx, cell.y + cell.h / 2, 30 + i * 12, a, a + 2.2).stroke({ width: 5, color: UI_COLORS.paper, alpha: 0.85 * (1 - i * 0.2) });
			}
			stage.visible = false;
			return;
		}
		stage.visible = true;

		const grow = smooth(t / T.expand);
		const yTop = cell.y + (0 - cell.y) * grow;
		const yBot = cell.y + cell.h + (RH - cell.y - cell.h) * grow;
		clip.clear();
		// people: the figures may break out over the neighbouring reels' edges (a full-reel figure at 0.84 of the
		// reel's height is wider than the reel: 262/658 x 617 = 246 > 224); everything else on the stage is reel-wide
		const padX = PEOPLE ? RW * 0.3 : 0;
		clip.rect(x0 - padX, yTop, RW + 2 * padX, Math.max(0, yBot - yTop)).fill(0xffffff);

		// shake on the cut (wall time: it rattles through the freeze)
		const sd = sinceDecide(wall);
		const ss = (wall - wallShake) * speed;
		const k = Math.max(0, ss * FPS);
		// (a frame a hair before the start, float noise, still takes the first kick)
		if (ss * FPS > -0.01 && ss < T.cutShake) {
			stage.x = HF.duelShake * 4.5 * Math.exp(-k / 4) * Math.cos(k * 1.9);
			stage.y = -HF.duelShake * 2 * Math.exp(-k / 4) * Math.sin(k * 1.7);
		} else {
			stage.x = 0;
			stage.y = 0;
		}
		// QA (dev only): `window.__HM_DUELLOG__ = []` records the clock and the shake every frame
		if (import.meta.env.DEV) (window as unknown as { __HM_DUELLOG__?: unknown[] }).__HM_DUELLOG__?.push([+wall.toFixed(4), +t.toFixed(4), +stage.x.toFixed(2), +stage.y.toFixed(2)]);

		// the road, the grid boxes, the skid marks: world - travelled
		const S = PEOPLE ? 0 : road(t);
		const off = S % H;
		tiles.forEach((tile, i) => {
			tile.c.position.set(cx, i * H + H / 2 - off);
		});
		for (const g of grid) {
			g.s.position.set(g.x, g.y - S);
			g.s.visible = !PEOPLE && g.y - S > -20;
		}
		if (PEOPLE) {
			drawPanels(t, yTop, yBot);
			for (const f of figs) placeFig(f, t, wall);
			updateDuelFx(t);
			peopleLayer.alpha = peopleAlpha(t);
		}

		// the cars
		const sep = Math.abs(carGround('left', t) - carGround('right', t));
		for (const car of cars) {
			const winner = car.side === winSide;
			const gy = carGround(car.side, t);
			let x = laneX(car.side);
			let rot = 0;
			if (!winner && t > tDecide + 0.05) {
				// fishtail, growing only once the two cars are a car length apart (never into the other lane's car)
				const room = clamp01((sep - carH) / (carH * 0.5));
				const ph = 2 * Math.PI * RACE.sway.hz * (t - tDecide);
				const side = car.side === 'left' ? -1 : 1;
				x += side * RACE.sway.x * room * Math.sin(ph) + side * RACE.sway.x * 0.5 * room;
				rot = RACE.sway.rot * room * Math.sin(ph + 0.6);
			} else if (t >= revStart && t < T.strike) {
				x += 0.8 * Math.sin(t * 70 + (car.side === 'left' ? 0 : 1.7));
			}
			const visible = !PEOPLE && gy - carH * 1.2 < RH && gy > -10;
			placeCar(car, drawingOf(car, t), x, gy, rot, visible);
		}

		// skid marks under the loser's wheels while it slides (world units, they scroll away with the road)
		const loser = carOf(loseSide);
		const lgy = carGround(loseSide, t);
		if (!PEOPLE && t > tDecide + 0.05 && t < tDecide + 0.7 && lgy > 0 && Math.floor(t * 30) !== lastSkid) {
			lastSkid = Math.floor(t * 30);
			for (const dx of [-0.3, 0.3]) {
				const s = new PIXI.Sprite(tex(`hhSkid${skids.length % 4}`));
				s.anchor.set(0.5);
				s.rotation = Math.PI / 2;
				s.scale.set(0.09, 0.14);
				s.alpha = 0.75;
				skidLayer.addChild(s);
				skids.push({ s, wy: lgy - carH * 0.35 + S });
				s.x = loser.body.x + dx * LANE * 0.62;
			}
		}
		const skidFade = 1 - clamp01((t - (tPort - 0.45)) / 0.3);
		for (const sk of skids) {
			sk.s.y = sk.wy - S;
			sk.s.alpha = 0.75 * skidFade;
			sk.s.visible = sk.s.alpha > 0.01 && sk.s.y > -80 && sk.s.y < RH + 80;
		}

		// speed streaks: as strong as the road is fast, running up past the cars
		const vk = PEOPLE ? 0 : roadV(t) / RACE.roadMax;
		streaks.forEach((st) => {
			st.s.visible = vk > 0.05;
			if (!st.s.visible) return;
			const span = RH + 120;
			const y = (((st.phase * span - S * 1.6) % span) + span) % span - 60;
			st.s.position.set(st.x, y);
			st.s.alpha = 0.55 * vk;
		});

		// burnout off both tails while they rev and launch
		const burnOn = !PEOPLE && t >= revStart + 0.15 && t < T.strike + 0.35;
		let bi = 0;
		for (const car of cars) {
			const gy = carGround(car.side, t);
			for (const dx of [-1, 1]) {
				const s = burn[bi++];
				s.visible = burnOn;
				if (!burnOn) continue;
				const u = ((t - revStart) * 3 + (dx > 0 ? 0.5 : 0)) % 1;
				s.texture = burnTex[(Math.floor(t * 12) + bi * 3) % burnTex.length];
				s.scale.set((0.2 + 0.12 * u) * (LANE / 112));
				s.position.set(laneX(car.side) + dx * LANE * 0.22, gy - carH * 0.62 - u * 12);
				s.alpha = 0.95 * (1 - u * u) * (t > T.strike + 0.2 ? 1 - (t - T.strike - 0.2) / 0.15 : 1);
			}
		}
		// the loser's big cloud: puffs from its wheels, swelling and lifting, trailing it up the reel
		cloud.forEach((s, i) => {
			const born = tDecide + 0.05 + i * RACE.cloud.stagger;
			const u = (t - born) / RACE.cloud.life;
			if (PEOPLE || u < 0 || u >= 1) return void (s.visible = false);
			s.visible = true;
			s.texture = puffTex[(i * 5 + Math.floor(t * 8)) % puffTex.length];
			const gy = carGround(loseSide, born);
			const sx = laneX(loseSide) + (i % 2 ? 1 : -1) * LANE * (0.25 + 0.1 * u);
			// left behind on the tarmac, but carried along a little: it moves up at 0.4 of the road
			s.position.set(sx + (i % 3) * 6 - 6, gy - carH * 0.3 - 0.4 * (S - road(born)) - u * 20);
			s.scale.set((0.28 + 0.4 * u) * (LANE / 112));
			s.alpha = (1 - u) ** 1.4;
		});

		// plates over the cars: both from +0.40, the loser's fades from the cut, the winner's leaves with it
		const showNums = t >= T.multipliers && t < tPort;
		if (showNums && !multSound) {
			multSound = true;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'duel_multiplier', volume: 0.9 });
		}
		const loseFade = t < tDecide ? 1 : Math.max(0, 1 - (t - tDecide) / T.loserMultiplierFade);
		for (const side of ['left', 'right'] as const) {
			const p = side === 'left' ? plateL : plateR;
			const pk = showNums ? punch(t - T.multipliers - (side === 'right' ? T.multiplierStagger : 0), T.multiplierPunch) : 0;
			const winner = side === winSide;
			if (PEOPLE) {
				// left plate = the driver's (top half), right plate = the rival's (bottom half): each in its half's top right
				const top = side === 'left';
				const px = x0 + RW - laneSize.width / 2 - 10;
				const py = top ? laneTopY : RH / 2 + laneSize.height / 2 + 12;
				placePlate(p, px, py, pk, winner ? 1 : loseFade);
				continue;
			}
			const gy = carGround(side, t);
			const y = gy - carTop - laneSize.height / 2 - 6;
			// the winner's plate is gone by the time its lower edge meets the frame's lines (it draws over them)
			const alpha = winner ? clamp01((RH - 15 - (y + laneSize.height / 2)) / 50) : loseFade;
			placePlate(p, laneX(side), Math.max(laneTopY, y), pk, alpha);
		}

		// result: WILD on every cell, the winner's plate slams onto the middle cell's lower third
		const res = clamp01((t - (tPort - 0.1)) / 0.15);
		tiles.forEach((tile, i) => {
			tile.word.alpha = PEOPLE ? 0 : res;
			tile.word.y = wildWordOffset(plateWinY - tile.c.y, H, winSize.height);
			const pn = pennants[i];
			if (!pn.played && tile.word.alpha > 0.6 && tile.c.y > 0 && tile.c.y < RH) {
				pn.played = true;
				playPennant(pn.p, t + 0.06 * Math.max(0, Math.floor(tile.c.y / H)));
			}
			updatePennant(pn.p, t, tile.word, ptex);
		});
		const pw = t >= tPort ? punch(t - tPort - T.portraitMultiplierDelay, T.portraitMultiplierPunch) : 0;
		placePlate(plateWin, cx, plateWinY, pw, 1);
		// the winner's plate lands: the board frame recoils by grade, like a car's plate (CarRun)
		if (HF.duelPlateImpact && !plateImpact && pw > 0) {
			plateImpact = true;
			const strength = CAR_STAGE.plate.shake[multiplierGrade(props.multiplier)];
			if (strength > 0) context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength });
		}

		// the flag waves as the race is decided
		if (!flagged && t >= tDecide && wall >= wallFlag) {
			flagged = true;
			context.eventEmitter.broadcast({ type: 'flagWave', seconds: flagSeconds, speed });
		}

		// frame: ink outer line, gold inner line
		lines.clear();
		lines.rect(x0 + 4, yTop + 4, RW - 8, yBot - yTop - 8).stroke({ width: 8, color: UI_COLORS.ink });
		lines.rect(x0 + 8.5, yTop + 8.5, RW - 17, yBot - yTop - 17).stroke({ width: 5, color: UI_COLORS.gold });

		// white flashes: the start at 1.2 s, a short one on the cut
		let fl = 0;
		if (t >= T.flash - T.flashIn && t < T.flash + T.flashOut) fl = 1 - Math.abs(t - (T.flash + 0.02)) / 0.1;
		if (sd >= 0 && sd < T.cutFlash) fl = Math.max(fl, HF.duelFlash);
		flash.clear();
		if (fl > 0) flash.rect(x0, yTop, RW, yBot - yTop).fill({ color: 0xffffff, alpha: clamp01(fl) });
		if (fl > 0.5 && !flashSound) {
			flashSound = true;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'duel_flash', volume: 0.85 });
		}

		if (t >= tEnd && !finished) {
			finished = true;
			props.ondone();
		}
	});
	root.addChild(swirl, stage, clip);
	root.zIndex = 2;
	root.label = 'duel-reel';
</script>
