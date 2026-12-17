<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { onDestroy } from 'svelte';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { BOARD_DIMENSIONS, SYMBOL_HEIGHT, SYMBOL_INFO_MAP, rowCenterY } from '../game/constants';
	import { SLASH_TIME as T, SLASH_TURBO_RATE } from '../game/slashTimeline';
	import { cellRect, clamp01, createStage, fitPlate, growRect, multiplierGrade, plateNumberStyle, reelRect, smooth } from '../game/featureStage';
	import { multiplierPlateY } from '../game/winLinePresentation';

	type Props = { reel: number; row: number; multiplier: number; lead: number; ondone: () => void };
	const props: Props = $props();
	const context = getContext();
	const assets = (getContextApp().stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const tex = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;

	const rate = stateBet.isTurbo ? SLASH_TURBO_RATE : 1;
	const reel = reelRect(props.reel);
	const landing = cellRect(props.reel, props.row);
	const w = reel.width;
	const h = reel.height;
	const cx = w / 2;
	const cy = rowCenterY(props.row);
	const rockSize = SYMBOL_HEIGHT * SYMBOL_INFO_MAP.KILL.static.sizeRatios.height;
	const artUnit = rockSize / 42;
	const grade = multiplierGrade(props.multiplier);
	const gold = 0xf9bd1d;
	const hot = 0xf4f2df;
	const ink = 0x211413;

	const reef = new PIXI.Container();
	const tiles = new PIXI.Graphics();
	const seam = new PIXI.Graphics();
	const border = new PIXI.Graphics();
	const front = new PIXI.Graphics();
	const revealMask = new PIXI.Graphics();
	reef.mask = revealMask;

	const rock = new PIXI.Sprite(tex('bbKILL'));
	const light = new PIXI.Sprite(tex('mrVeinLight'));
	rock.label = 'smelter-vein-rock';
	light.label = 'smelter-crack-glow';
	const lightMask = new PIXI.Graphics();
	light.mask = lightMask;
	for (const sprite of [rock, light]) {
		sprite.anchor.set(0.5);
		sprite.position.set(cx, cy);
		sprite.width = rockSize;
		sprite.height = rockSize;
		sprite.roundPixels = true;
	}
	const rockLayer = new PIXI.Container();
	rockLayer.addChild(rock, light, lightMask);

	// The first branch points match the two ends of the existing 42-point
	// gold crack. The rest of each path follows the same angular rock strata.
	type Point = { x: number; y: number };
	const branch = (x: number, y: number, end: number, bends: readonly number[]): Point[] => {
		const points: Point[] = [{ x, y }];
		const count = Math.max(1, Math.round(Math.abs(end - y) / 59));
		for (let i = 1; i <= count; i++) {
			points.push({ x: cx + bends[(i - 1) % bends.length], y: Math.round(y + (end - y) * i / count) });
		}
		return points;
	};
	const upper = branch(cx + 8 * artUnit, cy - 13 * artUnit, 0, [17, 50, 31, 57, 24]);
	const lower = branch(cx - 9 * artUnit, cy + 14 * artUnit, h, [-45, -17, -48, -27, -52]);
	const middle = [
		upper[0],
		{ x: cx + 2 * artUnit, y: cy - 5 * artUnit },
		{ x: cx + 7 * artUnit, y: cy - 3 * artUnit },
		{ x: cx - 5 * artUnit, y: cy + 4 * artUnit },
		{ x: cx - 3 * artUnit, y: cy + 6 * artUnit },
		lower[0],
	];

	const trace = (graphics: PIXI.Graphics, points: Point[], progress: number) => {
		const start = points[0];
		graphics.moveTo(start.x, start.y);
		const limit = start.y + (points[points.length - 1].y - start.y) * progress;
		let tip = start;
		for (let i = 1; i < points.length; i++) {
			const a = points[i - 1];
			const b = points[i];
			const p = clamp01((limit - a.y) / (b.y - a.y));
			tip = { x: Math.round(a.x + (b.x - a.x) * p), y: Math.round(a.y + (b.y - a.y) * p) };
			graphics.lineTo(tip.x, tip.y);
			if (p < 1) break;
		}
		return tip;
	};

	const words = Array.from({ length: BOARD_DIMENSIONS.y }, (_, index) => {
		const y = index * SYMBOL_HEIGHT;
		const right = index % 2 ? 36 : 0;
		tiles.rect(0, y, w, SYMBOL_HEIGHT).fill(0x211413)
			.rect(4, y + 4, w - 8, SYMBOL_HEIGHT - 8).fill(0x1b3027)
			.poly([6, y + 8, 149 - right, y + 7, 118 - right, y + 51, 57, y + 79, 6, y + 64]).fill(0x264236)
			.poly([w - 6, y + 68, w - 6, y + 141, 53 + right, y + 141, 115 + right, y + 106]).fill(0x172b24)
			.poly([6, y + 70, 34, y + 79, 21, y + 120, 6, y + 109]).fill(0x2b4d3c)
			.rect(8, y + 8, w - 16, 3).fill(0x44704e)
			.rect(8, y + SYMBOL_HEIGHT - 10, w - 16, 2).fill(0x365e46);
		const word = new PIXI.Sprite(tex('hhWildWordmark'));
		word.width = 116;
		word.height = 116 * 55 / 186;
		word.label = 'smelter-wild';
		word.anchor.set(0.5);
		word.position.set(cx, y + SYMBOL_HEIGHT * (index === 2 ? 0.22 : 0.5));
		return word;
	});
	reef.addChild(tiles, seam, ...words);

	const plate = new PIXI.Container();
	plate.label = 'smelter-multiplier';
	const badge = new PIXI.Sprite(tex(`mrOrePlate${Math.min(2, grade)}`));
	badge.anchor.set(0.5);
	const style = plateNumberStyle(props.multiplier, 49);
	style.fill = 0xffefb5;
	style.stroke = { color: ink, width: 4 };
	const number = new PIXI.Text({ text: `×${props.multiplier}`, style });
	number.anchor.set(0.5);
	const fit = fitPlate(badge, number, SYMBOL_HEIGHT * (grade >= 2 ? 0.65 : 0.56), w * 0.84);
	const face = new PIXI.Graphics()
		.roundRect(-fit.width * 0.36, -fit.height * 0.32, fit.width * 0.72, fit.height * 0.64, 3)
		.fill(ink);
	plate.addChild(badge, face, number);
	const plateY = multiplierPlateY('vein');

	let expanded = false;
	let landed = false;
	let finished = false;
	const root = createStage((seconds) => {
		if (finished) return;
		const t = (seconds - props.lead) * rate;
		root.visible = t >= 0;
		if (t < 0) return;

		const lightTop = Math.round(cy + rockSize * (0.5 - clamp01(t / T.crack)));
		lightMask.clear().rect(cx - rockSize / 2, lightTop, rockSize, cy + rockSize / 2 - lightTop).fill(0xffffff);
		light.alpha = 0.86 + 0.14 * (Math.floor(t * 24) % 2);
		rockLayer.alpha = 1 - smooth((t - 0.87) / 0.52);
		rockLayer.visible = rockLayer.alpha > 0;

		const spread = smooth((t - T.spreadStart) / (T.spreadEnd - T.spreadStart));
		const growth = clamp01((t - T.spreadStart) / (T.spreadEnd - T.spreadStart));
		const growthRect = growRect(props.reel, props.row, growth);
		const top = Math.round(growthRect.y);
		const bottom = Math.round(growthRect.y + growthRect.height);
		revealMask.clear().rect(0, top, w, bottom - top).fill(0xffffff);
		reef.visible = t >= T.spreadStart;
		seam.clear();
		const cooling = smooth((t - T.spreadEnd) / 0.44);
		const seamTint = cooling === 1 ? 0x44704e : gold;
		for (const points of [upper, lower]) {
			const tip = trace(seam, points, spread);
			seam.stroke({ color: 0x10221d, width: 13, join: 'bevel' });
			trace(seam, points, spread);
			seam.stroke({ color: seamTint, width: 7, join: 'bevel', alpha: 1 - cooling * 0.55 });
			if (spread > 0 && spread < 1) {
				seam.rect(tip.x - 4, tip.y - 4, 8, 8).fill(hot);
			}
		}
		if (rockLayer.alpha < 1) {
			trace(seam, middle, 1);
			seam.stroke({ color: 0x10221d, width: 13, join: 'bevel' });
			trace(seam, middle, 1);
			seam.stroke({ color: seamTint, width: 7, join: 'bevel', alpha: 1 - cooling * 0.55 });
		}
		for (const word of words) {
			const cleared = word.y - 27 >= top && word.y + 27 <= bottom;
			word.visible = reef.visible && cleared && (Math.abs(word.y - cy) > 70 || !rockLayer.visible);
		}
		border.clear();
		if (reef.visible) {
			border.rect(3, top + 3, w - 6, bottom - top - 6)
				.stroke({ color: seamTint, width: 4, alpha: 0.86 - cooling * 0.44 });
		}

		plate.visible = t >= T.plateStart;
		const fall = clamp01((t - T.plateStart) / (T.plateImpact - T.plateStart));
		const settle = clamp01((t - T.plateImpact) / 0.2);
		const rebound = fall === 1 ? Math.sin(settle * Math.PI) * -9 * (1 - settle) : 0;
		plate.position.set(cx, Math.round(plateY - (1 - fall * fall) * 114 + rebound));
		plate.alpha = clamp01(fall * 3.8);
		front.clear();
		if (t > T.plateImpact && settle < 1) {
			front.rect(cx - 10 - fit.width * settle / 2, plateY + fit.height * 0.42,
				20 + fit.width * settle, 4).fill({ color: gold, alpha: 1 - settle });
		}

		if (!expanded && t >= T.spreadEnd) {
			expanded = true;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'wild_pop', volume: 0.65 });
		}
		if (!landed && t >= T.plateImpact) {
			landed = true;
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'duel_multiplier', volume: 0.86 });
			context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 2 + grade });
		}
		if (t >= T.end) {
			finished = true;
			props.ondone();
		}
	});
	root.position.set(reel.x, reel.y);
	root.addChild(reef, revealMask, border, rockLayer, plate, front);
	root.zIndex = 2;
	root.label = 'slash-reel';
	onDestroy(() => { if (!root.destroyed) root.destroy({ children: true }); });
</script>
