<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { onDestroy } from 'svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { BOARD_DIMENSIONS, SYMBOL_HEIGHT } from '../game/constants';
	import { DUEL_HOLDS, DUEL_TIME as T, duelDrawingAt, type DuelWinner } from '../game/duelTimeline';
	import { createStage, clamp01, growRect, multiplierGrade, plateNumberStyle, punch, reelRect, smooth } from '../game/featureStage';
	import { multiplierPlateY } from '../game/winLinePresentation';
	import { hitFeel } from '../game/hitFeel';

	type Props = { reel: number; row: number; multiplier: number; winner: DuelWinner; loserMultiplier: number; ondone: () => void };
	const props: Props = $props();
	const context = getContext();
	const assets = (getContextApp().stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const tex = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;
	const sheet = (key: string) => (assets[key] as PIXI.Texture[] | undefined) ?? [];

	const turbo = stateBet.isTurbo;
	const feel = hitFeel();
	const stop = turbo ? feel.duelStopTurbo : feel.duelStop;
	const duration = turbo ? T.turboEnd : T.end;
	const speed = (T.end - feel.duelStop) / (duration - stop);
	const end = T.end - feel.duelStop;
	const rect = reelRect(props.reel);
	const w = rect.width;
	const h = rect.height;
	const cx = w / 2;
	const ground = Math.round(h * 0.63);
	const stickX = 63;

	const stage = new PIXI.Container();
	const resultTiles = new PIXI.Container();
	const scene = new PIXI.Container();
	const outline = new PIXI.Graphics();
	const clip = new PIXI.Graphics();
	const flash = new PIXI.Graphics();
	const ropes = new PIXI.Graphics();
	const wall = new PIXI.Sprite(tex('mrDuelWall'));
	wall.width = w;
	wall.height = h;
	stage.mask = clip;

	const insets = new PIXI.Graphics();
	insets.rect(0, 0, 8, h).fill(0x321c19)
		.rect(w - 8, 0, 8, h).fill(0x321c19)
		.rect(10, ground, w - 20, 9).fill(0x502f21)
		.rect(10, ground, w - 20, 3).fill(0xb17b49);
	scene.addChild(wall, insets, ropes);

	const light = sheet('mrDuelLight');
	const wait = sheet('mrDuelWait');
	const soot = sheet('mrDuelSoot');
	const sticks = sheet('mrDynamite');
	const plume = sheet('mrDuelBlast');
	const dwarf = new PIXI.Sprite(light[0] ?? PIXI.Texture.EMPTY);
	dwarf.label = 'dynamite-dwarf';
	dwarf.scale.set(1.66);
	dwarf.roundPixels = true;
	scene.addChild(dwarf);

	const sootPuff = new PIXI.Sprite();
	sootPuff.anchor.set(0.5);
	sootPuff.scale.set(0.58);
	const dust = new PIXI.Sprite();
	dust.label = 'dynamite-blast';
	dust.scale.set(2.35);
	dust.roundPixels = true;

	const multiplierText = (multiplier: number, size: number) => {
		const style = plateNumberStyle(multiplier, size);
		style.fill = 0xffefb5;
		style.stroke = { color: 0x231519, width: 4 };
		const text = new PIXI.Text({ text: `×${multiplier}`, style });
		text.anchor.set(0.5);
		return text;
	};

	const charges = (['top', 'bottom'] as const).map((side, index) => {
		const wins = props.winner === side;
		const value = wins ? props.multiplier : props.loserMultiplier;
		const baseY = Math.round(h * (index === 0 ? 0.27 : 0.86));
		insets.rect(16, baseY, w - 32, 8).fill(0x502f21)
			.rect(16, baseY, w - 32, 3).fill(0xad7849);
		const stick = new PIXI.Sprite(sticks[0] ?? tex('bbVS'));
		stick.label = `dynamite-${side}`;
		stick.roundPixels = true;
		stick.scale.set(2.05);
		stick.position.set(stickX, baseY);
		const plate = new PIXI.Container();
		plate.label = `dynamite-plate-${side}`;
		const face = new PIXI.Graphics();
		const num = multiplierText(value, 36);
		num.scale.set(Math.min(1, 82 / num.width));
		plate.addChild(face, num);
		scene.addChild(stick, plate);
		return { wins, baseY, stick, plate, face, num };
	});

	for (let row = 0; row < BOARD_DIMENSIONS.y; row++) {
		const y = row * SYMBOL_HEIGHT;
		const tile = new PIXI.Graphics()
			.rect(0, y, w, SYMBOL_HEIGHT).fill(0x241812)
			.rect(3, y + 3, w - 6, SYMBOL_HEIGHT - 6).fill(0x835133)
			.rect(7, y + 7, w - 14, SYMBOL_HEIGHT - 14).fill(0x362722)
			.rect(9, y + 9, w - 18, 5).fill(0x936441);
		const label = new PIXI.Sprite(tex('hhWildWordmark'));
		label.width = 116;
		label.height = 116 * 55 / 186;
		label.anchor.set(0.5);
		label.position.set(cx, y + SYMBOL_HEIGHT * (row === 2 ? 0.22 : 0.51));
		resultTiles.addChild(tile, label);
	}

	const winnerPlate = new PIXI.Container();
	winnerPlate.label = 'dynamite-winner';
	const badge = new PIXI.Sprite(tex(`mrOrePlate${Math.min(2, multiplierGrade(props.multiplier))}`));
	badge.anchor.set(0.5);
	badge.scale.set(Math.min(186 / badge.texture.width, 89 / badge.texture.height));
	const face = new PIXI.Graphics()
		.roundRect(-badge.width * 0.37, -badge.height * 0.32, badge.width * 0.74, badge.height * 0.64, 3)
		.fill(0x211413);
	const number = multiplierText(props.multiplier, 52);
	number.scale.set(Math.min(1, badge.width * 0.68 / number.width));
	winnerPlate.addChild(badge, face, number);
	const winnerY = multiplierPlateY('duel');
	winnerPlate.position.set(cx, winnerY);

	const setFrame = (sprite: PIXI.Sprite, frame: PIXI.Texture | undefined) => {
		if (!frame) return;
		sprite.texture = frame;
		if (frame.defaultAnchor) sprite.anchor.copyFrom(frame.defaultAnchor);
	};
	const showDrawing = (frames: PIXI.Texture[], holds: readonly number[], age: number, loop = false) =>
		setFrame(dwarf, frames[duelDrawingAt(holds, age, frames.length, loop)]);

	const cue = (name: 'duel_expand' | 'duel_fuse' | 'duel_dud' | 'duel_blast' | 'duel_multiplier', volume: number) =>
		context.eventEmitter.broadcast({ type: 'soundCue', name, volume, rate: name === 'duel_fuse' ? speed : 1 });
	const sounded = new Set<number>();
	let finished = false;
	const root = createStage((elapsed) => {
		if (finished) return;
		// Freeze on the first dust drawing, then continue from that point.
		const wallBlast = T.blast / speed;
		const zoomTime = elapsed - Math.min(stop, Math.max(0, elapsed - wallBlast));
		const t = Math.min(end, zoomTime * speed);
		const window = growRect(props.reel, props.row, t / T.expand);
		clip.clear().rect(window.x, window.y, window.width, window.height).fill(0xffffff);
		outline.clear().rect(window.x + 3, window.y + 3, window.width - 6, window.height - 6)
			.stroke({ color: 0xb78249, width: 5, alpha: 1 - smooth((t - T.wild) / 0.36) });

		const afterBlast = t - T.blast;
		const resolve = smooth((t - T.wild) / 0.37);
		const shake = afterBlast >= 0 && afterBlast < 0.24
			? Math.round(feel.duelShake * 3.5 * (1 - afterBlast / 0.24) * Math.cos(afterBlast * 73)) : 0;
		stage.position.set(rect.x, shake);
		scene.alpha = 1 - resolve;
		scene.visible = resolve < 1;
		resultTiles.alpha = resolve;
		resultTiles.visible = resolve > 0;
		dwarf.visible = t >= T.expand * 0.75;
		dwarf.position.set(cx, ground);
		if (t >= T.soot) {
			showDrawing(soot, DUEL_HOLDS.soot, t - T.soot);
		} else if (t >= 0.96) {
			showDrawing(wait, DUEL_HOLDS.wait, Math.min(t, T.blast) - 0.96, true);
		} else {
			showDrawing(light, DUEL_HOLDS.light, t - T.expand);
		}

		ropes.clear();
		for (const [index, charge] of charges.entries()) {
			const { wins, stick, baseY, plate, num } = charge;
			const dudAge = !wins ? t - T.dud : -1;
			stick.visible = wins ? afterBlast < 0 : dudAge < 0.73;
			stick.alpha = 1 - smooth((dudAge - 0.45) / 0.28);
			const burn = clamp01((t - T.light) / (T.blast - T.light));
			const stickFrame = dudAge >= 0 ? (dudAge < 0.18 ? 4 : 5) : t < T.light ? 0 : 1 + Math.min(2, Math.floor(burn * 3));
			setFrame(stick, sticks[stickFrame]);
			const plateAge = t - T.plates - index * T.plateStagger;
			const drop = clamp01(dudAge / 0.44);
			plate.visible = plateAge >= 0 && drop < 1 && t < T.result;
			plate.position.set(148, baseY - 50 + Math.round(drop * drop * 44));
			plate.alpha = 1 - drop;
			plate.scale.set(Math.min(1.2, punch(plateAge)));
			num.tint = dudAge >= 0 ? 0xb7becb : 0xffffff;
			charge.face.clear().roundRect(-48, -26, 96, 52, 6).fill(0x22151a)
				.roundRect(-44, -22, 88, 44, 4).fill(dudAge >= 0 ? 0x77777d : 0xbd8244)
				.roundRect(-40, -18, 80, 36, 2).fill(0x21171a);

			if (afterBlast >= 0 || dudAge >= 0) continue;
			const fromY = ground - 55;
			const toY = baseY - 93;
			const bendX = index === 0 ? w - 18 : 19;
			ropes.moveTo(cx, fromY).lineTo(bendX, fromY).lineTo(bendX, toY)
				.lineTo(stickX + 2, toY).stroke({ width: 3, color: 0xbe8b56 });
			if (t >= T.light) {
				const path = [[cx, fromY], [bendX, fromY], [bendX, toY], [stickX + 2, toY]];
				const segment = Math.min(2, Math.floor(burn * 3));
				const slot = burn * 3 - segment;
				const [a, b] = [path[segment], path[segment + 1]];
				const x = Math.round(a[0] + (b[0] - a[0]) * slot);
				const y = Math.round(a[1] + (b[1] - a[1]) * slot);
				ropes.rect(x - 4, y - 4, 8, 8).fill(Math.floor(t * 60) % 3 ? 0xffbd48 : 0xff762f)
					.rect(x - 2, y - 2, 4, 4).fill(0xfff1aa);
			}
		}

		const winner = charges.find((charge) => charge.wins)!;
		dust.visible = afterBlast >= 0 && afterBlast < 1.54;
		dust.alpha = 1 - smooth((afterBlast - 0.77) / 0.77);
		dust.position.set(stickX + 13, winner.baseY);
		setFrame(dust, plume[Math.min(plume.length - 1, Math.floor(afterBlast * 22))]);
		const dud = charges.find((charge) => !charge.wins)!;
		const puffAge = t - T.dud;
		sootPuff.visible = puffAge >= 0 && puffAge < 0.45;
		sootPuff.position.set(stickX + 2, dud.baseY - 96 - Math.round(31 * clamp01(puffAge / 0.45)));
		sootPuff.alpha = 1 - smooth(puffAge / 0.45);
		sootPuff.tint = 0xaaa09a;
		setFrame(sootPuff, plume[Math.max(0, Math.min(9, Math.floor(puffAge * 28)))]);

		const revealPlate = t - T.result;
		const arrive = smooth(revealPlate / 0.29);
		winnerPlate.visible = revealPlate >= 0;
		winnerPlate.x = Math.round(148 + (cx - 148) * arrive);
		winnerPlate.y = Math.round(winner.baseY - 50 + (winnerY - (winner.baseY - 50)) * arrive);
		winnerPlate.alpha = smooth(revealPlate / 0.15);

		const white = t < T.flash ? 1 - (T.flash - t) / 0.03 : 1 - (t - T.flash) / 0.12;
		flash.clear();
		if (white > 0) flash.rect(0, 0, w, h).fill({ color: 0xfff8de, alpha: white * 0.88 });
		const cues = [[0, 'duel_expand', 0.62], [T.light, 'duel_fuse', 0.74], [T.dud, 'duel_dud', 0.61],
			[T.blast, 'duel_blast', 0.95], [T.result + 0.19, 'duel_multiplier', 0.9]] as const;
		for (const [beat, name, volume] of cues) {
			if (t < beat || sounded.has(beat)) continue;
			sounded.add(beat);
			cue(name, volume);
			if (name === 'duel_multiplier' && feel.duelPlateImpact) {
				context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 2 + multiplierGrade(props.multiplier) });
			}
		}

		if (elapsed >= duration) {
			finished = true;
			props.ondone();
		}
	});
	scene.addChild(sootPuff, dust);
	stage.addChild(resultTiles, scene, winnerPlate, flash);
	root.addChild(stage, clip, outline);
	root.label = 'duel-reel';
	root.zIndex = 2;
	onDestroy(() => { if (!root.destroyed) root.destroy({ children: true }); });
</script>
