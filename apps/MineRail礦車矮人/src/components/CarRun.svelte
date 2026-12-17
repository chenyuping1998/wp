<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { onDestroy } from 'svelte';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { BOARD_SIZES, SYMBOL_HEIGHT, SYMBOL_WIDTH, SYMBOL_INFO_MAP, reelCenterX, rowCenterY } from '../game/constants';
	import { CAR_KEYS, carDriveDrawingAt } from '../game/carTimeline';
	import { castBigDrawingAt } from '../game/castBigTimeline';
	import { frameActAt, frameActMs } from '../game/symbolFrameAct';
	import { multiplierPlateY, railWinBank } from '../game/winLinePresentation';
	import { cellRect, clamp01, createStage, fitPlate, multiplierGrade, plateNumberStyle, smooth } from '../game/featureStage';
	import carSheet from '../game/carSheet.json';
	import type { Position } from '../game/types';

	type Props = {
		reel: number;
		row: number;
		multiplier: number;
		cells: Position[];
		second: boolean;
		onCell: (position: Position) => void;
		ondone: () => void;
	};

	const props: Props = $props();
	const context = getContext();
	const assets = (getContextApp().stateApp.loadedAssets ?? {}) as Record<string, unknown>;
	const texture = (key: string) => (assets[key] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY;
	const sheet = (key: string) => (assets[key] as PIXI.Texture[] | undefined) ?? [];

	// The book owns both the track and its order. A cart landing on the last
	// reel still lays its own tile and drives over the right edge.
	const cells = props.cells.length ? props.cells : [{ reel: props.reel, row: props.row }];
	const centres = cells.map(({ reel, row }) => ({ x: reelCenterX(reel), y: rowCenterY(row) }));
	const first = centres[0];
	const last = centres[centres.length - 1];
	const turbo = stateBet.isTurbo;
	const quick = turbo || props.second;
	const secondsPerReel = turbo ? 0.13 : 0.23;
	const signalAt = quick ? 0.06 : 0.10;
	const signalHolds = [5, 4, 4, 3, 3, 3, 4, 1, 2, 2, 3, 3, 4, 4, 5, 8]
		.map((hold) => quick ? Math.max(1, Math.round(hold * 0.55)) : hold);
	const whistleDrawing = 7;
	const whistleTick = signalHolds.slice(0, whistleDrawing).reduce((sum, hold) => sum + hold, 0);
	const omenAt = signalAt + (whistleTick + 2) / 60;
	const launchHolds = [6, 5, 4, 4, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2]
		.map((hold) => (quick ? Math.max(1, Math.round(hold * 0.55)) : hold));
	const launchSeconds = launchHolds.reduce((sum, hold) => sum + hold, 0) / 60;
	const driveAt = omenAt + launchSeconds;
	const exitAt = driveAt + (cells.length - 1) * secondsPerReel;
	const exitDuration = turbo ? 0.25 : 0.42;
	const clearAt = exitAt + exitDuration;
	const plateAt = clearAt + (turbo ? 0.08 : 0.20);
	const doneAt = plateAt + (turbo ? 0.22 : 0.39);
	const artUnit = SYMBOL_WIDTH / 64;
	const cartScale = artUnit / carSheet.artFactor;

	const halves = sheet('mrRailHalves');
	const paving = sheet('mrRailPave');
	const winPalette = sheet('mrRailWinPalette');
	const pavingHolds = [1, 1, 1, 2, 2, 2, 3, 4];
	const pavingRate = turbo ? 1.6 : 1;
	const pavingTicks = pavingHolds.reduce((sum, hold) => sum + hold, 0);
	const pavingPieces = 6;
	const tileLayer = new PIXI.Container();
	const tiles = cells.map((cell, index) => {
		const previous = cells[index - 1];
		const next = cells[index + 1];
		const incoming = previous ? Math.sign(cell.row - previous.row) : 0;
		const outgoing = next ? Math.sign(next.row - cell.row) : 0;
		// Asset order: left level/up/down/start, right level/up/down.
		const left = previous ? (incoming < 0 ? 1 : incoming > 0 ? 2 : 0) : 3;
		const right = outgoing < 0 ? 5 : outgoing > 0 ? 6 : 4;
		const tile = new PIXI.Container();
		tile.label = `rail-cell-${cell.reel}-${cell.row}`;
		const bounds = cellRect(cell.reel, cell.row);
		tile.position.set(bounds.x, bounds.y);
		const fallback = texture('bbCardW');
		const segments: { sprite: PIXI.Sprite; piece: number; pavingPiece: number }[] = [];
		if (halves.length === 7) {
			[left, right].forEach((piece, half) => {
				const segment = new PIXI.Sprite(halves[piece]);
				segment.anchor.set(0);
				segment.x = half * bounds.width / 2;
				segment.width = bounds.width / 2;
				segment.height = bounds.height;
				tile.addChild(segment);
				const pavingPiece = piece < 3 ? piece : piece > 3 ? piece - 1 : -1;
				segments.push({ sprite: segment, piece, pavingPiece });
			});
		} else {
			const segment = new PIXI.Sprite(fallback);
			segment.width = bounds.width;
			segment.height = bounds.height;
			tile.addChild(segment);
		}

		const wild = new PIXI.Sprite(texture('hhWildWordmark'));
		wild.width = 100;
		wild.height = 100 * 55 / 186;
		wild.anchor.set(0.5);
		wild.position.set(bounds.width / 2, bounds.height * (index === 0 ? 0.22 : 0.77));
		tile.addChild(wild);
		tile.visible = false;
		tileLayer.addChild(tile);
		return { tile, segments, wild };
	});

	const dustFrames = sheet('mrOreDust');
	const dust = centres.map((centre) => {
		const sprite = new PIXI.Sprite(dustFrames[0] ?? PIXI.Texture.EMPTY);
		sprite.position.set(Math.round(centre.x - SYMBOL_WIDTH * 0.14), Math.round(centre.y + SYMBOL_HEIGHT * 0.06));
		sprite.roundPixels = true;
		sprite.visible = false;
		return sprite;
	});

	const omen = new PIXI.Graphics();
	const landing = cellRect(props.reel, props.row);
	const icon = texture(CAR_KEYS.rest);
	const rest = new PIXI.Sprite(icon);
	const edge = new PIXI.Sprite(icon);
	const shadow = new PIXI.Sprite(icon);
	const ratios = SYMBOL_INFO_MAP.CAR.static.sizeRatios;
	const iconLayers = [[shadow, 1.07, 3, 9], [edge, 1.05, 0, 0], [rest, 1, 0, 0]] as const;
	for (const [sprite, , x, y] of iconLayers) {
		sprite.anchor.set(0.5);
		sprite.position.set(first.x + x, first.y + y);
	}
	// Every CAR book eventually consumes the icon. Play its idle during the omen
	// while it is still on the reel, fitting the whole cycle before cart takeoff.
	const idleMs = frameActMs('CAR', 'idle');
	let iconKey: string | undefined;
	const showIcon = (progress: number) => {
		const frame = frameActAt('CAR', progress * idleMs, 'idle');
		const key = frame?.key ?? CAR_KEYS.rest;
		if (key === iconKey) return;
		iconKey = key;
		const drawing = texture(key);
		const hasDrawing = !!frame && drawing !== PIXI.Texture.EMPTY;
		for (const [sprite, scale] of iconLayers) {
			sprite.texture = hasDrawing ? drawing : icon;
			sprite.width = SYMBOL_HEIGHT * ratios.width * scale * (hasDrawing ? frame.canvas.sx : 1);
			sprite.height = SYMBOL_HEIGHT * ratios.height * scale * (hasDrawing ? frame.canvas.sy : 1);
		}
	};
	edge.tint = 0x12071f;
	shadow.tint = 0x000000;
	shadow.alpha = 0.5;
	const landingCart = new PIXI.Container();
	landingCart.addChild(shadow, edge, rest);
	landingCart.visible = false;

	const launch = sheet(CAR_KEYS.launch);
	const flat = sheet(CAR_KEYS.drive);
	const up = sheet('mrCartUp');
	const down = sheet('mrCartDown');
	const tiltUp = sheet('mrCartTiltUp');
	const tiltDown = sheet('mrCartTiltDown');
	const exit = sheet('mrCartExit');
	const cart = new PIXI.Sprite(flat[0] ?? icon);
	cart.label = 'rail-cart';
	cart.roundPixels = true;
	cart.visible = false;
	cart.scale.set(cartScale);

	const grade = multiplierGrade(props.multiplier);
	const plate = new PIXI.Container();
	plate.label = 'rail-multiplier';
	const badgeKey = Math.min(2, grade);
	const plateArt = texture(`mrOrePlate${badgeKey}`);
	const back = new PIXI.Sprite(plateArt === PIXI.Texture.EMPTY ? texture(`hhMultPlate${badgeKey}`) : plateArt);
	back.anchor.set(0.5);
	const numberStyle = plateNumberStyle(props.multiplier, 41);
	numberStyle.fill = 0xfff0aa;
	numberStyle.stroke = { color: 0x1b0809, width: 4 };
	const number = new PIXI.Text({ text: `×${props.multiplier}`, style: numberStyle });
	number.anchor.set(0.5);
	const badge = fitPlate(back, number, SYMBOL_HEIGHT * (grade >= 2 ? 0.64 : 0.54), SYMBOL_WIDTH * 0.85);
	const inset = new PIXI.Graphics()
		.roundRect(-badge.width * 0.36, -badge.height * 0.30, badge.width * 0.72, badge.height * 0.60, 3)
		.fill(0x211413);
	plate.addChild(back, inset, number);
	plate.visible = false;

	const beat = (name: 'takeover' | 'omen' | 'launch' | 'step' | 'cruise' | 'cell' | 'plate', index?: number, drawing?: number) =>
		context.eventEmitter.broadcast({ type: 'carBeat', beat: name, reel: props.reel, index, drawing });
	const sound = (name: 'wild_charge' | 'volley_expand' | 'wild_pop' | 'volley_multiplier' | 'minerail_whistle', volume: number) =>
		context.eventEmitter.broadcast({ type: 'soundCue', name, volume });

	let tookOver = false;
	let launched = false;
	let moving = false;
	let plateDropped = false;
	let finished = false;
	let paved = 0;
	let step = -1;
	let whistle = false;
	let lastSignal = -1;
	let lastFlash = false;
	const pavedAt: number[] = [];
	const qa = (typeof window !== 'undefined' ? window : {}) as { __HM_CARLOG__?: unknown[]; __HM_CAR_CLOCK__?: () => number };
	let clockOrigin: number | undefined;

	const root = createStage((elapsed) => {
		const clock = qa.__HM_CAR_CLOCK__?.();
		if (clock !== undefined) clockOrigin ??= clock;
		const t = clock === undefined ? elapsed : clock - (clockOrigin ?? clock);
		const launchAge = t - omenAt;
		const driveAge = t - driveAt;

		const signalTick = (t - signalAt) * 60;
		if (signalTick >= 0 && !finished) {
			const drawing = Math.min(signalHolds.length - 1, castBigDrawingAt(signalHolds, signalTick));
			const flash = signalTick >= whistleTick && signalTick < whistleTick + 2;
			if (signalTick >= whistleTick && !whistle) {
				whistle = true;
				sound('minerail_whistle', 0.70);
			}
			if (drawing !== lastSignal || flash !== lastFlash) {
				lastSignal = drawing;
				lastFlash = flash;
				context.eventEmitter.broadcast({ type: 'carSignal', drawing, flash });
			}
		}

		if (!tookOver) {
			tookOver = true;
			beat('takeover');
			context.stateGame.carCells = [...context.stateGame.carCells, cells[0]];
		}

		omen.clear();
		if (t < driveAt) {
			const breathing = 0.52 + 0.32 * Math.sin(t * Math.PI * 6);
			omen.rect(landing.x + 3, landing.y + 3, landing.width - 6, landing.height - 6)
				.stroke({ width: 5, color: 0xffbc55, alpha: breathing * clamp01(t / 0.13) });
		}
		if (!launched && t >= 0.08) {
			launched = true;
			beat('omen');
			sound('wild_charge', 0.55);
		}

		let x = first.x;
		let y = first.y;
		let drawing = 0;
		let phase = 'launch';
		let frame: PIXI.Texture | undefined;
		let bakedRailAnchor = false;

		if (launchAge >= 0 && driveAge < 0) {
			const tick = launchAge * 60;
			let end = 0;
			while (drawing < launchHolds.length - 1 && tick >= (end += launchHolds[drawing])) drawing++;
			frame = launch[drawing];
			if (step !== drawing) {
				if (step < 0) {
					beat('launch');
					sound('volley_expand', 0.72);
				}
				step = drawing;
				beat('step', drawing, drawing);
			}
		}

		if (driveAge >= 0) {
			if (!moving) {
				moving = true;
				beat('cruise');
			}
			const progress = driveAge / secondsPerReel;
			const pathIndex = Math.min(Math.floor(progress), cells.length - 1);
			while (paved <= pathIndex && paved < cells.length) {
				const cell = cells[paved];
				if (paved > 0) context.stateGame.carCells = [...context.stateGame.carCells, cell];
				props.onCell(cell);
				tiles[paved].tile.visible = true;
				pavedAt[paved] = t;
				beat('cell', paved);
				sound('wild_pop', 0.57);
				paved++;
			}
			if (t < exitAt) {
				const from = centres[pathIndex];
				const to = centres[pathIndex + 1];
				const amount = progress - pathIndex;
				const slope = Math.sign(to.y - from.y);
				const nextSlope = pathIndex + 2 < centres.length ? Math.sign(centres[pathIndex + 2].y - to.y) : 0;
				const previousSlope = pathIndex ? Math.sign(from.y - centres[pathIndex - 1].y) : 0;
				x = from.x + (to.x - from.x) * amount;
				y = from.y + (to.y - from.y) * amount;

				const bank = slope < 0 ? up : slope > 0 ? down : flat;
				const turn = slope < 0 ? tiltUp : tiltDown;
				if (slope && turn.length && ((amount < 0.26 && slope !== previousSlope) || (amount > 0.74 && nextSlope !== slope))) {
					const tilt = amount < 0.26 ? amount / 0.26 : (1 - amount) / 0.26;
					drawing = Math.min(turn.length - 1, Math.floor(tilt * turn.length));
					frame = turn[drawing];
					phase = slope < 0 ? 'tilt-up' : 'tilt-down';
					bakedRailAnchor = true;
				} else {
					drawing = carDriveDrawingAt(driveAge, bank.length);
					frame = bank[drawing];
					phase = slope < 0 ? 'up' : slope > 0 ? 'down' : 'flat';
					bakedRailAnchor = slope !== 0;
				}
			} else {
				const amount = clamp01((t - exitAt) / exitDuration);
				drawing = Math.min(exit.length - 1, Math.floor(amount * exit.length));
				frame = exit[drawing] ?? flat[0];
				bakedRailAnchor = exit.length > 0;
				phase = 'exit';
				const outX = BOARD_SIZES.width + Math.max(frame?.width ?? 0, flat[0]?.width ?? 0) * cartScale / 2;
				x = last.x + (outX - last.x) * amount;
				y = last.y;
			}
		}

		const mix = launchAge < 0 ? 0 : clamp01(launchAge / 0.12);
		landingCart.visible = tookOver && mix < 1;
		landingCart.alpha = 1 - mix;
		if (landingCart.visible) showIcon(clamp01(t / omenAt));
		cart.visible = !!frame && mix > 0 && t < clearAt;
		cart.alpha = mix;
		if (frame && cart.visible) {
			cart.texture = frame;
			const anchor = frame.defaultAnchor ?? { x: 0.5, y: 1 };
			const lift = bakedRailAnchor ? 0 : (5 * carSheet.artFactor) / frame.height;
			cart.anchor.set(anchor.x, anchor.y - lift);
			cart.position.set(Math.round(x), Math.round(y));
		}

		const now = performance.now();
		for (let i = 0; i < paved; i++) {
			const cell = cells[i];
			const age = t - pavedAt[i];
			const { segments, wild } = tiles[i];
			const tick = age * 60 * pavingRate;
			const drawing = tick < pavingTicks ? castBigDrawingAt(pavingHolds, tick) : -1;
			for (const [half, { sprite, piece, pavingPiece }] of segments.entries()) {
				const frame = drawing >= 0 && pavingPiece >= 0 ? paving[drawing * pavingPieces + pavingPiece] : undefined;
				const bank = railWinBank(cell, half, now);
				sprite.texture = frame ?? winPalette[bank * halves.length + piece] ?? halves[piece];
			}
			wild.tint = railWinBank(cell, 0, now) === 0 ? 0xb8a080 : 0xffffff;
			const grit = dust[i];
			const dustAge = age / (turbo ? 0.18 : 0.29);
			const gritFrame = dustFrames[Math.floor(dustAge * dustFrames.length)];
			grit.visible = !!gritFrame;
			if (gritFrame) {
				grit.texture = gritFrame;
				grit.anchor.copyFrom(gritFrame.defaultAnchor ?? { x: 0.5, y: 0.75 });
				grit.scale.set(SYMBOL_WIDTH * 0.78 / gritFrame.width);
				grit.alpha = 0.8 * Math.min(1, (1 - dustAge) * 3);
			}
		}

		if (t >= plateAt) {
			if (!plateDropped) {
				plateDropped = true;
				beat('plate');
				sound('volley_multiplier', 0.88);
				if (grade > 0) context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: grade >= 2 ? 3 : 2 });
			}
			const elapsed = t - plateAt;
			plate.visible = true;
			plate.x = first.x;
			plate.y = multiplierPlateY('car', props.row) - (1 - smooth(elapsed / 0.14)) * SYMBOL_HEIGHT * 0.64;
		}

		if (!finished) {
			qa.__HM_CARLOG__?.push({
				reel: props.reel, t, drawing, sheet: phase, visible: cart.visible || landingCart.visible,
				x, y, paved, plate: plate.visible,
			});
			if (t >= doneAt) {
				finished = true;
				context.eventEmitter.broadcast({ type: 'carSignal', drawing: -1, flash: false });
				props.ondone();
			}
		}
	});
	root.addChild(tileLayer, omen, ...dust, landingCart, cart, plate);
	root.zIndex = 1;
	root.label = 'car-run';
	onDestroy(() => { if (!root.destroyed) root.destroy({ children: true }); });
</script>
