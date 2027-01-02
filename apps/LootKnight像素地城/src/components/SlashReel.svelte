<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { GOLD_LIGHT, UI_COLORS } from '../game/palette';
	import { reelCenterX, BOARD_ART_DOT, BOARD_SIZES, SYMBOL_HEIGHT, SYMBOL_WIDTH } from '../game/constants';
	import { SLASH_TIME, SLASH_TURBO_RATE, SLASH_PEOPLE, slashPeopleOn } from '../game/slashTimeline';
	import { CAST_BIG, CAST_BIG_FPS, castBigSequence, castBigHolds, castBigDrawingAt } from '../game/castBigTimeline';
	import { CAR_SHEET, CAR_STAGE, carLaunchStepAt, carDriveDrawingAt } from '../game/carTimeline';
	import {
		cellRect,
		createStage,
		growRect,
		reelRect,
		clamp01,
		smooth,
		punch,
		makeMultiplierPlate,
		multiplierGrade,
		onDot,
	} from '../game/featureStage';

	/**
	 * CHEST SPIN reel (duelReel KILL, expanded): the boss breaks the chest open and the reel is paved with gold.
	 * Every beat, sound cue and the ondone call keep slashTimeline.ts's times (the chain of reels, slashStartAt, depends on
	 * them). t = 0 when the KILL cell starts to grow (`lead` after the reels stop for the first KILL of the board); turbo
	 * runs this clock at SLASH_TURBO_RATE (1.4x):
	 *
	 *   0      the cell grows into the whole reel, a niche (finish/line.png); the chest that landed goes up to the second
	 *          cell, who opens it comes up under it: the boss in the free games (where this spin is), the knight elsewhere
	 *   0.45   (`doorsOpen`) the lock swings
	 *   1.55   (`cut`) the blow, the peak of the hand-drawn reaction: flash, shake, the chest goes down under it and
	 *          springs open (its own drawings, symbolFrames), coins leap out over the reel's edges
	 *   2.2    who struck fades, the niche turns to gold cell by cell from the chest outwards
	 *   2.42   (`multiplier`) the plate slams onto the middle cell, under the open chest
	 *   +0.56  done: the next KILL starts
	 *
	 * 12-25: the niche was one picture with a shut chest in its middle, hung where the source game had its finish line: it
	 * covered four of the five WILD cells to the end, and the chest never opened. `?lap=car` (dev) still plays the car.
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
	/** where the chest stands, and the blow falls: the middle of the second cell, over the head of who strikes it */
	const LINE_Y = onDot(H * 1.5);

	const stage = new PIXI.Container();
	const clip = new PIXI.Graphics();
	stage.mask = clip;
	// the road: one gold tile per cell, top to bottom (no lettering, as on the knight's road: CarRun.svelte)
	const rows = Math.ceil(RH / H);
	const tiles = Array.from({ length: rows }, (_, i) => {
		const c = new PIXI.Container();
		c.position.set(cx, i * H + H / 2);
		const tile = new PIXI.Sprite(tex('hhRoadTile'));
		tile.anchor.set(0.5);
		tile.width = SYMBOL_WIDTH;
		tile.height = H;
		c.addChild(tile);
		return { c };
	});
	// the niche the chest stands in, over the road; it goes cell by cell when the chest is open
	const alcove = tex('hhFinishLine');
	const niche = tiles.map((_, i) => {
		const { x, y, width, height } = alcove.frame;
		// (a dot over into the next cells: no hairline where they meet)
		const top = Math.max(0, (i * height) / rows - 1);
		const bottom = Math.min(height, ((i + 1) * height) / rows + 1);
		const s = new PIXI.Sprite(new PIXI.Texture({ source: alcove.source, frame: new PIXI.Rectangle(x, y + top, width, bottom - top) }));
		s.scale.set(BOARD_ART_DOT);
		s.position.set(reel.x, top * BOARD_ART_DOT);
		return s;
	});
	// the chest that landed here, its own drawings (symbolFrames): the lock swings, the blow, open and full
	const chestCels = Array.from({ length: 9 }, (_, i) => tex(`hhKILLa0${i}`));
	const lockCels = Array.from({ length: 10 }, (_, i) => tex(`hhKILLi${String(i + 1).padStart(2, '0')}`));
	const chest = new PIXI.Sprite(chestCels[0]);
	chest.anchor.set(0.5);
	chest.scale.set(BOARD_ART_DOT);
	const landedY = cellRect(props.reel, props.row).y + H / 2;
	const blowCels = Array.from({ length: 9 }, (_, i) => tex(`lkCut${context.stateGame.gameType === 'freegame' ? 'B' : 'K'}S0${i}`));
	const blow = new PIXI.Sprite(blowCels[0]);
	blow.anchor.set(0.5);
	blow.scale.set(BOARD_ART_DOT);
	blow.position.set(cx, LINE_Y);
	blow.visible = false;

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

	// burnout plumes off the tail (fx/burnout_*), coins out of the chest
	const burnTex = Array.from({ length: 8 }, (_, i) => tex(`bbFlame${i}`));
	const burn = [-1, 1].map(() => {
		const s = new PIXI.Sprite(burnTex[0]);
		s.anchor.set(0.5, 1);
		s.visible = false;
		return s;
	});
	// the coins of the win lines (fx/line/line_cut), eight drawings to the turn, on the board's dots
	const coins = Array.from({ length: 8 }, (_, i) => tex(`lkCutg${i}`));
	const party = Array.from({ length: 16 }, (_, i) => {
		const s = new PIXI.Sprite(coins[0]);
		s.anchor.set(0.5);
		s.scale.set(BOARD_ART_DOT);
		s.visible = false;
		// seeded by index: each reel throws the same, mirrored on odd reels
		const a = ((i * 37) % 11) / 11;
		const b = ((i * 53) % 13) / 13;
		const side = (i % 2 ? 1 : -1) * (props.reel % 2 ? -1 : 1);
		return { s, x0: cx + side * RW * 0.16 * a, vx: side * (30 + 230 * a), vy: -(330 + 330 * b), turn: i, spin: side * (11 + 8 * a), delay: (i % 4) * 0.03 };
	});
	const partyLayer = new PIXI.Container();
	partyLayer.addChild(...party.map((p) => p.s));

	const fx = new PIXI.Graphics();
	/** the flash of a cell turning to gold, behind the chest */
	const paving = new PIXI.Graphics();
	const frame = new PIXI.Graphics();
	const grade = multiplierGrade(props.multiplier);
	const { plate } = makeMultiplierPlate(props.multiplier, [0, 1, 2].map((i) => tex(`hhMultPlate${i}`)));
	// in the panel of the middle cell, under the open chest
	plate.position.set(cx, onDot((Math.floor(rows / 2) + 0.5) * H));
	// ── 12-02 the person over the reel ──
	const PEOPLE = slashPeopleOn();
	const who = blue ? 'rival' : 'driver';
	const figFrames = sheet(blue ? 'hhCastBigRival' : 'hhCastBigDriver');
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

	stage.addChild(...tiles.map((t) => t.c), ...niche, paving, chest, carShadow, carEdge, car, figShadow, fig, ...burn, fx, blow);

	/** the opening from the blow on: drawing, frames at 60 fps; the last one stays */
	const OPENING = [[2, 5], [1, 3], [4, 4], [5, 3], [6, 3], [7, 4], [8, 1]] as const;
	const drawingAt = (steps: readonly (readonly [number, number])[], at: number) => {
		let left = at;
		for (const [drawing, frames] of steps) if ((left -= frames) < 0) return drawing;
		return steps[steps.length - 1][0];
	};
	/** the ten drawings of the swinging lock, once between the reel's growth and the blow */
	const LOCK_FPS = 10 / (S.cut - S.doorsOpen);

	let finished = false;
	let cutSound = false;
	let flipSound = false;
	let doorSound = false;
	let startleSound = false;
	let flagged = false;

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
		if (t >= S.doorsOpen && t < launchEnd) texture = launch[carLaunchStepAt(t - S.doorsOpen, CAR_SHEET.holds, blue ? CAR_SHEET.rivalSequence : CAR_SHEET.sequence).drawing] ?? rest;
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
			const ft = figFrames[drawing] ?? figFrames[0];
			const P = SLASH_PEOPLE;
			const a = 1 - clamp01((t - (S.multiplier + P.fadeStart)) / P.fade);
			if (ft) {
				const an = ft.defaultAnchor ?? { x: 0.5, y: 1 };
				// one scale for every drawing: the rest drawing's height (a raised flag must not shrink her)
				const kk = (RH * P.height) / (figFrames[0]?.height ?? ft.height);
				const breathe = 1 + P.breathe.amp * Math.sin((wall * 2 * Math.PI) / P.breathe.period);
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

		// the chest: comes up from its cell as the reel grows, its lock swings while the blow is raised, then it
		// goes down under it, up, and stays open
		chest.position.set(cx, onDot(landedY + (LINE_Y - landedY) * smooth(clamp01(t / S.expand))));
		if (k >= 0) chest.texture = chestCels[drawingAt(OPENING, k * 60)];
		else if (t >= S.doorsOpen) chest.texture = lockCels[Math.floor((t - S.doorsOpen) * LOCK_FPS) % lockCels.length];
		const hit = Math.floor((k * 60) / 2);
		blow.visible = hit >= 0 && hit < blowCels.length;
		if (blow.visible) blow.texture = blowCels[hit];

		// a flash on the blow
		fx.clear();
		let fl = 0;
		if (k >= -S.flashIn && k < S.flashOut) fl = k < 0 ? 1 + k / S.flashIn : 1 - k / S.flashOut;
		if (fl > 0) fx.rect(reel.x, 0, RW, RH).fill({ color: 0xffffff, alpha: clamp01(fl) * 0.8 });
		// the niche turns to gold from the chest outwards, a cell every 4 frames, each with a flash of its own
		paving.clear();
		niche.forEach((piece, i) => {
			const since = (t - S.multiplier) * 60 + 14 - 4 * Math.abs(i - 1);
			piece.visible = since < 0;
			if (since >= 0 && since < 5) paving.rect(reel.x, i * H, RW, H).fill({ color: GOLD_LIGHT, alpha: since < 2 ? 1 : 0.5 });
		});

		// coins leap out of the chest (out of the reel's clip: they fly over its edge) and are gone before the plate
		party.forEach((p) => {
			const u = k - p.delay;
			p.s.visible = u >= 0 && u < 0.85;
			if (!p.s.visible) return;
			p.s.texture = coins[(((p.turn + Math.floor(p.spin * u)) % 8) + 8) % 8];
			p.s.position.set(onDot(p.x0 + p.vx * u), onDot(LINE_Y + p.vy * u + 0.5 * 1500 * u * u));
		});

		// reel frame
		frame.clear();
		frame.rect(r.x + 3, r.y + 3, r.width - 6, r.height - 6).stroke({ width: 6, color: UI_COLORS.ink });
		frame.rect(r.x + 7, r.y + 7, r.width - 14, r.height - 14).stroke({ width: 3, color: UI_COLORS.gold });

		// result: the plate slams onto the middle cell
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
