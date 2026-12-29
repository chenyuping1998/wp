/**
 * STRAIGHT DASH (carReel, SPEC §0 ① / §2): the car that landed drives DOWN its reel to the bottom,
 * the road is laid out behind its tail as it goes (every cell it covers, landing cell included,
 * becomes a WILD road tile carrying the car's multiplier), the car leaves under the bottom edge of
 * the board (clipped by the board) and one multiplier plate slams onto the middle of the road.
 *
 * Brief 1123B: the spec is the offline trial Stone passed on 2026-11-23,
 * new-games/hairpin-heat/art/2026-11-23-car-frames-r2/review/car_trial_r2_b.mp4, and its generator
 * build_trial_video.py (every number below that is not the game's own omen / plate beat comes from
 * there; the board units are the trial's pixels: a cell is 224 x 147 in both).
 *
 * Seconds from the carReel handler's start (= the reels have stopped):
 *
 *   +0.2   red frame round the landing cell (omen 0.6 s); it pulses on through the launch
 *   +0.8   launch on the spot: the hand-drawn sheet, sequence [0,1,2,3,2,3,4,5,6] held
 *          [8,10,5,5,4,4,6,7,5] frames at 60 fps (0.9 s; car_timeline.json)
 *   step 6 (car_launch_04) the car starts to move: uniform acceleration from rest over the last three
 *          steps (0.3 s) to cruising speed, then one cell every 0.14 s on the drive loop (4 frames a
 *          drawing); burnout smoke off the tail. The road strip is uncovered from the landing cell's
 *          top down to 26 px under the car's top edge, the edge hidden under three puffs riding the
 *          tail; one fading puff is left at each cell as the edge passes its middle
 *          12-09 B3: from this step a small plate rides just behind the tail rolling numbers up toward the
 *          multiplier (CAR_PLATE_ROLL below); it parks at the plate's spot once it gets there
 *   exit   the car runs on under the board's bottom edge
 *   plate  the multiplier plate slams in on the result where the rolling one parked (1123A's beat: >= 10 / >= 50 /
 *          200 size + shake), holds 0.6 s
 *   then   lines are drawn by the existing flow; the road and the plate stay until the next spin. 12-09 B4: a plate
 *          of 10x and up that no paying line used goes grey as the lines are drawn (CAR_PLATE_DIM below)
 *
 * Turbo and the board's second car: every launch hold x 0.55 (at least 2 frames, = 0.5 s), 0.08 s a
 * cell (brief 1123B). The second car keeps 1123A's short lead-in (no lead, 0.3 s omen).
 *
 * 12-16 (Stone 「程式小改、用現有圖」 after the fifth "Poor animations"; diagnosis new-games/hairpin-heat/qa/review-1216:
 * the drive lasted ~0.5 s, mostly under smoke, and a car landed on the bottom row hardly moved):
 *   - cruising 0.14 -> 0.20 s a cell (the board's second car 0.08 -> 0.14); turbo unchanged (A7: travel compresses)
 *   - CarRun draws every puff and plume UNDER the car (they used to sit on top of it)
 *   - a car with at most CAR_FISHTAIL.maxCells to pave (the bottom row) fishtails on the spot before it moves:
 *     the launch's rev pair (drawings 2 <-> 3) on the burnout smoke while its tail swings about the front wheels
 */
/**
 * static/assets/sprites/hairpinHeat/car/car_timeline.json (export_car_atlas.py), copied here because
 * files under static/ are served, not importable. design/check_car_timeline.mjs fails if the two differ.
 */
export const CAR_SHEET_TIMELINE = {
	restHeight: 308,
	restWidth: 313,
	restHeightInCells: 1.2,
	launchSequence: [0, 1, 2, 3, 2, 3, 4, 5, 6],
	launchHolds60fps: [8, 10, 5, 5, 4, 4, 6, 7, 5],
	moveStartsAtStep: 6,
	smokeStartsAtStep: 6,
	driveLoopTicks60fps: 4,
} as const;

export const CAR_FPS = 60;

/** Asset keys (assets.ts). The rest drawing is the reel icon, the pay table and rules picture, and
 *  CarRun's fallback when the sheets failed to load. */
export const CAR_KEYS = { rest: 'hhCarRest', launch: 'hhCarLaunch', drive: 'hhCarDrive' } as const;

/** The exporter's table (export_car_atlas.py -> car_timeline.json), the same numbers as the trial. */
export const CAR_SHEET = {
	/** px height of car_launch_00 (= car_rest.png) in the sheet */
	restHeight: CAR_SHEET_TIMELINE.restHeight,
	restWidth: CAR_SHEET_TIMELINE.restWidth,
	/** drawing index per launch step */
	sequence: CAR_SHEET_TIMELINE.launchSequence as readonly number[],
	/** frames (60 fps) each launch step is held, normal speed */
	holds: CAR_SHEET_TIMELINE.launchHolds60fps as readonly number[],
	/** the car starts to move (and the burnout smoke starts) on this step */
	moveStep: CAR_SHEET_TIMELINE.moveStartsAtStep,
	smokeStep: CAR_SHEET_TIMELINE.smokeStartsAtStep,
	/** frames each drive-loop drawing is held */
	driveTicks: CAR_SHEET_TIMELINE.driveLoopTicks60fps,
} as const;

/** Turbo / second car: x 0.55 a step, at least 2 frames (build_trial_video.py scenario turbo). */
export const FAST_HOLD = { factor: 0.55, min: 2 } as const;

export const launchHolds = (fast: boolean) =>
	fast ? CAR_SHEET.holds.map((h) => Math.max(FAST_HOLD.min, Math.round(h * FAST_HOLD.factor))) : [...CAR_SHEET.holds];

export type CarTime = {
	/** before anything shows (the board has just stopped) */
	lead: number;
	/** red frame on the landing cell before the launch starts */
	omen: number;
	/** frames per launch step (60 fps) */
	holds: number[];
	/** seconds per cell at cruising speed */
	cell: number;
	/** burnout smoke duration factor (trial `k`: 1, turbo 0.57) */
	smokeK: number;
	/** from the trial's exit point to the plate slam, minus the trial's 0.25 s lead-in */
	plateAfterExit: number;
	/** the plate's slam curve (featureStage.punch) */
	platePunch: number;
	/** the plate stands this long before the lines are drawn */
	plateHold: number;
	/** each puff left at a cell lives this long */
	cellPuff: number;
};

export const CAR_TIME: CarTime = {
	lead: 0.2,
	omen: 0.6,
	holds: launchHolds(false),
	// 12-16: 0.14 -> 0.20 (the drive read as a jump cut under the smoke)
	cell: 0.2,
	smokeK: 1,
	plateAfterExit: 0.2,
	platePunch: 0.22,
	plateHold: 0.6,
	cellPuff: 0.45,
};

/** House-rules A7: the anticipation and the payoff keep their show, the travel is compressed. */
export const CAR_TIME_TURBO: CarTime = {
	...CAR_TIME,
	lead: 0.1,
	omen: 0.4,
	holds: launchHolds(true),
	cell: 0.08,
	smokeK: 0.57,
	plateAfterExit: 0.2 * 0.7,
	platePunch: 0.22 * 0.7,
	plateHold: 0.6 * 0.7,
};

/** The second car of a board: its cell has been lit since the board stopped, so it starts sooner;
 *  launch and drive at the fast rate (brief 1123B). */
export const CAR_SECOND = {
	// 12-16: 0.08 -> 0.14 at normal speed (the first car's old pace)
	normal: { lead: 0, omen: 0.3, holds: launchHolds(true), cell: 0.14, smokeK: 0.57 },
	turbo: { lead: 0, omen: 0.25, holds: launchHolds(true), cell: 0.08, smokeK: 0.57 },
} as const;

export const carTime = (turbo: boolean, second: boolean): CarTime => {
	const base = turbo ? CAR_TIME_TURBO : CAR_TIME;
	return second ? { ...base, ...CAR_SECOND[turbo ? 'turbo' : 'normal'], holds: [...CAR_SECOND[turbo ? 'turbo' : 'normal'].holds] } : base;
};

/**
 * Geometry. Board units; the car is drawn 1.2 cells tall (car_launch_00's height), every drawing at
 * that one scale and placed by its own anchor (the middle of the ground line: x between the front
 * wheels, y the car's lowest point). Resting, the car is centred in its cell.
 * Trial offsets (px at a 176.4 px car) are scaled by carH / CAR_STAGE.trialCarH.
 */
export const CAR_STAGE = {
	/** drawn height of car_launch_00 / the cell height (constants.ts CAR sizeRatios use the same) */
	height: CAR_SHEET_TIMELINE.restHeightInCells,
	/** width / height of car_launch_00 (= car_rest.png) */
	aspect: CAR_SHEET_TIMELINE.restWidth / CAR_SHEET_TIMELINE.restHeight,
	/** the trial's car height in px: 1.2 x 147 */
	trialCarH: 176.4,
	/** the road shows down to this far under the car's top edge (trial `car_top + 26`) */
	revealBelowTop: 26,
	/** the car is gone when its ground line is this far past board bottom + car height (trial `+ 30`) */
	exitPast: 30,
	/** the plate slams at the trial's `t_exit - 0.25 + PLATE_DELAY`, never before the car's top edge clears the board (CarRun clearAt) */
	plateLeadIn: 0.25,
	/** smoke puff texture: trial `puff(seed, r=60)` on a 4r x 3r canvas, the four seeds */
	puff: { r: 60, seeds: [3, 5, 8, 11] as const, fill: 0xfaf6ec, ink: 0x1c1c22, inkWidth: 3 },
	/** three puffs ride the tail over the road's edge: x offsets, y under the car top, scale, jitter, re-roll every n frames */
	trail: { dx: [-74, 0, 74] as const, dy: 30, scale: 0.5, scaleJitter: 0.08, jx: 5, jy: 6, every: 3, cycle: 5 },
	/** burnout: three puffs off the tail from the move step on (x offsets spread out, rise, grow, fade) */
	burnout: { dx: [-48, 0, 48] as const, y: 0.78, rise: 40, scale0: 0.35, scaleGrow: 0.75, stagger: 0.08, base: 0.9, extra: 0.3 },
	/** the puff left at a cell as the road's edge passes its middle */
	cellPuff: { dx: 18, y: 0.2, rise: 30, scale0: 0.5, scaleGrow: 0.5 },
	/** the omen: a red-and-white kerb frame (featureStage.drawKerbFrame) + corner sparks, 3 pulses a second */
	omen: { color: 0xd8352a, width: 7, hz: 3, fadeOut: 0.1 },
	/** (legacy, 1123C) WILD wordmark size / offset: since 1123D featureStage.WILD_WORD and wildWordOffset
	 *  decide it for every road (car, duel, finish line) */
	wildText: { size: 0.26, width: 0.6, y: -0.22 },
	/** a road tile not on a paying line steps back by tint, never by alpha (no see-through cell) */
	tileDimTint: 0x8c867c,
	/** plate (1123C: hud/multiplier_plate_0/1/2, a long thin banner, ~3.9:1): `artHeight` per grade is the
	 *  plate's height in cell heights (its width follows the art: 0.42 -> 240 board units on the x1-x9 plate,
	 *  a little over a cell's 224; 0.46 on the 50x plate -> 293, over the neighbouring reels' edges; 200x
	 *  reuses plate 2 and goes taller), `face` = the plain face between the laurels as a share of the plate (number box, vertical
	 *  offset), `width` / `height` (legacy), centre offset from the strip's middle when that middle is a cell
	 *  centre (odd count, cell heights), font size per grade (0 < 10, 1 >= 10, 2 >= 50, 3 = 200) and the
	 *  board shake per grade */
	plate: {
		width: 0.78,
		artHeight: [0.42, 0.44, 0.46, 0.5] as const,
		face: { w: 0.62, h: 0.72, dy: 0 },
		height: [0.38, 0.44, 0.52, 0.6] as const,
		/** legacy (1123C); 1123D uses featureStage.PLATE_SINGLE_Y for an odd count */
		oddOffset: 0.2,
		evenOffset: -0.17,
		fontSize: [44, 52, 60, 70] as const,
		shake: [0, 0.3, 0.6, 1] as const,
	},
} as const;

/**
 * 12-09 B3 (Stone approved, mock new-games/hairpin-heat/qa/opt-1209/anticipation/mock/B3_car_plate_roll.jpg): the
 * plate counts up during the drive instead of the player waiting ~2 s for it. From the move step a small plate (the
 * x1-x9 plate art at `scale` of its size, the plates' racing-red lettering) rides `gap` above the car's tail (the car
 * drives down) and rolls numbers that climb toward the result and never reach it; it parks at the plate's spot once
 * it gets there (the car drives on out of the board) and gives way to the real plate's slam on the result. It fills
 * move -> plate, so nothing is added to the timeline, turbo included (turbo's window is turbo's).
 */
export const CAR_PLATE_ROLL = {
	/** of the x1-x9 plate's size */
	scale: 0.86,
	/** board units between the plate's bottom edge and the car's tail */
	gap: 6,
	/** pop-in when it appears (s) */
	popIn: 0.1,
	/** the base pace, seconds a tick (ticks that fit the window at this pace, at most result - 1) */
	tick: { normal: 0.06, turbo: 0.045 },
	/** from `slowFrom` up the last three gaps (the last one ends at the slam) are this many base gaps long */
	slowFrom: 10,
	tail: [1.6, 2.4, 3.4] as const,
	/** value at tick i of n: 1 + (result - 1) * (1 - (1 - i / n) ^ ease), whole numbers, rising every tick */
	ease: 1.6,
} as const;

/**
 * The roll of a plate of `multiplier` over `window` seconds (move step -> slam): tick i shows `values[i]` from
 * `times[i]` (s after the move step) until the next tick, the last until the slam. Pure: a replay rolls the same.
 * Every value is below the result and each is higher than the one before.
 */
export function plateRollTicks(multiplier: number, window: number, turbo: boolean) {
	const R = CAR_PLATE_ROLL;
	const dt = turbo ? R.tick.turbo : R.tick.normal;
	const result = Math.round(multiplier);
	if (!(window > 0) || result < 2) return { times: [] as number[], values: [] as number[] };
	const n = Math.max(1, Math.min(Math.round(window / dt), result - 1));
	// n gaps: tick 0 -> 1, ..., tick n-1 -> the slam
	const weights = Array.from({ length: n }, () => 1);
	if (result >= R.slowFrom && n >= 4) R.tail.forEach((w, j) => (weights[n - R.tail.length + j] = w));
	const unit = window / weights.reduce((s, w) => s + w, 0);
	const times: number[] = [];
	const values: number[] = [];
	let at = 0;
	for (let i = 0; i < n; i++) {
		times.push(at);
		at += weights[i] * unit;
		const raw = 1 + Math.floor((result - 1) * (1 - Math.pow(1 - i / n, R.ease)));
		const v = Math.min(Math.max(raw, (values[i - 1] ?? 0) + 1), result - (n - i));
		values.push(v);
	}
	return { times, values };
}

/**
 * 12-09 B4 (Stone approved, mock .../B4_car_no_line.jpg): a car of `from` and up whose road no paying line runs over
 * (bookEventHandlerMap dimDryCarPlates: the wins' meta.reelMultipliers) — its plate fades to grey over `fade` s as the
 * lines are drawn (or, on a board that pays nothing, when its last reel presentation is over), with a short engine
 * sputter, and stays grey until the next spin clears it. Smaller plates are left as they are. No time added.
 */
export const CAR_PLATE_DIM = {
	from: 10,
	fade: 0.3,
	/** turbo keeps this share of the fade (house-rules A7: a highlight keeps 0.6-0.8 of its show) */
	turbo: 0.7,
	/** the plate and its number: desaturated, then darkened to this */
	brightness: 0.62,
} as const;

/** Launch step (0..8) `t` seconds into the launch, and the drawing it shows. */
export function carLaunchStepAt(t: number, holds: readonly number[]) {
	let f = Math.max(0, t) * CAR_FPS;
	for (let i = 0; i < holds.length; i++) {
		if (f < holds[i]) return { step: i, drawing: CAR_SHEET.sequence[i] ?? 0 };
		f -= holds[i];
	}
	const last = holds.length - 1;
	return { step: last, drawing: CAR_SHEET.sequence[last] ?? 0 };
}

/** Drawing index of the drive loop `t` seconds after the car reached cruising speed. */
export const carDriveDrawingAt = (t: number, drawings: number) =>
	drawings <= 0 ? 0 : Math.floor((Math.max(0, t) * CAR_FPS) / CAR_SHEET.driveTicks) % drawings;

/**
 * 12-16: a short run (the bottom row) fishtails on the spot between launch step 5 and the move step: the launch's rev
 * pair (drawings 2 <-> 3, `revTicks` frames each, ending on 3 so step 6 follows as drawn) while the car turns about its
 * ground point (between the front wheels: the tail swings) by `amp` rad at `hz`; `seconds` is a whole number of
 * half swings, so it ends level. The burnout smoke starts with it (smokeStep = moveStep).
 */
export const CAR_FISHTAIL = {
	maxCells: 1,
	seconds: { normal: 0.6, turbo: 0.4, second: 0.4 },
	amp: 0.14,
	hz: 2.5,
	/** the swing eases in over this long, and out over `settle` after the move */
	ramp: 0.08,
	settle: 0.12,
	rev: [2, 3] as const,
	revTicks: 5,
} as const;

export const fishtailSeconds = (cellCount: number, turbo: boolean, second: boolean): number =>
	cellCount > CAR_FISHTAIL.maxCells ? 0 : CAR_FISHTAIL.seconds[second ? 'second' : turbo ? 'turbo' : 'normal'];

/** The fishtail's turn (rad) at `u` seconds into it, `after` seconds past the move (negative before it). */
export function fishtailAngle(u: number, burn: number, after: number): number {
	const F = CAR_FISHTAIL;
	if (burn <= 0 || u < 0) return 0;
	const env = Math.min(1, u / F.ramp) * (after <= 0 ? 1 : Math.max(0, 1 - after / F.settle));
	if (env <= 0) return 0;
	return F.amp * Math.sin(2 * Math.PI * F.hz * Math.min(u, burn)) * env;
}

/** The launch drawing while fishtailing, `left` seconds before it ends: the rev pair, the last one drawing 3. */
export const fishtailDrawing = (left: number): number => {
	const F = CAR_FISHTAIL;
	return Math.floor((Math.max(0, left) * CAR_FPS) / F.revTicks) % 2 === 0 ? F.rev[1] : F.rev[0];
};

/** The beats of one car, seconds from the handler's start, and the travel curve (cells). */
export function carBeats(cellCount: number, turbo: boolean, second: boolean) {
	const T = carTime(turbo, second);
	const frames = (a: number, b: number) => T.holds.slice(a, b).reduce((s, h) => s + h, 0) / CAR_FPS;
	const omen = T.lead;
	const launch = omen + T.omen;
	/** 12-16: the fishtail on the spot (a short run), from the move step's drawing time */
	const burn = fishtailSeconds(cellCount, turbo, second);
	const burnAt = launch + frames(0, CAR_SHEET.moveStep);
	/** the car starts to move (step 6) */
	const move = burnAt + burn;
	/** acceleration time (the last three steps): cruising speed from here */
	const accel = frames(CAR_SHEET.moveStep, T.holds.length);
	const go = move + accel;
	const smoke = launch + frames(0, CAR_SHEET.smokeStep);
	/** cells per second at cruise */
	const v = 1 / T.cell;
	/** cells travelled at handler time t */
	const travel = (t: number) => {
		const u = t - move;
		if (u <= 0) return 0;
		if (u < accel) return (0.5 * v * u * u) / accel;
		return 0.5 * v * accel + v * (u - accel);
	};
	/** handler time at which the car has travelled `cells` */
	const timeAt = (cells: number) => {
		if (cells <= 0) return move;
		const dA = 0.5 * v * accel;
		if (cells < dA) return move + Math.sqrt((2 * cells * accel) / v);
		return go + (cells - dA) / v;
	};
	/** the launch sheet's own clock at handler time t (the fishtail is not on it), or null during the fishtail */
	const launchClock = (t: number): number | null => (t < burnAt ? t - launch : t < move ? null : t - launch - burn);
	return { T, omen, launch, burn, burnAt, move, accel, go, smoke, v, travel, timeAt, launchClock };
}

/**
 * 12-02 整輪化 (audit qa/1202-vs-bounty; Stone 問答 A「數學不動」+「混合」→ 主特色＝大車衝出輪框).
 * As the launch starts the whole reel turns into a road stage (every row, the landing row's neighbours above
 * included: decoration only, math v2 still paves WILD from the landing row down) and the car grows from its
 * reel size to `scale` of it with an overshoot, breaking out over the neighbouring reels; the growth ends in a
 * slam (a short freeze + board kick). The drive, the road reveal behind the tail, the exit and the plate are
 * the 1123B timeline at the new size; the plate slam freezes too. After the plate the stage over the cells
 * above the landing row fades and their symbols are back for the lines.
 * Dev only: `?bigcar=0` plays the v8 small car (side-by-side films).
 */
export const CAR_BIG = {
	scale: 1.75,
	/** growth from the reel size, seconds from the launch start; overshoot share of the final size */
	grow: 0.2,
	overshoot: 0.1,
	/** a car landed in the top rows would put its tail over the board's top edge: its ground line goes no
	 *  higher than this many cells under the board top (the tail then starts at the top edge) */
	minGroundCells: 2.05,
	stageIn: 0.15,
	stageOut: 0.25,
	/** stage road tiles are this tint (darker than the WILD road so the paved cells still read as new) */
	stageTint: 0x8a8f99,
	/** freezes (wall seconds; turbo keeps ~0.65 of it, house-rules A7) and board kicks */
	slamStop: 0.09,
	plateStop: 0.1,
	turboStop: 0.65,
	slamShake: 0.7,
	/** speed streaks over the stage above the tail while the car moves */
	streaks: { count: 6, width: 5, alpha: 0.3, length: 0.55, speed: 7 },
} as const;

const bigCarDevOff = (): boolean => {
	if (!import.meta.env.DEV || typeof window === 'undefined') return false;
	return new URLSearchParams(window.location.search).get('bigcar') === '0';
};

/** false only in the dev build with ?bigcar=0 */
export const bigCarOn = (): boolean => !bigCarDevOff();
