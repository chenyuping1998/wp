<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { REF_TIMING } from '../game/refTiming';
	import { duelSpeed } from '../game/timeScale';
	import { UI_COLORS } from '../game/palette';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { reelCenterX, rowCenterY, SYMBOL_HEIGHT } from '../game/constants';
	import {
		DUEL_FPS,
		DUEL_REEL,
		DUEL_TIME,
		DUEL_STRIKE_HOLD,
		DUEL_FALL_HOLD,
		DUEL_CUT_FRAME,
		DUEL_TRACK,
		DUEL_STAGE,
		DUEL_ACTIONS,
		duelDrawingAt,
		duelDuration,
		type DuelWinner,
	} from '../game/duelTimeline';
	import { createStage, reelRect, clamp01, smooth, punch, multiplierGrade } from '../game/featureStage';

	/**
	 * DUEL (duelReel VS, expanded): the approved offline render
	 * (new-games/bounty-blade/art/2026-11-13-duel-frames/review/build_duel.py)
	 * reproduced in pixi, at 1x (the art is 2x: DUEL_REEL.artScale). Every
	 * number comes from duelTimeline.ts; t = 0 is the moment the cell starts
	 * to grow, after a 0.2 s swirl on the cell.
	 *
	 *   0.00  the cell grows into the whole reel (0.22 s): ronin above, rival
	 *         below, the stand-off close-ups swaying
	 *   0.40  both multipliers slam in (the lower one 0.08 s later)
	 *   1.20  reel-wide white flash: the cut from close-ups to full figures
	 *   1.25  the winner's strike; the loser stands on drawing 1
	 *   cut   the blade is free (drawing 8): slash arc, cut line, shake, the
	 *         loser falls on twos and his multiplier fades
	 *   +20f  after the fall: the winner portrait slides up over the reel with
	 *         his multiplier, holds 1.9 s
	 *
	 * The winner may break out of the reel sideways (the camera follows only
	 * DUEL_TRACK of his lunge), never into the other half. Turbo plays the
	 * whole thing at REF_TIMING.duel.turboSpeed (1.8x since 2026-11-15).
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
	const assets = app.stateApp.loadedAssets ?? {};

	const speed = duelSpeed();
	const SWIRL = REF_TIMING.duel.swirl;
	// The action sheets declare `scale: "2"` in their meta, so pixi already
	// loads them at resolution 2: their frames measure in 1x units and are drawn
	// at scale 1. The four stills are plain 2x images, sized explicitly below.
	const S = 1;
	void DUEL_REEL.artScale;
	const RW = DUEL_REEL.width;
	const RH = DUEL_REEL.height;
	const HALF = RH / 2;
	const FPS = DUEL_FPS;
	const T = DUEL_TIME;
	const tCut = T.strike + DUEL_CUT_FRAME / FPS;
	const fallFrames = DUEL_FALL_HOLD.reduce((a, b) => a + b, 0);
	const tPort = tCut + (fallFrames + T.portraitDelayFrames) / FPS;
	const tEnd = duelDuration();

	const reel = reelRect(props.reel);
	const x0 = reel.x;
	const cx = reelCenterX(props.reel);
	const cell = { y: rowCenterY(props.row) - SYMBOL_HEIGHT / 2, h: SYMBOL_HEIGHT };

	const action = DUEL_ACTIONS[props.winner];
	const sheetKey: Record<string, string> = {
		ronin_strike: 'bbDuelRoninStrike',
		rival_strike: 'bbDuelRivalStrike',
		ronin_falls: 'bbDuelRoninFalls',
		rival_falls: 'bbDuelRivalFalls',
	};
	const frames = (name: string) => ((assets[sheetKey[name]] as PIXI.Texture[] | undefined) ?? []) as PIXI.Texture[];
	const strikeFrames = frames(action.strike);
	const fallFrames_ = frames(action.fall);
	const tex = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;

	// The camera follows DUEL_TRACK of the lunge: per drawing, the figure's
	// centre relative to its anchor (stage px at 1x), smoothed over five drawings
	// like the offline render's `centres`.
	const centreOffsets = (() => {
		const raw = strikeFrames.map((texture) => {
			const ax = texture.defaultAnchor?.x ?? 0.5;
			return (0.5 - ax) * texture.frame.width * S;
		});
		if (raw.length === 0) return [0];
		const pad = [raw[0], raw[0], ...raw, raw[raw.length - 1], raw[raw.length - 1]];
		return raw.map((_, i) => (pad[i] + pad[i + 1] + pad[i + 2] + pad[i + 3] + pad[i + 4]) / 5);
	})();
	const anchorX = (wi: number) => {
		const d = centreOffsets[Math.min(wi, centreOffsets.length - 1)] ?? 0;
		return cx - (DUEL_TRACK * d + (1 - DUEL_TRACK) * centreOffsets[0]);
	};

	const winnerTop = props.winner === 'top';
	const topMult = winnerTop ? props.multiplier : props.loserMultiplier;
	const botMult = winnerTop ? props.loserMultiplier : props.multiplier;
	const wTop = winnerTop ? 0 : HALF;
	const lTop = winnerTop ? HALF : 0;

	// ── display objects (stage = board units; the shake moves `stage`) ───────
	const stage = new PIXI.Container();
	const bg = new PIXI.Graphics();
	const swirl = new PIXI.Graphics();

	const standTop = new PIXI.Sprite(tex('bbStandoffRonin'));
	const standBot = new PIXI.Sprite(tex('bbStandoffRival'));
	const standTopMask = new PIXI.Graphics();
	const standBotMask = new PIXI.Graphics();
	standTop.mask = standTopMask;
	standBot.mask = standBotMask;

	const loser = new PIXI.Sprite(fallFrames_[0] ?? PIXI.Texture.EMPTY);
	const loserMask = new PIXI.Graphics();
	loser.mask = loserMask;
	const winnerSprite = new PIXI.Sprite(strikeFrames[0] ?? PIXI.Texture.EMPTY);
	const winnerMask = new PIXI.Graphics();
	winnerSprite.mask = winnerMask;

	const portrait = new PIXI.Sprite(tex(action.portrait === 'victory_ronin' ? 'bbVictoryRonin' : 'bbVictoryRival'));
	const portraitMask = new PIXI.Graphics();
	portrait.mask = portraitMask;
	const portraitBg = new PIXI.Graphics();

	const lines = new PIXI.Graphics();
	const slash = new PIXI.Graphics();
	const flash = new PIXI.Graphics();

	const numberStyle = (size: number, multiplier: number) =>
		new PIXI.TextStyle({
			fontFamily: DISPLAY_FONT,
			fontWeight: DISPLAY_FONT_WEIGHT,
			fontSize: size * (1 + 0.08 * multiplierGrade(multiplier)),
			fill: multiplierGrade(multiplier) >= 3 ? 0xffc93a : UI_COLORS.vermilion,
			stroke: { color: UI_COLORS.paper, width: Math.max(4, size / 12), join: 'round' },
		});
	const numTop = new PIXI.Text({ text: `${topMult}x`, style: numberStyle(62, topMult) });
	const numBot = new PIXI.Text({ text: `${botMult}x`, style: numberStyle(62, botMult) });
	const numWin = new PIXI.Text({ text: `${props.multiplier}x`, style: numberStyle(105, props.multiplier) });
	for (const n of [numTop, numBot, numWin]) n.anchor.set(0.5);
	// A multiplier never covers a face: the stand-off numbers sit in their corner
	// (ronin top-right of his half, rival top-left of his) and are never wider
	// than NUMBER_MAX_WIDTH of the reel; "100x" / "200x" shrink to fit.
	const NUMBER_MAX_WIDTH = 0.46;
	// Each number stands on its own small ink plate, so no digit touches the
	// figure art behind it (self-check 2026-11-14 H4). The plate is counted in
	// the 46 % width limit: number + plate together stay inside it.
	const PLATE_PAD = { x: 14, y: 6 };
	const fitTop = Math.min(1, (NUMBER_MAX_WIDTH * RW) / Math.max(1, numTop.width + PLATE_PAD.x * 2));
	const fitBot = Math.min(1, (NUMBER_MAX_WIDTH * RW) / Math.max(1, numBot.width + PLATE_PAD.x * 2));
	const plateTop = new PIXI.Graphics();
	const plateBot = new PIXI.Graphics();
	const plateWin = new PIXI.Graphics();
	/** the plate under a number, at the number's current size, place and alpha */
	const drawPlate = (g: PIXI.Graphics, n: PIXI.Text) => {
		g.visible = n.visible && n.alpha > 0.01;
		if (!g.visible) return;
		const k = Math.abs(n.scale.x);
		// the text's box carries the stroke and line gap: the plate hugs the glyphs
		const w = n.width + PLATE_PAD.x * 2 * k;
		const h = n.height * 0.78 + PLATE_PAD.y * 2 * k;
		const r = Math.min(h / 2, 12 * k);
		g.clear();
		g.roundRect(n.x - w / 2, n.y - h / 2, w, h, r).fill({ color: UI_COLORS.ink, alpha: 0.86 });
		g.roundRect(n.x - w / 2, n.y - h / 2, w, h, r).stroke({ width: Math.max(1.5, 3 * k), color: UI_COLORS.gold, alpha: 0.9 });
		g.alpha = n.alpha;
	};

	stage.addChild(
		bg,
		standTop,
		standTopMask,
		standBot,
		standBotMask,
		loser,
		loserMask,
		winnerSprite,
		winnerMask,
		portraitBg,
		portrait,
		portraitMask,
		lines,
		plateTop,
		plateBot,
		plateWin,
		numTop,
		numBot,
		numWin,
		slash,
		flash,
	);

	// stand-off close-ups: cover the half, swaying (DUEL_STAGE.sway)
	const placeStandoff = (sprite: PIXI.Sprite, top: number, t: number, phase: number) => {
		const texture = sprite.texture;
		const s = Math.max(RW / texture.width, HALF / texture.height);
		const ox = (RW - texture.width * s) / 2;
		const sh = DUEL_STAGE.sway.shear * Math.sin((2 * Math.PI * t) / DUEL_STAGE.sway.shearPeriod + phase);
		const br = 1 + DUEL_STAGE.sway.breathe * Math.sin((2 * Math.PI * t) / DUEL_STAGE.sway.breathePeriod);
		const hgt = texture.height * s;
		sprite.setFromMatrix(new PIXI.Matrix(s, 0, sh * s, s * br, x0 + ox - sh * hgt, top - (br - 1) * hgt));
	};

	const rectMask = (g: PIXI.Graphics, x: number, y: number, w: number, h: number) => {
		g.clear();
		g.rect(x, y, Math.max(0, w), Math.max(0, h)).fill(0xffffff);
	};

	let finished = false;
	let flashSound = false;
	let multSound = false;
	// the remaining cue beats on the duel's own clock (turbo plays it at
	// duelSpeed(): the draw and the fall are dropped there, AUDIO_MAP_1114 §4)
	const turboCues = speed > 1;
	const cues: { at: number; name: 'duel_expand' | 'sword_draw' | 'sword_cut' | 'duel_fall' | 'duel_winner'; volume: number; done: boolean }[] = [
		{ at: 0, name: 'duel_expand', volume: 0.9, done: false },
		{ at: T.strike, name: 'sword_draw', volume: 0.85, done: turboCues },
		// the cut file bites 0.10 s in
		{ at: tCut - 0.1, name: 'sword_cut', volume: 1, done: false },
		// the body lands 0.30 s into the file, about 0.8 s after the cut
		{ at: tCut + 0.5, name: 'duel_fall', volume: 0.9, done: turboCues },
		{ at: tPort, name: 'duel_winner', volume: 0.9, done: false },
	];

	const root = createStage((wall) => {
		const t = wall * speed - SWIRL;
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
		const port = smooth((t - tPort) / T.portraitIn);

		// halves' grounds, then the winner's ground rising from the bottom
		bg.clear();
		if (port < 1) {
			bg.rect(x0, yTop, RW, Math.max(0, HALF - yTop)).fill(0x344680);
			bg.rect(x0, Math.max(HALF, yTop), RW, Math.max(0, yBot - Math.max(HALF, yTop))).fill(0x4e7654);
		}
		if (port > 0) bg.rect(x0, RH - RH * port, RW, RH * port).fill(0x344680);

		// shake on the cut
		const k = (t - tCut) * FPS;
		if (k >= 0 && t - tCut < T.cutShake) {
			stage.x = 4.5 * Math.exp(-k / 4) * Math.cos(k * 1.9);
			stage.y = -2 * Math.exp(-k / 4) * Math.sin(k * 1.7);
		} else {
			stage.x = 0;
			stage.y = 0;
		}

		// stand-off close-ups until just after the flash
		const standing = t < T.flash + T.flashIn;
		standTop.visible = standing;
		standBot.visible = standing;
		if (standing) {
			placeStandoff(standTop, 0, t, 0);
			placeStandoff(standBot, HALF, t, 1.3);
			rectMask(standTopMask, x0, Math.max(0, yTop), RW, Math.min(HALF, yBot) - Math.max(0, yTop));
			rectMask(standBotMask, x0, Math.max(HALF, yTop), RW, Math.min(RH, yBot) - Math.max(HALF, yTop));
		}

		// full figures from the flash to the portrait
		const fighting = !standing && port < 1;
		loser.visible = fighting;
		winnerSprite.visible = fighting;
		if (fighting) {
			// loser: drawing 1 until the cut, the fall on twos, then sinks out of his half
			const nf = Math.floor((t - tCut) * FPS);
			const li = nf < 0 ? 0 : duelDrawingAt(DUEL_FALL_HOLD, nf);
			const sink = smooth((t - (tCut + fallFrames / FPS)) / T.loserSink);
			loser.texture = fallFrames_[Math.min(li, fallFrames_.length - 1)] ?? PIXI.Texture.EMPTY;
			loser.anchor.copyFrom(loser.texture.defaultAnchor ?? { x: 0.5, y: 1 });
			loser.scale.set(S);
			loser.x = cx;
			loser.y = lTop + HALF * DUEL_STAGE.groundY + sink * HALF * 0.9;
			loser.alpha = 1 - 0.6 * sink;
			rectMask(loserMask, x0, lTop, RW, HALF);

			// winner: may break out of the reel sideways, never into the other half
			const ns = Math.floor((t - T.strike) * FPS);
			const wi = duelDrawingAt(DUEL_STRIKE_HOLD, Math.max(ns, 0));
			winnerSprite.texture = strikeFrames[Math.min(wi, strikeFrames.length - 1)] ?? PIXI.Texture.EMPTY;
			winnerSprite.anchor.copyFrom(winnerSprite.texture.defaultAnchor ?? { x: 0.5, y: 1 });
			winnerSprite.scale.set(S);
			let overshoot = 0;
			if (wi === 12) {
				const kk = ns - DUEL_STRIKE_HOLD.slice(0, 12).reduce((a, b) => a + b, 0);
				const o = DUEL_STAGE.overshoot;
				overshoot = o.px * S * Math.exp(-kk / o.decay) * Math.cos(kk * o.omega) * (winnerTop ? 1 : -1);
			}
			winnerSprite.x = anchorX(wi) + overshoot;
			winnerSprite.y = wTop + HALF * DUEL_STAGE.groundY;
			winnerSprite.alpha = 1 - port;
			rectMask(winnerMask, x0 - 150, wTop, RW + 300, HALF);
		}

		// winner portrait slides up over the whole reel
		portrait.visible = port > 0;
		portraitBg.clear();
		if (port > 0) {
			const texture = portrait.texture;
			const s = (RW + 75) / texture.width;
			const slide = (1 - port) * 80;
			const sh = 0.006 * Math.sin((2 * Math.PI * t) / 2.2);
			const h = texture.height * s;
			portrait.setFromMatrix(new PIXI.Matrix(s, 0, sh * s, s, x0 + (RW - texture.width * s) / 2 - sh * h, RH - h + 7 + slide));
			rectMask(portraitMask, x0, 0, RW, RH);
		}

		// frame: ink outer line, vermilion inner line (gold once the portrait is up), the split
		lines.clear();
		const col = port > 0.5 ? UI_COLORS.gold : UI_COLORS.vermilion;
		lines.rect(x0 + 4, yTop + 4, RW - 8, yBot - yTop - 8).stroke({ width: 8, color: UI_COLORS.ink });
		lines.rect(x0 + 8.5, yTop + 8.5, RW - 17, yBot - yTop - 17).stroke({ width: 5, color: col });
		if (port < 1 && grow >= 1) {
			lines.moveTo(x0, HALF).lineTo(x0 + RW, HALF).stroke({ width: 9, color: UI_COLORS.ink });
			lines.moveTo(x0, HALF).lineTo(x0 + RW, HALF).stroke({ width: 4.5, color: UI_COLORS.vermilion });
		}

		// numbers: both from +0.40, the loser's fades from the cut, the winner's into the portrait
		const showNums = t >= T.multipliers && port < 1;
		numTop.visible = showNums;
		numBot.visible = showNums;
		if (showNums) {
			if (!multSound) {
				multSound = true;
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'duel_multiplier', volume: 0.9 });
			}
			const loseFade = t < tCut ? 1 : Math.max(0, 1 - (t - tCut) / T.loserMultiplierFade);
			numTop.scale.set(fitTop * Math.max(0.01, punch(t - T.multipliers, T.multiplierPunch)));
			numBot.scale.set(fitBot * Math.max(0.01, punch(t - T.multipliers - T.multiplierStagger, T.multiplierPunch)));
			numTop.alpha = winnerTop ? 1 - port : loseFade;
			numBot.alpha = winnerTop ? loseFade : 1 - port;
			// the render's spots (0.74 / 0.26 of the reel), kept inside the reel
			// for wide numbers (Saira is wider than the render's Impact)
			const inside = (x: number, w: number) => Math.min(Math.max(x, x0 + 8 + w / 2), x0 + RW - 8 - w / 2);
			numTop.x = inside(x0 + RW * 0.74, numTop.width + PLATE_PAD.x * 2 * Math.abs(numTop.scale.x));
			numTop.y = 12 + (numTop.height / Math.max(0.01, numTop.scale.y)) * fitTop * 0.5;
			numBot.x = inside(x0 + RW * 0.26, numBot.width + PLATE_PAD.x * 2 * Math.abs(numBot.scale.x));
			numBot.y = HALF + 12 + (numBot.height / Math.max(0.01, numBot.scale.y)) * fitBot * 0.5;
		}
		numWin.visible = port > 0;
		if (port > 0) {
			numWin.scale.set(Math.max(0.01, punch(t - tPort - T.portraitMultiplierDelay, T.portraitMultiplierPunch)));
			numWin.x = cx;
			numWin.y = 85;
		}
		drawPlate(plateTop, numTop);
		drawPlate(plateBot, numBot);
		drawPlate(plateWin, numWin);

		// slash arc over the winner's half and the cut line across the loser's
		slash.clear();
		if (k >= 0 && k < T.slashFrames && port < 1) {
			const fade = Math.max(0, 1 - k / T.slashFrames) ** 1.3;
			const sweep = Math.min(1, (k + 1) / 4);
			const wy = wTop + HALF * 0.42;
			const ly = lTop + HALF * 0.45;
			// the render's cv2.ellipse: semi-axes RW x 0.95 and 60 (1x), y down
			const rx = RW * 0.95;
			const ry = 60;
			const from = winnerTop ? (200 * Math.PI) / 180 : ((340 - 140 * sweep) * Math.PI) / 180;
			const to = winnerTop ? ((200 + 140 * sweep) * Math.PI) / 180 : (340 * Math.PI) / 180;
			const steps = 24;
			for (let i = 0; i <= steps; i++) {
				const a = from + ((to - from) * i) / steps;
				const px = cx + rx * Math.cos(a);
				const py = wy + ry * Math.sin(a);
				if (i === 0) slash.moveTo(px, py);
				else slash.lineTo(px, py);
			}
			slash.stroke({ width: 11, color: 0xffffff, alpha: fade });
			slash.moveTo(x0 + 10, ly + 35).lineTo(x0 + RW - 10, ly - 35).stroke({ width: 5, color: 0xffffff, alpha: fade });
		}

		// white flashes: the reel-wide cut at 1.2 s, a short one on the blade
		let fl = 0;
		if (t >= T.flash - T.flashIn && t < T.flash + T.flashOut) fl = 1 - Math.abs(t - (T.flash + 0.02)) / 0.1;
		if (t - tCut >= 0 && t - tCut < T.cutFlash) fl = Math.max(fl, 0.55);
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
	root.addChild(swirl, stage);
	root.zIndex = 2;
</script>
