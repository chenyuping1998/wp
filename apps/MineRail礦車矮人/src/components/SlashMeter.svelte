<script lang="ts" module>
	import type { Position } from '../game/types';

	export type EmitterEventSlashMeter =
		| { type: 'slashMeterShow'; points: number }
		| { type: 'slashMeterHide' }
		| { type: 'slashMeterAdd'; positions: Position[]; points: number; full: boolean }
		| { type: 'slashUnlock'; added: number; after: number }
		| { type: 'slashSpinStart'; kills: number; count: number };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { BaseSprite, Container, Graphics, Sprite, getContextApp } from 'pixi-svelte';
	import type { Texture } from 'pixi.js';
	import { waitForTimeout } from 'utils-shared/wait';

	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { hudLayout } from '../game/hudLayout';
	import { REF_TIMING } from '../game/refTiming';
	import { featureScaled } from '../game/timeScale';
	import { FEATURE_NAMES, FEATURE_RULES } from '../game/featureRules';
	import { reelCenterX, rowCenterY, BOARD_SIZES } from '../game/constants';
	import { clamp01, smooth } from '../game/featureStage';
	import GoldText from './GoldText.svelte';
	import MineWordmark from './MineWordmark.svelte';
	import FlameFrame from './FlameFrame.svelte';

	const context = getContext();
	const app = getContextApp();
	const loaded = $derived((app.stateApp.loadedAssets ?? {}) as Record<string, Texture | Texture[]>);
	const furnace = $derived((loaded.mrFurnace ?? []) as Texture[]);
	const box = $derived(hudLayout(context).meter);
	const board = $derived(context.stateGameDerived.boardLayout());
	const STEP = FEATURE_RULES.slashStep;
	const ORE_KEYS = ['mrHopperOre1', 'mrHopperOre2', 'mrHopperOre3'] as const;
	const SLOTS = Array.from({ length: STEP }, (_, index) => index);
	const FURNACE_HOLDS = [6, 5, 4, 5, 4, 6, 6, 4, 7, 6, 5, 5, 6, 5, 5, 16];
	const FURNACE_LENGTH = FURNACE_HOLDS.reduce((sum, ticks) => sum + ticks, 0);
	const FORGE_MS = 3750;
	const ORE_FLY_MS = 350;

	let show = $state(false);
	let lit = $state(0);
	let strikes = $state<Record<number, number>>({});
	let flights = $state<{ slot: number; from: Position; p: number }[]>([]);
	let forgeTime = $state(-1);
	let addedSpins = $state(0);
	let fireLine = $state(0);
	let spill: Position[] = [];
	let epoch = 0;

	const holder = $derived({
		x: box.x,
		y: box.y + Math.min(box.height * 0.38, box.width * 0.15),
		w: box.width,
		h: box.width / 8,
	});
	const titleY = $derived(holder.y - holder.w * 0.066);
	const titleSize = $derived(Math.min(holder.w * 0.075, box.height * 0.23));
	const slotPosition = (slot: number) => ({
		x: holder.x + holder.w * (0.057 + 0.888 * (slot / Math.max(1, STEP - 1))),
		y: holder.y + holder.h * 0.42,
	});
	const oreWidth = $derived(holder.w * 0.1);
	const oreHeight = $derived(oreWidth * 22 / 16);

	const resetMotion = () => {
		epoch++;
		spill = [];
		flights = [];
		strikes = {};
		forgeTime = -1;
		fireLine = 0;
	};
	onDestroy(resetMotion);

	const animate = (duration: number, run: number, render: (p: number) => void) => new Promise<void>((resolve) => {
		const start = performance.now();
		const tick = (now: number) => {
			if (epoch !== run) return resolve();
			const p = Math.min(1, (now - start) / duration);
			render(p);
			if (p < 1) requestAnimationFrame(tick);
			else resolve();
		};
		render(0);
		requestAnimationFrame(tick);
	});

	const cellToMain = (position: Position) => ({
		x: board.x + (reelCenterX(position.reel) - board.pivot.x) * board.scale,
		y: board.y + (rowCenterY(position.row) - board.pivot.y) * board.scale,
	});
	const flyPosition = (from: Position, slot: number, p: number) => {
		const start = cellToMain(from);
		const end = slotPosition(slot);
		return {
			x: Math.round(start.x + (end.x - start.x) * p),
			y: Math.round(start.y + (end.y - start.y) * p - Math.sin(Math.PI * p) * Math.min(76, holder.w * 0.22)),
		};
	};

	const collect = async (positions: Position[], target: number, run: number) => {
		const start = lit;
		const arrivals: Promise<void>[] = [];
		for (const [i, from] of positions.slice(0, Math.max(0, target - start)).entries()) {
			if (epoch !== run) break;
			const slot = start + i;
			flights = [...flights, { from, slot, p: 0 }];
			arrivals.push((async () => {
				await animate(featureScaled(ORE_FLY_MS), run, (p) => {
					flights = flights.map((flight) => flight.slot === slot ? { ...flight, p } : flight);
				});
				if (epoch !== run) return;
				flights = flights.filter((flight) => flight.slot !== slot);
				lit = Math.max(lit, slot + 1);
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'meter_fill', volume: 0.65 });
				await animate(featureScaled(185), run, (p) => { strikes[slot] = p < 0.30 ? 1 : p < 0.69 ? 2 : 3; });
			})());
			await waitForTimeout(featureScaled(118));
		}
		await Promise.all(arrivals);
		if (epoch === run) lit = target;
	};

	const forgeFrame = (time: number) => {
		let ticks = Math.max(0, (time - 460) / 2040) * FURNACE_LENGTH;
		for (let i = 0; i < FURNACE_HOLDS.length; i++) {
			if (ticks < FURNACE_HOLDS[i]) return Math.round(i * Math.max(0, furnace.length - 1) / (FURNACE_HOLDS.length - 1));
			ticks -= FURNACE_HOLDS[i];
		}
		return Math.max(0, furnace.length - 1);
	};

	context.eventEmitter.subscribeOnMount({
		slashMeterShow: ({ points }) => {
			resetMotion();
			lit = points % STEP;
			show = true;
		},
		slashMeterHide: () => {
			resetMotion();
			show = false;
			lit = 0;
		},
		slashMeterAdd: async ({ positions, points, full }) => {
			const target = full ? STEP : points % STEP;
			if (target < lit) {
				lit = Math.max(0, target - positions.length);
				strikes = {};
			}
			const take = Math.max(0, target - lit);
			spill = full ? positions.slice(take) : [];
			await collect(full ? positions : take > 0 ? positions.slice(-take) : [], target, epoch);
		},
		slashUnlock: async ({ added, after }) => {
			const run = epoch;
			addedSpins = added;
			let reacted = false;
			await animate(featureScaled(FORGE_MS), run, (p) => {
				forgeTime = FORGE_MS * p;
				if (forgeTime >= 240 && lit) {
					lit = 0;
					strikes = {};
				}
				if (forgeTime >= 950 && !reacted) {
					reacted = true;
					const state = context.stateGame;
					state.castReaction = { kind: 'winSmall', seq: state.castReaction.seq + 1 };
				}
			});
			if (epoch !== run) return;
			forgeTime = -1;
			const carry = spill.splice(0, after);
			await collect(carry, after, run);
		},
		slashSpinStart: async () => {
			const run = epoch;
			await animate(featureScaled(REF_TIMING.unlock.fireLine * 1000), run, (p) => (fireLine = p));
			if (epoch === run) fireLine = 0;
		},
	});

	const presentation = $derived.by(() => {
		const width = BOARD_SIZES.width * board.scale;
		const height = BOARD_SIZES.height * board.scale;
		const furnaceHeight = Math.min(height * 0.64, width * 0.58);
		const time = forgeTime;
		const into = smooth(time / 390);
		const leave = 1 - smooth((time - 3310) / 440);
		const pour = Math.floor(smooth((time - 270) / 420) * 4) * 12;
		return {
			x1: board.x - width / 2, y1: board.y - height / 2, width, height, furnaceHeight,
			cx: board.x, cy: board.y + height * 0.055, alpha: into * leave,
			hopperX: Math.round(holder.x + holder.w / 2 + (board.x - height * 0.14 - holder.x - holder.w / 2) * into),
			hopperY: Math.round(holder.y + (board.y - height * 0.32 - holder.y) * into),
			pour, trayWidth: Math.min(width * 0.36, holder.w), trayAlpha: 1 - smooth((time - 700) / 180),
			awardAlpha: smooth((time - 1880) / 260) * leave,
		};
	});
</script>

<MainContainer>
	<FadeContainer {show}>
		<Container label="ore-hopper">
			<MineWordmark x={holder.x + holder.w / 2} y={titleY} text={FEATURE_NAMES.extra}
				width={holder.w * 0.9} height={titleSize * 1.4} />
			<Sprite key="mrOreHopper" x={holder.x} y={holder.y} width={holder.w} height={holder.h} />
			{#each SLOTS as slot (slot)}
				{#if slot < lit}
					{@const at = slotPosition(slot)}
					<Sprite key={ORE_KEYS[(strikes[slot] ?? 3) - 1]} label={`ore-slot-${slot}`}
						anchor={{ x: 0.5, y: 17 / 22 }} x={at.x} y={at.y} width={oreWidth} height={oreHeight} />
				{/if}
			{/each}
			{#each flights as flight (flight.slot)}
				{@const at = flyPosition(flight.from, flight.slot, flight.p)}
				<Sprite key="bbH1" label="ore-in-flight" anchor={0.5} x={at.x} y={at.y}
					width={oreWidth * (1.3 - flight.p * 0.57)} height={oreWidth * (1.3 - flight.p * 0.57)} />
			{/each}
		</Container>

		{#if forgeTime >= 0}
			{@const p = presentation}
			{@const frame = furnace[forgeFrame(forgeTime)]}
			<Container label="smelter-presentation">
				<Graphics draw={(g) => {
					g.clear().rect(p.x1, p.y1, p.width, p.height)
						.fill({ color: 0x160e14, alpha: p.alpha * 0.80 });
				}} />
				{#if frame}
					<BaseSprite label="smelter-furnace" texture={frame} alpha={p.alpha} anchor={0.5}
						x={p.cx} y={p.cy} height={p.furnaceHeight} width={p.furnaceHeight * frame.width / frame.height} />
				{/if}
				{#if p.trayAlpha > 0}
					<Container label="ore-hopper-pour" x={p.hopperX} y={p.hopperY} angle={p.pour} alpha={p.trayAlpha}>
						<Sprite key="mrOreHopper" anchor={{ x: 0.5, y: 0 }} width={p.trayWidth} height={p.trayWidth / 8} />
						{#each SLOTS as slot (slot)}
							{#if forgeTime - 310 < (STEP - slot) * 34}
								<Sprite key="mrHopperOre3" anchor={{ x: 0.5, y: 17 / 22 }}
									x={p.trayWidth * (-0.443 + slot / Math.max(1, STEP - 1) * 0.888)}
									y={p.trayWidth * 0.054} width={p.trayWidth / 10} height={p.trayWidth * 0.1375} />
							{/if}
						{/each}
					</Container>
					{#each SLOTS as slot (slot)}
						{@const q = (forgeTime - 310 - slot * 27) / 360}
						{#if q > 0 && q < 1}
							<Sprite key="bbH1" label="ore-pouring" anchor={0.5}
								x={Math.round(p.hopperX + p.trayWidth * 0.32 + (p.cx - p.hopperX - p.trayWidth * 0.32) * q)}
								y={Math.round(p.hopperY + (p.cy - p.furnaceHeight * 0.14 - p.hopperY) * q * q)}
								width={p.trayWidth * 0.085} height={p.trayWidth * 0.085} />
						{/if}
					{/each}
				{/if}
				{#if addedSpins > 0 && p.awardAlpha > 0}
					<Container label="smelter-extra-spins" alpha={clamp01(p.awardAlpha)}>
						<GoldText x={p.cx} y={p.cy + p.furnaceHeight * 0.58} text={`+${addedSpins}`}
							fontSize={p.furnaceHeight * 0.21} maxWidth={p.width * 0.5}
							fontFamily={DISPLAY_FONT} fontWeight={DISPLAY_FONT_WEIGHT} />
					</Container>
				{/if}
			</Container>
		{/if}
		{#if fireLine > 0}
			{@const left = board.x - BOARD_SIZES.width * board.scale / 2}
			<FlameFrame rect={{ x: left, y: board.y + BOARD_SIZES.height * board.scale / 2,
				width: Math.max(20, BOARD_SIZES.width * board.scale * Math.min(1, fireLine * 1.4)), height: 0 }}
				t={fireLine * 3} alpha={fireLine < 0.8 ? 1 : (1 - fireLine) / 0.2} strength={1.2} />
		{/if}
	</FadeContainer>
</MainContainer>
