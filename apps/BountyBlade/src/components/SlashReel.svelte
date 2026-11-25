<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { UI_COLORS } from '../game/palette';
	import { reelCenterX, BOARD_SIZES } from '../game/constants';
	import { SLASH_TIME, SLASH_TURBO_RATE, SLASH_STAGE } from '../game/slashTimeline';
	import { createStage, growRect, reelRect, clamp01, smooth, multiplierText, multiplierGrade } from '../game/featureStage';

	/**
	 * SLASH (duelReel KILL, expanded, SPEC §2.4) on the delivered stills
	 * (sprites/bountyBlade/slash) and the staging of game/slashTimeline.ts.
	 * t = 0 when the KILL cell starts to grow (`lead` after the reels stop for
	 * the first KILL of the board); turbo runs at SLASH_TURBO_RATE:
	 *
	 *   0      the cell grows; doors closed, the ronin's back rises from below
	 *   0.45   the doors slide apart onto the seated boss
	 *   1.15   the boss is startled (4 px jolt)
	 *   1.55   the cut: drawn-blade drawing, white flash, slash arc, shake
	 *   1.63   the boss slumps
	 *   2.42   the multiplier turns up from below onto its tag plate
	 *   +0.56  done: the next KILL starts
	 */
	type Props = { reel: number; row: number; multiplier: number; lead: number; ondone: () => void };
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();
	const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const tex = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;

	const rate = stateBet.isTurbo ? SLASH_TURBO_RATE : 1;
	const S = SLASH_TIME;
	const reel = reelRect(props.reel);
	const cx = reelCenterX(props.reel);
	const RH = BOARD_SIZES.height;
	const RW = reel.width;
	const mirror = SLASH_STAGE.mirrorOddReels && props.reel % 2 === 1 ? -1 : 1;

	const stage = new PIXI.Container();
	const clip = new PIXI.Graphics();
	stage.mask = clip;
	const room = new PIXI.Sprite(tex('bbSlashRoom'));
	room.anchor.set(0.5, 0);
	const boss = new PIXI.Sprite(tex('bbSlashBossCalm'));
	boss.anchor.set(0.5, 1);
	const doorL = new PIXI.Sprite(tex('bbSlashDoorLeft'));
	const doorR = new PIXI.Sprite(tex('bbSlashDoorRight'));
	doorL.anchor.set(1, 0);
	doorR.anchor.set(0, 0);
	const ronin = new PIXI.Sprite(tex('bbSlashRoninWait'));
	ronin.anchor.set(0.5, 1);
	const fx = new PIXI.Graphics();
	const frame = new PIXI.Graphics();
	const plate = new PIXI.Sprite(tex('bbTagPlate'));
	plate.anchor.set(0.5);
	const mult = multiplierText(props.multiplier, 56);
	// the number stays inside its plate (never spills onto the figures)
	const multFit = Math.min(1, (Math.min(SLASH_STAGE.multiplier.plateWidth, RW - 12) * 0.72) / Math.max(1, mult.width));
	const multMask = new PIXI.Graphics();
	mult.mask = multMask;
	stage.addChild(room, boss, doorL, doorR, ronin, fx);

	let finished = false;
	let cutSound = false;
	let flipSound = false;
	let doorSound = false;
	let startleSound = false;

	const root = createStage((wall) => {
		const t = (wall - props.lead) * rate;
		root.visible = t >= 0;
		if (t < 0) return;
		const r = growRect(props.reel, props.row, t / S.expand);
		clip.clear();
		clip.rect(r.x, r.y, r.width, r.height).fill(0xffffff);

		// shake on the cut
		const k = t - S.cut;
		stage.x = k >= 0 && k < S.shake ? 4 * Math.exp(-k * 14) * Math.cos(k * 90) : 0;

		room.scale.set(SLASH_STAGE.room.scale * mirror, SLASH_STAGE.room.scale);
		room.x = reel.x + RW * SLASH_STAGE.room.x;
		room.y = 0;

		// sound beats on the reel's own clock (turbo runs it at SLASH_TURBO_RATE);
		// the cut file bites 0.07 s in, so it starts at S.cut - 0.07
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
		const startled = t >= S.startled;
		const beaten = t >= S.beaten;
		boss.texture = tex(beaten ? 'bbSlashBossBeaten' : startled ? 'bbSlashBossStartled' : 'bbSlashBossCalm');
		boss.scale.set(SLASH_STAGE.boss.scale * mirror, SLASH_STAGE.boss.scale);
		const jolt = startled && t - S.startled < S.startledJolt ? -4 : 0;
		const drop = beaten ? smooth((t - S.beaten) / S.beatenDrop) * 10 : 0;
		boss.x = reel.x + RW * SLASH_STAGE.boss.x + jolt;
		boss.y = RH * SLASH_STAGE.boss.baseY + drop;

		const open = smooth((t - S.doorsOpen) / S.doorsDuration);
		const ds = SLASH_STAGE.door.scale;
		doorL.scale.set(ds);
		doorR.scale.set(ds);
		doorL.x = cx - (RW / 2) * open;
		doorR.x = cx + (RW / 2) * open;
		doorL.y = doorR.y = 0;

		const cut = t >= S.cut;
		const st = cut ? SLASH_STAGE.roninCut : SLASH_STAGE.roninWait;
		ronin.texture = tex(cut ? 'bbSlashRoninCut' : 'bbSlashRoninWait');
		ronin.scale.set(st.scale * mirror, st.scale);
		const rise = smooth(t / S.roninRise);
		ronin.x = reel.x + RW * (mirror < 0 ? 1 - st.x : st.x);
		ronin.y = RH * st.baseY + (1 - rise) * 160;

		// flash, then the slash arc (white with a vermilion edge)
		fx.clear();
		let fl = 0;
		if (k >= -S.flashIn && k < S.flashOut) fl = k < 0 ? 1 + k / S.flashIn : 1 - k / S.flashOut;
		if (fl > 0) fx.rect(reel.x, 0, RW, RH).fill({ color: 0xffffff, alpha: clamp01(fl) });
		if (k >= 0 && k < S.slashArc * 2) {
			const p = clamp01(k / S.slashArc);
			const fade = 1 - clamp01((k - S.slashArc) / S.slashArc);
			const a = SLASH_STAGE.arc;
			const fx0 = mirror < 0 ? 1 - a.from.x : a.from.x;
			const fx1 = mirror < 0 ? 1 - a.to.x : a.to.x;
			const x0 = reel.x + RW * fx0;
			const y0 = RH * a.from.y;
			const x1 = x0 + (reel.x + RW * fx1 - x0) * p;
			const y1 = y0 + (RH * a.to.y - y0) * p;
			fx.moveTo(x0, y0).lineTo(x1, y1).stroke({ width: 12, color: UI_COLORS.vermilion, alpha: fade });
			fx.moveTo(x0, y0).lineTo(x1, y1).stroke({ width: 6, color: 0xffffff, alpha: fade });
		}

		// reel frame
		frame.clear();
		frame.rect(r.x + 3, r.y + 3, r.width - 6, r.height - 6).stroke({ width: 6, color: UI_COLORS.ink });
		frame.rect(r.x + 7, r.y + 7, r.width - 14, r.height - 14).stroke({ width: 3, color: UI_COLORS.vermilion });

		// the multiplier turns up from below onto its tag plate
		const f = clamp01((t - S.multiplier) / S.multiplierFlip);
		plate.visible = mult.visible = f > 0;
		if (f > 0) {
			if (!flipSound) {
				flipSound = true;
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'slash_multiplier', volume: 0.9 });
				if (multiplierGrade(props.multiplier) >= 2) context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.6 });
			}
			const py = RH * SLASH_STAGE.multiplier.y;
			plate.width = Math.min(SLASH_STAGE.multiplier.plateWidth, RW - 12);
			plate.height = (plate.width * plate.texture.height) / Math.max(1, plate.texture.width);
			plate.x = mult.x = cx;
			plate.y = py;
			plate.scale.y = Math.abs(plate.scale.y) * Math.max(0.05, smooth(f));
			multMask.clear();
			multMask.rect(reel.x, py - plate.height, RW, plate.height * 2).fill(0xffffff);
			mult.y = py + (1 - smooth(f)) * 60;
			mult.scale.set(multFit, multFit * Math.max(0.05, smooth(f)));
		}

		if (t >= S.multiplier + S.next && !finished) {
			finished = true;
			props.ondone();
		}
	});
	root.addChild(stage, clip, frame, plate, multMask, mult);
	root.zIndex = 1;
</script>
