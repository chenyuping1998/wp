<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { UI_COLORS } from '../game/palette';
	import { reelCenterX, rowCenterY, BOARD_SIZES } from '../game/constants';
	import type { Position } from '../game/types';
	import {
		VOLLEY_FPS,
		VOLLEY_TIME,
		VOLLEY_TIME_TURBO,
		VOLLEY_TURBO_RATE,
		VOLLEY_THROW,
		VOLLEY_THROW_LEAN,
		VOLLEY_STAGE,
		volleyInDrawingAt,
		volleyThrowDrawingAt,
		volleyThrowAt,
		volleyDuration,
	} from '../game/volleyTimeline';
	import { createStage, growRect, reelRect, clamp01, punch, multiplierText, multiplierGrade } from '../game/featureStage';
	import { createFlameFrame } from '../game/flameFrame';

	/**
	 * VOLLEY (fireReel, SPEC §0 ① / §2.2) on the kunoichi drawings
	 * (sprites/bountyBlade/volley) and the timing of game/volleyTimeline.ts.
	 * t = 0 is the moment the FIRE cell starts to grow (0.2 s after the reels
	 * stop: `lead`):
	 *
	 *   0      the cell grows into the whole reel, she rises (volley_in)
	 *   0.6    flame frame round the reel (fx/flame loop)
	 *   1.37   the multiplier slams onto its tag plate (turbo 0.95)
	 *   +1.0   first throw, then one every 0.4 s (turbo 0.3), right / left hand
	 *          in turn; each blade flies to its cell IN THE BOOK'S ORDER, the cell
	 *          bursts (impact star + splinters) and becomes WILD (onHit)
	 *   +0.4   after the last hit: done, the lines are drawn
	 *
	 * The reel stays expanded on the ready stance, breathing, until the next spin.
	 */
	type Props = {
		reel: number;
		row: number;
		multiplier: number;
		wilds: Position[];
		onHit: (position: Position) => void;
		ondone: () => void;
	};
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();
	const assets = (app.stateApp.loadedAssets ?? {}) as Record<string, unknown>;

	const turbo = stateBet.isTurbo;
	const T = turbo ? VOLLEY_TIME_TURBO : VOLLEY_TIME;
	const LEAD = turbo ? 0.1 : 0.2;
	const tMult = T.expand + T.multiplier;
	const hitAt = (i: number) => volleyThrowAt(i, turbo) + T.flight;
	const tEnd = volleyDuration(props.wilds.length, turbo);

	const rect = reelRect(props.reel);
	const cx = reelCenterX(props.reel);
	const groundY = BOARD_SIZES.height * VOLLEY_STAGE.groundY;

	const sheet = (key: string) => ((assets[key] as PIXI.Texture[] | undefined) ?? []) as PIXI.Texture[];
	const inFrames = sheet('bbVolleyIn');
	const throwFrames = { right: sheet('bbVolleyThrowRight'), left: sheet('bbVolleyThrowLeft') };
	const tex = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;

	// ── display objects ──────────────────────────────────────────────────────
	const bg = new PIXI.Graphics();
	const figureMask = new PIXI.Graphics();
	const figure = new PIXI.Sprite(inFrames[0] ?? PIXI.Texture.EMPTY);
	figure.mask = figureMask;
	const flame = createFlameFrame(assets);
	const plate = new PIXI.Sprite(tex('bbTagPlate'));
	plate.anchor.set(0.5);
	const mult = multiplierText(props.multiplier, 56);
	// the number stays inside its plate (never spills onto the figure)
	const multFit = Math.min(1, (rect.width * 0.86 * 0.72) / Math.max(1, mult.width));
	const blades = new PIXI.Container();
	const bursts = new PIXI.Container();
	const lines = new PIXI.Graphics();

	let hits = 0;
	let throwsHeard = 0;
	let finished = false;
	let soundMult = false;
	let soundExpand = false;
	const bladeSprites = props.wilds.map(() => {
		const s = new PIXI.Sprite(tex('bbKunaiSide'));
		s.anchor.set(0.5);
		const k = VOLLEY_STAGE.bladeLength / Math.max(1, s.texture.width);
		s.scale.set(k);
		s.visible = false;
		blades.addChild(s);
		return s;
	});
	const splinterKeys = [0, 1, 2, 3, 4, 5].map((i) => `bbSplinter${i}`);
	const burstSprites = props.wilds.map((_, i) => {
		const c = new PIXI.Container();
		const star = new PIXI.Sprite(tex('bbImpactStar'));
		star.anchor.set(0.5);
		c.addChild(star);
		for (let k = 0; k < 4; k++) {
			const sp = new PIXI.Sprite(tex(splinterKeys[(i + k) % 6]));
			sp.anchor.set(0.5);
			sp.scale.set(0.35);
			c.addChild(sp);
		}
		c.visible = false;
		bursts.addChild(c);
		return c;
	});

	/** throw i's hand position (the right hand is on the viewer's left) */
	const sideOf = (i: number) => (i % 2 === 0 ? 'right' : 'left') as 'right' | 'left';
	const handOf = (i: number) => {
		const h = VOLLEY_THROW[sideOf(i)].hand;
		return { x: cx + h.x, y: groundY + h.y };
	};

	const root = createStage((wall) => {
		const t = wall - LEAD;
		root.visible = t >= 0;
		if (t < 0) return;
		if (!soundExpand) {
			soundExpand = true;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'volley_expand', volume: 0.9 });
		}
		const grow = clamp01(t / T.expand);
		const r = growRect(props.reel, props.row, grow);

		// one backdrop for the single figure: flat indigo, a slightly darker
		// ground band from her feet (the ground line) to the bottom of the reel
		bg.clear();
		bg.rect(r.x, r.y, r.width, r.height).fill(0x2b3a67);
		if (r.y + r.height > groundY) bg.rect(r.x, Math.max(groundY, r.y), r.width, r.y + r.height - Math.max(groundY, r.y)).fill(0x222f56);
		figureMask.clear();
		figureMask.rect(r.x, r.y, r.width, r.height).fill(0xffffff);

		// the figure: entrance, then throws, then the ready stance breathing
		const frame = Math.floor(t * VOLLEY_FPS);
		let texture = inFrames[volleyInDrawingAt(frame, inFrames.length, turbo ? VOLLEY_TURBO_RATE : 1)] ?? PIXI.Texture.EMPTY;
		let lean = 0;
		for (let i = 0; i < props.wilds.length; i++) {
			const side = sideOf(i);
			const start = volleyThrowAt(i, turbo) - VOLLEY_THROW[side].lead / VOLLEY_FPS;
			if (t >= start) {
				const f = Math.floor((t - start) * VOLLEY_FPS);
				texture = throwFrames[side][volleyThrowDrawingAt(f, side)] ?? texture;
				const target = props.wilds[i];
				lean = VOLLEY_THROW_LEAN.px * Math.max(0, 1 - f / VOLLEY_THROW_LEAN.frames) * Math.sign(reelCenterX(target.reel) - cx || 1);
			}
		}
		if (t > tEnd && throwFrames.right[0]) texture = throwFrames.right[0];
		figure.texture = texture;
		figure.anchor.copyFrom(texture.defaultAnchor ?? { x: 0.5, y: 1 });
		const breathe = t > tEnd ? 1 + VOLLEY_STAGE.breathe.amount * Math.sin((2 * Math.PI * t) / VOLLEY_STAGE.breathe.period) : 1;
		figure.scale.set(1, breathe);
		figure.x = cx + lean;
		figure.y = groundY + (1 - grow) * 60;
		figure.alpha = grow;

		// flame frame
		flame.draw(r, t, clamp01((t - T.flameFrame) / 0.2), 1 + 0.25 * multiplierGrade(props.multiplier));

		// multiplier on its tag plate (never on the figure)
		const pm = punch(t - tMult, T.multiplierPunch);
		plate.visible = pm > 0;
		mult.visible = pm > 0;
		plate.x = mult.x = cx;
		plate.y = mult.y = BOARD_SIZES.height * VOLLEY_STAGE.multiplierY;
		plate.width = rect.width * 0.86;
		plate.height = (plate.width * plate.texture.height) / Math.max(1, plate.texture.width);
		mult.scale.set(multFit * Math.max(0.01, pm));
		if (pm > 0 && !soundMult) {
			soundMult = true;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'volley_multiplier', volume: 0.9 });
			if (multiplierGrade(props.multiplier) >= 2) context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.6 });
		}

		// blades in flight and the bursts where they land
		lines.clear();
		props.wilds.forEach((target, i) => {
			const start = volleyThrowAt(i, turbo);
			const end = hitAt(i);
			const from = handOf(i);
			const tx = reelCenterX(target.reel);
			const ty = rowCenterY(target.row);
			const blade = bladeSprites[i];
			blade.visible = t >= start && t < end;
			if (t >= start && i >= throwsHeard) {
				throwsHeard = i + 1;
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'kunai_throw', volume: 0.7 });
			}
			if (blade.visible) {
				const p = (t - start) / (end - start);
				blade.x = from.x + (tx - from.x) * p;
				blade.y = from.y + (ty - from.y) * p;
				blade.rotation = Math.atan2(ty - from.y, tx - from.x);
				lines.moveTo(from.x + (tx - from.x) * Math.max(0, p - 0.35), from.y + (ty - from.y) * Math.max(0, p - 0.35)).lineTo(blade.x, blade.y).stroke({ width: 3, color: 0xffffff, alpha: 0.5 });
			}
			if (t >= end && i >= hits) {
				hits = i + 1;
				props.onHit(target);
				context.eventEmitter.broadcast({ type: 'soundCue', name: `kunai_hit_${(i % 3) + 1}` as 'kunai_hit_1', volume: 0.8 });
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'wild_pop', volume: 0.7, delay: 0.03 });
			}
			const burst = burstSprites[i];
			const k = (t - end) / T.burst / 2;
			burst.visible = k >= 0 && k < 1;
			if (burst.visible) {
				burst.x = tx;
				burst.y = ty;
				const [s0, s1] = VOLLEY_STAGE.impactScale;
				const star = burst.children[0];
				const s = k < 0.4 ? s0 + (s1 - s0) * (k / 0.4) : s1 * (1 - (k - 0.4) / 0.6);
				star.scale.set(Math.max(0, s) * 0.5);
				burst.children.slice(1).forEach((sp, n) => {
					const a = (n / 4) * Math.PI * 2 + i;
					sp.x = Math.cos(a) * 90 * k;
					sp.y = Math.sin(a) * 60 * k + 40 * k * k;
					sp.alpha = 1 - k;
					sp.rotation = a + k * 4;
				});
			}
		});

		if (t >= tEnd && !finished) {
			finished = true;
			props.ondone();
		}
	});

	root.addChild(bg, figureMask, figure, flame.view, plate, mult, lines, blades, bursts);
	root.zIndex = 1;
</script>
