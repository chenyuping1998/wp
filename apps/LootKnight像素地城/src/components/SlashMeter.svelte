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
	import { MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { Container, Sprite } from 'pixi-svelte';
	import { waitForTimeout } from 'utils-shared/wait';

	import { getContext } from '../game/context';
	import { hudLayout } from '../game/hudLayout';
	import { displayWide } from '../game/displayText';
	import { BONE, GOLD } from '../game/palette';
	import { dotsWide, EM, evenDot } from '../game/pixelText';
	import { REF_TIMING } from '../game/refTiming';
	import { featureScaled } from '../game/timeScale';
	import { FEATURE_NAMES, FEATURE_RULES } from '../game/featureRules';
	import { reelCenterX, rowCenterY, BOARD_ART_DOT, BOARD_SIZES } from '../game/constants';
	import Plate from './Plate.svelte';
	import PixelText from './PixelText.svelte';
	import DisplayText from './DisplayText.svelte';
	import FlameFrame from './FlameFrame.svelte';

	/**
	 * TITLE CHASE lap meter (SPEC §0 ③, §2.4): FEATURE_RULES.slashStep pips (Hairpin
	 * Heat: 10), one per cell a car drives; when full an EXTRA LAP unlocks. Both
	 * labels read FEATURE_NAMES.extra. Beats:
	 *
	 *   slashMeterAdd   a key flies from each new WILD to its socket in the meter, one
	 *                   at a time (`sparks`); the meter shows points % step, or full
	 *                   when this spin unlocks
	 *   slashUnlock     the reward panel grows in over the board (+3 spins),
	 *                   holds 2 s while the meter counts down (the source's 3.75 s
	 *                   spread over the pips, the last 1.0 s), then shrinks into the meter
	 *   slashSpinStart  a flame line burns along the bottom of the board; the
	 *                   five reels then spin framed (Anticipations.svelte)
	 *
	 * Dress: a rack for the keys, a sunken plate cut to them, with
	 * meter_pip_unlit / meter_pip_lit (18x24 dots) on every hook; the reward panel
	 * is a panel cut to its words; the line along the board's bottom
	 * is the warning frame's (game/runningLight.ts).
	 */
	const context = getContext();
	const hud = $derived(hudLayout(context));
	const box = $derived(hud.meter);
	// narrow meter (hudLayout compactMeter: pop-out S, and beside the bar at
	// 800x450): the label runs across the meter's whole
	// width, untracked, and sits a little higher (hudLayout gives it the room):
	// at 0.17 x the box height it came out 8 px (self-check 2026-11-17 [195])
	const label = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout().scale;
		const wide = dotsWide(FEATURE_NAMES.extra);
		const dot = evenDot((hud.compactMeter ? box.width / wide : Math.min((box.height * 0.22) / EM, (box.width * 0.9) / wide)) * main) / main;
		return { y: hud.compactMeter ? box.y - box.width * 0.02 : box.y + box.height * 0.11, dot, size: dot * EM };
	});
	const STEP = FEATURE_RULES.slashStep;

	let show = $state(false);
	let lit = $state(0);
	/** the keys in the air: from a road cell to a socket */
	let sparks = $state<{ id: number; from: { x: number; y: number }; to: number; t: number }[]>([]);
	let panel = $state(0);
	let panelShrink = $state(0);
	let panelAdded = $state(0);
	let fireLine = $state(0);
	let ready = $state(false);

	const animate = (ms: number, step: (p: number) => void) =>
		new Promise<void>((resolve) => {
			const start = performance.now();
			const frame = (now: number) => {
				const p = Math.min(1, (now - start) / ms);
				step(p);
				if (p < 1) requestAnimationFrame(frame);
				else resolve();
			};
			requestAnimationFrame(frame);
		});

	/** board cell -> MainContainer coordinates */
	const cellToMain = (position: Position) => {
		const b = context.stateGameDerived.boardLayout();
		return {
			x: b.x + (reelCenterX(position.reel) - b.pivot.x) * b.scale,
			y: b.y + (rowCenterY(position.row) - b.pivot.y) * b.scale,
		};
	};
	/** a key's picture (hud/meter_pip_*.png), the closest and the widest the keys hang, and the rack's height: in dots */
	const KEY = { w: 18, h: 24, close: 12, wide: 20, rack: 34, ends: 10 };
	/** the rack: STEP keys hung evenly on a sunken plate, in the middle of the
	 *  room between the label and the box's bottom; everything on whole dots */
	const rack = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout().scale;
		const top = label.y + label.size * 0.6;
		const bottom = box.y + box.height;
		const dot = evenDot(Math.min(box.width / (STEP * KEY.close + KEY.ends), (bottom - top) / KEY.rack) * main) / main;
		const pitch = Math.min(KEY.wide, 2 * Math.floor((box.width / dot - KEY.ends) / STEP / 2));
		return { x: box.x + box.width / 2, y: (top + bottom) / 2, dot, pitch, width: STEP * pitch + KEY.ends };
	});
	const pipX = (i: number) => rack.x + (i - (STEP - 1) / 2) * rack.pitch * rack.dot;
	/** a key in the air has the board's dots until it hangs */
	const flying = $derived(BOARD_ART_DOT * context.stateGameDerived.boardLayout().scale);
	/** the unlock drain keeps the source's length (6 pips: 5 x meterPip + 1.0 s) whatever STEP is */
	const DRAIN_PIP = (REF_TIMING.meterPip * 5) / Math.max(1, STEP - 1);

	let sparkId = 0;

	context.eventEmitter.subscribeOnMount({
		slashMeterShow: ({ points }) => {
			lit = points % STEP;
			ready = false;
			show = true;
		},
		slashMeterHide: () => {
			show = false;
			panel = 0;
			fireLine = 0;
		},
		slashMeterAdd: async ({ positions, points, full }) => {
			const target = full ? STEP : points % STEP;
			const start = lit;
			for (let i = 0; i < positions.length; i++) {
				const id = ++sparkId;
				const from = cellToMain(positions[i]);
				sparks = [...sparks, { id, from, to: Math.min(STEP - 1, start + i), t: 0 }];
				const flight = animate(featureScaled(420), (p) => {
					sparks = sparks.map((spark) => (spark.id === id ? { ...spark, t: p } : spark));
				}).then(() => {
					sparks = sparks.filter((spark) => spark.id !== id);
					lit = Math.min(target, Math.max(lit, start + i + 1 > STEP ? target : start + i + 1));
					context.eventEmitter.broadcast({ type: 'soundCue', name: 'meter_fill', volume: 0.7 });
				});
				await waitForTimeout(featureScaled(140));
				if (i === positions.length - 1) await flight;
			}
			lit = target;
			ready = full;
		},
		slashUnlock: async ({ added, after }) => {
			panelAdded = added;
			panelShrink = 0;
			const drain = (async () => {
				for (let i: number = STEP; i > 0; i--) {
					await waitForTimeout(featureScaled((i === 1 ? 1.0 : DRAIN_PIP) * 1000));
					lit = i - 1;
				}
			})();
			await animate(featureScaled(REF_TIMING.unlock.panelIn * 1000), (p) => (panel = p));
			await waitForTimeout(featureScaled(REF_TIMING.unlock.hold * 1000));
			await animate(featureScaled(REF_TIMING.unlock.panelOut * 1000), (p) => (panelShrink = p));
			panel = 0;
			await drain;
			lit = after;
			ready = after >= STEP;
		},
		slashSpinStart: async () => {
			await animate(featureScaled(REF_TIMING.unlock.fireLine * 1000), (p) => (fireLine = p));
			fireLine = 0;
		},
	});

	/** the reward panel in the board's dots: the spin's name over how many are won */
	const reward = { width: displayWide(FEATURE_NAMES.extra) + 44, height: 84 };
	// over the board's centre, shrinking into the meter
	const panelBox = $derived.by(() => {
		const b = context.stateGameDerived.boardLayout();
		const cx = b.x;
		const cy = b.y;
		const tx = box.x + box.width / 2;
		const ty = box.y + box.height / 2;
		const k = panelShrink;
		const scale = (0.2 + 0.8 * Math.sin((Math.min(1, panel) * Math.PI) / 2)) * (1 - 0.85 * k);
		return { x: cx + (tx - cx) * k, y: cy + (ty - cy) * k, dot: BOARD_ART_DOT * b.scale, scale, alpha: 1 - 0.6 * k };
	});

	const fireLineBox = $derived.by(() => {
		const b = context.stateGameDerived.boardLayout();
		return {
			x: b.x - (BOARD_SIZES.width * b.scale) / 2,
			y: b.y + (BOARD_SIZES.height * b.scale) / 2,
			w: BOARD_SIZES.width * b.scale,
		};
	});
</script>

<MainContainer>
	<FadeContainer {show}>
		<PixelText x={box.x + box.width / 2} y={label.y} text={FEATURE_NAMES.extra} dot={label.dot} fill={ready ? BONE : GOLD} edge />
		<!-- the rack, a key or its empty place on every hook -->
		<Plate
			name="pl_well"
			x={rack.x - (rack.width * rack.dot) / 2}
			y={rack.y - (KEY.rack * rack.dot) / 2}
			width={rack.width * rack.dot}
			height={KEY.rack * rack.dot}
			dot={rack.dot}
		/>
		{#each Array.from({ length: STEP }, (_, i) => i) as i (i)}
			<Sprite key={i < lit ? 'bbMeterPipLit' : 'bbMeterPipUnlit'} anchor={0.5} x={pipX(i)} y={rack.y} width={KEY.w * rack.dot} height={KEY.h * rack.dot} />
		{/each}
		<!-- a key for every road cell flies to its hook -->
		<Container>
			{#each sparks as { id, from, to, t: p } (id)}
				{@const dot = p < 0.85 ? flying : rack.dot}
				<Sprite
					key="bbMeterPipLit"
					anchor={0.5}
					x={from.x + (pipX(to) - from.x) * p}
					y={from.y + (rack.y - from.y) * p - Math.sin(p * Math.PI) * 80}
					width={KEY.w * dot}
					height={KEY.h * dot}
				/>
			{/each}
		</Container>
		{#if fireLine > 0}
			{@const f = fireLineBox}
			<!-- a line of light runs along the bottom edge of the board, left to right -->
			<FlameFrame
				rect={{ x: f.x, y: f.y, width: Math.max(20, f.w * Math.min(1, fireLine * 1.4)), height: 0 }}
				t={fireLine * 3}
				alpha={fireLine < 0.8 ? 1 : (1 - fireLine) / 0.2}
				dot={flying}
			/>
		{/if}
		{#if panel > 0}
			{@const { dot, ...p } = panelBox}
			<Container x={p.x} y={p.y} scale={p.scale} alpha={p.alpha}>
				<Plate
					name="pl_panel"
					x={(-reward.width * dot) / 2}
					y={(-reward.height * dot) / 2}
					width={reward.width * dot}
					height={reward.height * dot}
					{dot}
				/>
				<DisplayText x={0} y={-10 * dot} text={FEATURE_NAMES.extra} {dot} metal="bone" />
				<DisplayText x={0} y={12 * dot} text={`+${panelAdded}`} {dot} size={2} />
			</Container>
		{/if}
	</FadeContainer>
</MainContainer>
