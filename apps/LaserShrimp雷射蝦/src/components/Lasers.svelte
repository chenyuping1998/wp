<script lang="ts" module>
	import type { LaserShot } from '../game/typesBookEvent';
	import type { Position } from '../game/types';
	import type { ShotStyle } from '../game/shotActing';

	export type EmitterEventLaser =
		| { type: 'laserFire'; shots: LaserShot[]; energy: Position[]; turbo: boolean; firstStyle: ShotStyle; onReveal: (shot: LaserShot) => void }
		| { type: 'factorBadgeDock'; key: string; turbo: boolean }
		| { type: 'beaconGate'; positions: Position[]; turbo: boolean }
		| { type: 'laserReset' };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { ColorMatrixFilter, Container as PixiContainer, Rectangle, Sprite as PixiSprite, Texture, type Graphics as PixiGraphics } from 'pixi.js';
	import { Container, Graphics, Sprite, Text, createContextParent, getContextApp, getContextParent } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { rig, muzzleOf, cellOnMain } from '../game/shrimpRig.svelte';
	import { cellKey } from '../game/stateGame.svelte';
	import { CELL_W, SYMBOL_ART, SYMBOL_SIZE } from '../game/constants';
	import { clamp01, ease, lerp, materialOf, playMotion, reducedMotion, samplePose, wildConversion } from '../game/motion';
	import { beamSpan, drawLaser, hitMaterial, LASER_CUT, LASER_END, LASER_FLIGHT, WILD_BEAM_COLOR, WILD_BEAM_CORE, type LaserFrame, type Point } from '../game/laserFx';
	import { drawFactorPlate, factorBadge, factorTextStyle } from '../game/factorBadge';
	import { accentSymbol, symbolActing } from '../game/symbolActing';
	import { animationTier } from '../game/animationTier';
	import { AMMO, ammoImpact, ammoTrace, echoReturn } from '../game/ammoFx';
	import { GAME_FONT } from '../game/fonts';

	type Tally = Point & { pop: number; scale: number; alpha: number; housing: number; factor: number; trail: Point[]; light: number; burst: number };
	const HOP_TOUCHDOWN = 270;
	const context = getContext();
	const app = getContextApp();
	const layer = new PixiContainer({ sortableChildren: true });
	getContextParent().addToParent(layer);
	const parent = createContextParent(layer);
	const strip = new PixiSprite(Texture.EMPTY);
	const sheet = app.stateApp.loadedAssets?.fxBeamStrip as Texture | undefined;
	const lanes = sheet ? [0, 1, 2].map((row) => new Texture({
		source: sheet.source, frame: new Rectangle(0, sheet.height * row / 3, sheet.width, sheet.height / 3),
	})) : [];
	strip.label = 'Laser refraction';
	strip.anchor.set(0, .5);
	strip.blendMode = 'add';
	strip.visible = false;
	parent.addToParent(strip);
	const bursts = new PixiContainer();
	bursts.zIndex = 1;
	parent.addToParent(bursts);
	const yellowFlash = new ColorMatrixFilter({ blendMode: 'add' });
	// The original cyan flashes store their brightness in the green channel.
	yellowFlash.matrix = [
		0, 1, 0, 0, 0,
		0, .88, 0, 0, 0,
		0, .06, 0, 0, 0,
		0, 0, 0, 1, 0,
	];
	const yellowFlashFilters = [yellowFlash];
	let beam = $state.raw<LaserFrame | null>(null);
	let ammo = $state.raw<LaserShot | null>(null);
	let extension = $state.raw<{ head: number; impact: number } | null>(null);
	let tally = $state<Tally | null>(null);
	let sources = $state.raw<Position[]>([]);
	let gate = $state<{ positions: Position[]; age: number; gap: number; travel: number } | null>(null);
	let resetToken = 0;
	const clear = () => {
		resetToken++;
		rig.lift = [0, 0];
		rig.recoil = [0, 0];
		rig.target = null;
		rig.squint = rig.reveal = rig.brace = rig.air = rig.lean = 0;
		rig.landing = -1;
		context.stateGame.shotPose = null;
		context.stateGame.flightKey = null;
		beam = tally = null;
		ammo = extension = null;
		sources = [];
		gate = null;
	};
	onDestroy(clear);
	onDestroy(() => { for (const texture of lanes) texture.destroy(); });
	onDestroy(() => yellowFlash.destroy());

	$effect(() => {
		if (!beam || beam.stage !== 'fire' || beam.age >= LASER_END || !lanes.length) {
			strip.visible = false;
			return;
		}
		const { from, to, age, wild, color, footprint } = beam;
		const { head, tail, power } = beamSpan(age);
		const dx = to.x - from.x;
		const dy = to.y - from.y;
		strip.texture = lanes[wild ? 2 : color === 0x7ed2ff ? 1 : 0];
		strip.tint = wild ? WILD_BEAM_CORE : 0xffffff;
		strip.position.set(from.x + dx * tail, from.y + dy * tail);
		strip.rotation = Math.atan2(dy, dx);
		strip.width = Math.max(0, head - tail) * Math.hypot(dx, dy);
		strip.height = footprint * (wild ? .32 : .26) * (.41 + .59 * power);
		strip.alpha = (wild ? .62 : .49) * power;
		strip.visible = head > tail;
	});

	const cue = (name: string, variant?: unknown) =>
		context.eventEmitter.broadcast({ type: 'soundCue', cue: name, variant });
	function atlas(key: string, columns: number, rows: number, fps: number, at: Point, scale: number, alpha: number, active: () => boolean, yellow = false) {
		const sheet = app.stateApp.loadedAssets?.[key] as Texture | undefined;
		if (!sheet) return;
		const size = sheet.width / columns;
		const frames = Array.from({ length: columns * rows }, (_, i) =>
			new Texture({ source: sheet.source, frame: new Rectangle((i % columns) * size, Math.floor(i / columns) * size, size, size) }),
		);
		const sprite = new PixiSprite(frames[0]);
		sprite.anchor.set(.5);
		sprite.position.set(at.x, at.y);
		sprite.scale.set(scale);
		sprite.blendMode = yellow ? 'normal' : 'add';
		if (yellow) sprite.filters = yellowFlashFilters;
		sprite.alpha = alpha;
		bursts.addChild(sprite);
		void playMotion(frames.length / fps * 1000, (age) => {
			sprite.texture = frames[Math.min(frames.length - 1, Math.floor(age * fps / 1000))];
		}, active).then(() => {
			if (!sprite.destroyed) sprite.destroy();
			for (const texture of frames) texture.destroy();
		});
	}

	function drawTally(shot: LaserShot, origin: Point, age: number, duration: number, wild: boolean): Tally {
		const board = context.stateGameDerived.boardLayout();
		const target = cellOnMain(shot);
		const from = { x: target.x + origin.x * board.scale, y: target.y + origin.y * board.scale };
		const badge = factorBadge(shot.multiplier);
		const dock = { x: target.x + (badge.x - CELL_W / 2) * board.scale, y: target.y + (badge.y - SYMBOL_SIZE * .5) * board.scale };
		const p = clamp01(age / duration);
		const show = wild ? .22 : .18;
		const up = ease(p / show);
		const left = board.x - board.width * board.scale / 2;
		const right = left + board.width * board.scale;
		const top = board.y - board.height * board.scale / 2;
		const margin = (badge.width * (.67 + badge.power * .40) + 8) * board.scale;
		const safeX = Math.min(right - margin, Math.max(left + margin, from.x));
		const safeY = Math.max(top + (31 + 12 * badge.power) * board.scale, from.y - 13 * board.scale);
		const path = (progress: number) => {
			const lift = ease(progress / show);
			const travel = ease((progress - .43) / .57);
			return {
				x: lerp(lerp(from.x, safeX, lift), dock.x, travel),
				y: Math.max(top + lerp(27, 20, travel) * board.scale,
					lerp(lerp(from.y, safeY, lift), dock.y, travel) - Math.sin(travel * Math.PI) * (wild ? 38 : 23) * board.scale),
			};
		};
		const settle = ease((p - .52) / .48);
		const light = Math.sin(Math.PI * clamp01((p - .40) / .59));
		return {
			...path(p), scale: board.scale, pop: lerp(1 + (.88 + .68 * badge.power) * up, 1, settle),
			alpha: ease(p / (wild ? .19 : .10)), housing: ease((p - .68) / .32),
			factor: shot.multiplier, trail: [path(p - .11), path(p - .064), path(p - .021)], light,
			burst: clamp01((p - .095) / .38),
		};
	}

	function drawTallyTrail(g: PixiGraphics) {
		if (!tally) return;
		const { x, y, trail: [a, b, c], light, scale, factor, burst } = tally;
		const { edge, shine, power, width } = factorBadge(factor);
		if (light > .015) {
			g.moveTo(a.x, a.y).quadraticCurveTo(b.x, b.y, c.x, c.y)
				.stroke({ color: edge, alpha: light * (.21 + power * .32), width: (8 + 10 * power) * scale, cap: 'round' });
			g.moveTo(b.x, b.y).lineTo(c.x, c.y)
				.stroke({ color: shine, alpha: light * (.40 + power * .39), width: (2 + 2 * power) * scale, cap: 'round' });
		}
		if (burst > 0 && burst < 1) {
			const flash = Math.sin(Math.PI * burst) * power;
			g.ellipse(x, y + 3 * scale, width * (.46 + burst * .24) * scale, (15 + 9 * burst) * scale)
				.fill({ color: edge, alpha: flash * .19 });
			for (let i = 0; i < Math.round(4 + power * 8); i++) {
				const side = i % 2 ? -1 : 1;
				const dx = side * (width * .38 + (12 + (i % 4) * 8) * ease(burst)) * scale;
				const dy = ((i % 5 - 2) * 8 - burst * 12) * scale;
				const length = side * (3 + i % 3 * 3) * scale;
				g.moveTo(x + dx, y + dy).lineTo(x + dx + length, y + dy - 4 * scale)
					.stroke({ color: i % 3 ? edge : shine, width: (1.6 + power) * scale, alpha: flash * .85, cap: 'round' });
			}
		}
	}

	async function fire(shot: LaserShot, index: number, style: ShotStyle, tier: 0 | 1 | 2, active: () => boolean, onReveal: (shot: LaserShot) => void) {
		const name = context.stateGame.board[shot.reel].reelState.symbols[shot.row].rawSymbol.name;
		context.stateGame.ammoLog = [...context.stateGame.ammoLog, shot.kind ?? 'standard'];
		const wild = shot.symbol === 'W' && name !== 'W';
		const clip = materialOf(name);
		const { spring, drag } = hitMaterial[name];
		const color = wild ? WILD_BEAM_COLOR : shot.kind ? AMMO[shot.kind].color : index % 2 ? 0x7ed2ff : 0x6cffdc;
		const extra = shot.extra ?? [];
		const special = shot.kind && shot.kind !== 'standard' ? shot.kind : undefined;
		const shotCue = (phase: 'Fire' | 'Impact') => special
			? cue(`ammo${phase}`, special)
			: cue(phase === 'Fire' ? 'fire' : 'impact', wild);
		const revealPrimary = () => {
			onReveal(shot);
			if (shot.released) cue('ammoRelease', 'magnet');
		};
		const revealExtra = (render?: (hit: LaserShot, conversion: boolean) => void) => {
			let newWild = false;
			for (const hit of extra) {
				const conversion = hit.symbol === 'W' && context.stateGame.board[hit.reel].reelState.symbols[hit.row].rawSymbol.name !== 'W';
				newWild ||= conversion;
				onReveal(hit);
				render?.(hit, conversion);
			}
			if (special) cue('ammoExtra', special);
			if (newWild) cue('wild');
			else if (!special) cue('impact', false);
		};
		if (reducedMotion()) {
			shotCue('Fire');
			await playMotion(55, () => {}, active);
			if (!active()) return;
			shotCue('Impact');
			revealPrimary();
			cue(wild ? 'wild' : 'factor', shot.multiplier);
			await playMotion(85, () => {}, active);
			if (!active()) return;
			if (extra.length) revealExtra();
			return;
		}
		ammo = shot.kind ? shot : null;
		const pistol = index % 2;
		const support = 1 - pistol;
		const key = cellKey(shot);
		const charge = tier === 2 ? 117 : tier === 1 ? 165 : index ? 365 : 430;
		const hop = style === 'hop';
		const lean = style === 'lean';
		let locked = false;
		rig.target = cellOnMain(shot);
		cue('charge', { overload: wild, duration: charge });
		await playMotion(charge, (age) => {
			const p = age / charge;
			const aim = ease((p - .10) / .81);
			rig.brace = hop ? 1.36 * Math.sin(Math.PI * clamp01(p / .59))
				: ease(p / .30) * (1 - .70 * ease((p - .30) / .57));
			rig.air = hop ? ease((p - .53) / .47) : 0;
			rig.lean = lean ? ease((p - .07) / .64) : 0;
			rig.lift[pistol] = aim;
			rig.squint = .85 * aim;
			rig.target = cellOnMain(shot);
			if (!locked && aim >= .94) {
				locked = true;
				cue('lockOn', wild);
			}
			const footprint = SYMBOL_SIZE * context.stateGameDerived.boardLayout().scale;
			beam = { from: muzzleOf(pistol), to: rig.target, footprint, age: age / charge, color, wild, stage: 'charge' };
		}, active);
		if (!active()) return;

		const rate = tier === 2 ? .45 : tier === 1 ? .64 : 1;
		const flight = LASER_FLIGHT * rate;
		const cut = LASER_CUT * rate;
		const end = LASER_END * rate;
		const recovery = wild ? 450 : 395;
		const gatherAt = Math.max(cut + 52 * rate, flight + (clip.apex * clip.duration - 192) * rate);
		const revealAt = wild ? gatherAt + 176 * rate : flight + clip.apex * clip.duration * rate;
		const tallyTime = (wild ? 960 : 710) * rate;
		const seatAt = wild ? revealAt + (wildConversion.contact ?? 320) * rate : flight + clip.landing * clip.duration * rate;
		const total = Math.max(revealAt + tallyTime, seatAt + recovery * rate);
		let hit = false;
		let tail = false;
		let gathering = false;
		let revealed = false;
		let read = false;
		let seated = false;
		let aftershock = false;
		let docked = false;
		let crest: Point | null = null;
		shotCue('Fire');
		await playMotion(total, (age) => {
			const target = cellOnMain(shot);
			const board = context.stateGameDerived.boardLayout();
			const footprint = SYMBOL_SIZE * board.scale;
			const elapsed = age / rate;
			const recoil = elapsed < 29 ? ease(elapsed / 29) : 1 - ease((elapsed - 29) / 133);
			const rebound = Math.sin(Math.PI * clamp01((elapsed - 103) / 159));
			rig.target = target;
			rig.air = hop ? 1 - ease((elapsed - 16) / (HOP_TOUCHDOWN - 16)) : 0;
			rig.lean = lean ? 1 - ease((elapsed - 91) / 244) : 0;
			const landing = (elapsed - HOP_TOUCHDOWN) / 260;
			rig.landing = hop && landing >= 0 && landing < 1 ? landing : -1;
			rig.brace = hop ? .94 * Math.sin(Math.PI * clamp01((elapsed - HOP_TOUCHDOWN + 40) / 142))
				: .30 * (1 - ease(elapsed / 105));
			rig.recoil[pistol] = (recoil + .19 * rebound) * (wild ? 1.76 : 1.53);
			rig.lift[pistol] = 1 - ease((age - end) / (recovery * rate));
			rig.lift[support] = .05 + .095 * recoil + .035 * rebound;
			rig.squint = (1 - ease((age - end) / (240 * rate))) * .85;
			rig.reveal = age >= revealAt ? Math.sin(Math.PI * clamp01((age - revealAt) / (250 * rate))) * (wild ? 1 : .38) : 0;
			const from = muzzleOf(pistol);
			const distance = Math.max(1, Math.hypot(target.x - from.x, target.y - from.y));
			const direction = (target.x - from.x) / distance;
			if (age >= flight && !hit) {
				hit = true;
				shotCue('Impact');
				context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: wild ? .52 : .32 });
				atlas('fxBurst', 4, 3, 34 / rate, target, footprint / 208 * 1.58, wild ? .87 : .70, active, wild);
			}
			if (age >= cut && !tail) {
				tail = true;
				cue('beamTail', wild);
			}
			const gather = wild && age >= gatherAt && age < revealAt ? clamp01((age - gatherAt) / (revealAt - gatherAt)) : 0;
			const hitAge = Math.max(0, age - flight) / rate;
			const sampled = wild ? Math.min(clip.apex * clip.duration, (age - flight) / (revealAt - flight) * clip.apex * clip.duration) : hitAge;
			const before = samplePose(clip, sampled, SYMBOL_SIZE, (1.63 + .18 * drag) * symbolActing[name].hit, direction);
			accentSymbol(name, before, sampled / clip.duration, wild ? .59 : .68, direction);
			const strike = ease(hitAge / 29) * (1 - ease((hitAge - 29) / 86));
			before.x += direction * 11 * drag * strike;
			before.y += (target.y - from.y) / distance * 10 * drag * strike;
			before.sx *= 1 + .10 * spring * strike;
			before.sy = Math.max(.47, before.sy * (1 - .18 * spring * strike));
			let hitPose = before;
			if (wild && age >= gatherAt && !gathering) {
				gathering = true;
				cue('wildGather', revealAt - gatherAt);
			}
			if (hit && !revealed) {
				context.stateGame.shotPose = {
					key,
					pose: { ...before, sx: before.sx * (1 - .31 * gather), sy: before.sy * (1 - .23 * gather) },
					glow: .18 + strike * .58 + gather * .72,
					wake: clamp01(sampled / (clip.duration * clip.apex)),
				};
			}
			if (age >= revealAt && !revealed) {
				revealed = true;
				crest = { x: before.x, y: before.y };
				context.stateGame.flightKey = key;
				revealPrimary();
				if (wild) {
					cue('wild');
					const at = { x: target.x + crest.x * board.scale, y: target.y + crest.y * board.scale };
					atlas('fxOverload', 6, 3, 30 / rate, at, footprint / 208 * 2.22, .94, active);
				} else cue('factor', shot.multiplier);
			}
			const burst = revealed ? (age - revealAt) / rate : -1;
			if (revealed) {
				const next = wild ? samplePose(wildConversion, burst, SYMBOL_SIZE, 1.57) : before;
				if (wild && crest) {
					const carry = 1 - ease(burst / wildConversion.duration);
					next.x += crest.x * carry;
					next.y += crest.y * carry;
					accentSymbol('W', next, burst / wildConversion.duration, .57, direction);
				}
				const settle = (age - seatAt) / rate;
				const flex = ease(settle / 34) * (1 - ease((settle - 34) / 105));
				const hop = Math.sin(Math.PI * clamp01((settle - 41) / 146));
				next.sx *= 1 + .10 * spring * flex;
				next.sy *= 1 - .12 * spring * flex;
				next.y += (5 * flex - (wild ? 10 : 6) * hop) * spring;
				context.stateGame.shotPose = { key, pose: next, glow: (wild ? (1 - clamp01(burst / 480)) * .77 : .12) + .29 * flex };
				hitPose = next;
				if (wild && burst >= 105 && !aftershock) { aftershock = true; cue('aftershock'); }
				if (wild && burst >= 205 && !read) { read = true; cue('wildRead'); }
				if (age >= seatAt && !seated) {
					seated = true;
					cue(wild ? 'wildSeat' : 'rebound', wild ? undefined : { art: SYMBOL_ART[name], hot: shot.symbol === 'W' });
				}
				if (age >= revealAt + tallyTime && !docked) {
					docked = true;
					context.stateGame.flightKey = null;
					cue('tallyLock', shot.multiplier);
					context.eventEmitter.broadcast({ type: 'factorBadgeDock', key, turbo: tier > 0 });
				}
				tally = !docked && crest ? drawTally(shot, crest, age - revealAt, tallyTime, wild) : null;
			}
			beam = {
				from, to: target, footprint, color, stage: 'fire', age: age / rate,
				wild, gather, burst, material: name, seatAge: (age - seatAt) / rate,
				symbol: { x: target.x + hitPose.x * board.scale, y: target.y + hitPose.y * board.scale },
			};
		}, active);
		if (!active()) return;
		context.stateGame.shotPose = null;
		context.stateGame.flightKey = null;
		beam = tally = null;
		if (extra.length) {
			const travel = [160, 122, 92][tier];
			const hold = [212, 172, 143][tier];
			let applied = false;
			let echoConversion = false;
			await playMotion(travel + hold, (age) => {
				extension = { head: ease(age / travel), impact: age < travel ? -1 : (age - travel) / hold };
				if (age < travel) return;
				if (!applied) {
					applied = true;
					const footprint = SYMBOL_SIZE * context.stateGameDerived.boardLayout().scale;
					revealExtra((hit, conversion) => {
						if (special === 'echo' && cellKey(hit) === key && conversion) echoConversion = true;
						context.eventEmitter.broadcast({ type: 'factorBadgeDock', key: cellKey(hit), turbo: tier > 0 });
						atlas(conversion ? 'fxOverload' : 'fxBurst', conversion ? 6 : 4, 3, 30 / rate,
							cellOnMain(hit), footprint / 208 * (conversion ? 1.85 : 1.04), .69, active, conversion);
					});
				}
				if (echoConversion) {
					const p = extension.impact;
					context.stateGame.shotPose = {
						key,
						pose: samplePose(wildConversion, p * wildConversion.duration, SYMBOL_SIZE, 1.08),
						glow: (1 - ease(p)) * .82,
					};
				}
			}, active);
			if (!active()) return;
			context.stateGame.shotPose = null;
		}
		ammo = extension = null;
		rig.target = null;
		rig.reveal = rig.squint = rig.brace = rig.air = rig.lean = 0;
		rig.landing = -1;
		rig.lift[support] = 0;
	}

	context.eventEmitter.subscribeOnMount({
		laserReset: clear,
		beaconGate: async ({ positions, turbo }) => {
			if (reducedMotion() || !positions.length) return;
			const mine = resetToken;
			const gap = turbo ? 62 : 98;
			const travel = turbo ? 168 : 242;
			let linked = 0;
			let docked = 0;
			await playMotion((positions.length - 1) * gap + travel + 120, (age) => {
				gate = { positions, age, gap, travel };
				while (linked < positions.length && age >= linked * gap) cue('beaconLink', linked++);
				while (docked < positions.length && age >= docked * gap + travel) {
					cue('gateContact', ++docked);
					context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: .12 + docked * .06 });
				}
			}, () => mine === resetToken);
			if (mine === resetToken) gate = null;
		},
		laserFire: async ({ shots, energy, turbo, firstStyle, onReveal }) => {
			const mine = resetToken;
			const active = () => mine === resetToken;
			const tier = turbo ? (animationTier() === 2 ? 2 : 1) : 0;
			sources = reducedMotion() ? [] : energy;
			context.eventEmitter.broadcast({ type: 'soundLaserDucking', active: true });
			try {
				for (const [index, shot] of shots.entries()) {
					if (!active()) break;
					await fire(shot, index, index === 0 ? firstStyle : 'steady', tier, active, onReveal);
					sources = [];
				}
			} finally {
				if (active()) {
					clear();
					context.eventEmitter.broadcast({ type: 'soundLaserDucking', active: false });
				}
			}
		},
	});

	const drawGate = (g: PixiGraphics) => {
		if (!gate) return;
		const { positions, gap, travel, age } = gate;
		const board = context.stateGameDerived.boardLayout();
		for (const [index, position] of positions.entries()) {
			const elapsed = age - index * gap;
			if (elapsed < 0 || elapsed > travel + 120) continue;
			const start = cellOnMain(position);
			const at = (p: number) => ({
				x: lerp(start.x, board.x, p),
				y: lerp(start.y, board.y, p) - Math.sin(p * Math.PI) * 42 * board.scale,
			});
			const p = clamp01(elapsed / travel);
			const a = at(Math.max(0, p - .24));
			const b = at(p);
			const opacity = 1 - clamp01((elapsed - travel) / 120);
			g.moveTo(a.x,a.y).lineTo(b.x,b.y).stroke({ color: 0xffc871, width: 7, alpha: opacity * .28, cap: 'round' });
			g.moveTo(a.x,a.y).lineTo(b.x,b.y).stroke({ color: 0xffeda9, width: 2, alpha: opacity, cap: 'round' });
			g.circle(b.x,b.y,4 + p * 5).fill({ color: 0xffeec2, alpha: opacity * .75 });
			if (p === 1) g.ellipse(b.x,b.y,13+(1-opacity)*29,7+(1-opacity)*18)
				.stroke({ color: 0xffcb71, width: 2, alpha: opacity });
		}
	};

	const drawBeam = (g: PixiGraphics) => {
		if (beam) drawLaser(g, beam, beam.stage === 'charge' ? sources.map(cellOnMain) : []);
	};
	const muzzle = $derived(beam?.stage === 'fire' && beam.age < 164 ? beam : null);
	const drawAmmo = (g: PixiGraphics) => {
		const kind = ammo?.kind;
		if (!kind || !ammo) return;
		const at = cellOnMain(ammo);
		const size = SYMBOL_SIZE * context.stateGameDerived.boardLayout().scale;
		if (kind !== 'standard' && beam?.stage === 'fire') {
			const { head } = beamSpan(beam.age);
			if (head < 1) ammoTrace(g, kind, beam.from, at, size, head, .75);
			else ammoImpact(g, kind, at, size, (beam.age - LASER_FLIGHT) / 275);
		}
		if (extension) {
			for (const hit of ammo.extra ?? []) {
				const to = cellOnMain(hit);
				if (extension.impact >= 0) ammoImpact(g, kind, to, size, extension.impact);
				else if (kind === 'echo' && cellKey(hit) === cellKey(ammo)) echoReturn(g, at, size, extension.head);
				else ammoTrace(g, kind, at, to, size, extension.head, .92);
			}
		}
	};
	const impact = $derived(beam?.stage === 'fire' && beam.age >= LASER_FLIGHT && beam.age < LASER_FLIGHT + 114 ? beam : null);
</script>

<Graphics label="Laser effects" zIndex={2} blendMode="add" draw={drawBeam} />
<Graphics label="Ammunition effects" zIndex={3} blendMode="add" draw={drawAmmo} />
{#if ammo?.kind}
	{@const style = AMMO[ammo.kind]}
	{@const board = context.stateGameDerived.boardLayout()}
	<Container zIndex={5} x={board.x} y={board.y + (board.height / 2 + 107) * board.scale} scale={board.scale}>
		<Graphics draw={(g) => {
			g.roundRect(-94, -18, 188, 36, 8).fill({ color: 0x091b28, alpha: .94 })
				.stroke({ color: style.color, width: 2.5, alpha: .85 });
		}} />
		<Text label="Ammunition type" anchor={.5} text={style.title}
			style={{ fontFamily: GAME_FONT, fontSize: 24, fill: style.color }} />
	</Container>
{/if}
<Graphics zIndex={2} blendMode="add" draw={drawGate} />
{#if muzzle}
	<Sprite label="Laser muzzle flash" zIndex={3} key="fxMuzzle" blendMode={muzzle.wild ? 'normal' : 'add'} filters={muzzle.wild ? yellowFlashFilters : null}
		anchor={{ x: .20, y: .50 }} x={muzzle.from.x} y={muzzle.from.y}
		rotation={Math.atan2(muzzle.to.y - muzzle.from.y, muzzle.to.x - muzzle.from.x)}
		scale={Math.max(.54, muzzle.footprint / SYMBOL_SIZE) * ((muzzle.wild ? .78 : .64) + .16 * ease(muzzle.age / 60))}
		alpha={1 - ease(muzzle.age / 164)} />
{/if}
{#if impact}
	<Sprite label="Laser impact flash" zIndex={3} key="fxImpact" blendMode={impact.wild ? 'normal' : 'add'} filters={impact.wild ? yellowFlashFilters : null}
		anchor={.5} x={impact.to.x} y={impact.to.y}
		scale={Math.max(.54, impact.footprint / SYMBOL_SIZE) * (.37 + .38 * ease((impact.age - LASER_FLIGHT) / 114))}
		alpha={.88 * (1 - ease((impact.age - LASER_FLIGHT) / 114))} />
{/if}
{#if tally}
	<Graphics zIndex={4} blendMode="add" draw={drawTallyTrail} />
	<Container zIndex={5} x={tally.x} y={tally.y} scale={tally.scale * tally.pop} alpha={tally.alpha}>
		{#if tally.housing > 0}
			<Graphics draw={(g) => { if (tally) drawFactorPlate(g, tally.factor, tally.housing); }} />
		{/if}
		<Text anchor={.5} text={'×' + tally.factor}
			style={factorTextStyle(tally.factor)} />
	</Container>
{/if}

