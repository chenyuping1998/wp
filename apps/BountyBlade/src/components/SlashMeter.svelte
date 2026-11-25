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
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { waitForTimeout } from 'utils-shared/wait';

	import { getContext } from '../game/context';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT, TITLE_FONT, TITLE_FONT_WEIGHT } from '../game/fonts';
	import { hudLayout } from '../game/hudLayout';
	import { UI_COLORS } from '../game/palette';
	import { REF_TIMING } from '../game/refTiming';
	import { featureScaled } from '../game/timeScale';
	import { FEATURE_RULES } from '../game/featureRules';
	import { reelCenterX, rowCenterY, BOARD_SIZES } from '../game/constants';
	import GoldText from './GoldText.svelte';
	import FlameFrame from './FlameFrame.svelte';

	/**
	 * SUPER BOUNTY HUNT meter (SPEC §0 ③, §2.4): six pips, one per WILD a VOLLEY
	 * lands; at six a SLASH SPIN unlocks. Beats:
	 *
	 *   slashMeterAdd   a spark flies from each new WILD to the meter, one pip
	 *                   lights per spark; the meter shows points % 6, or full
	 *                   when this spin unlocks
	 *   slashUnlock     the reward panel grows in over the board (+3 spins),
	 *                   holds 2 s while the meter counts 6 -> 0 (0.55 s a pip,
	 *                   the last 1.0 s), then shrinks into the meter
	 *   slashSpinStart  a flame line burns along the bottom of the board; the
	 *                   five reels then spin framed (Anticipations.svelte)
	 *
	 * Dress (2026-11-14 art): the holder hud/meter_holder.png (six pockets at
	 * 15.5 % + 13.7 % steps of its width) with a kunai standing in each pocket,
	 * meter_pip_lit (red tassel) or meter_pip_unlit; the reward panel is the
	 * hanging scroll hud/scroll_panel.png (text on its paper); the flame line is
	 * a row of the fx/flame loop (FlameFrame).
	 */
	const context = getContext();
	const hud = $derived(hudLayout(context));
	const box = $derived(hud.meter);
	// narrow meter (hudLayout compactMeter: pop-out S, and beside the bar at
	// 800x450): the label runs across the meter's whole
	// width, untracked, and sits a little higher (hudLayout gives it the room):
	// at 0.17 x the box height it came out 8 px (self-check 2026-11-17 [195])
	const label = $derived(
		hud.compactMeter
			? { y: box.y - box.width * 0.02, size: box.width * 0.17, maxWidth: box.width, spacing: 0 }
			: { y: box.y + box.height * 0.11, size: box.height * 0.17, maxWidth: box.width * 0.9, spacing: 2 },
	);
	const STEP = FEATURE_RULES.slashStep;

	let show = $state(false);
	let lit = $state(0);
	let sparks = $state<{ id: number; from: { x: number; y: number }; t: number }[]>([]);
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
	/** the holder fitted into the bottom of the box (923x198) and its pockets */
	const holder = $derived.by(() => {
		const w = box.width;
		const h = (w * 198) / 923;
		return { x: box.x, y: box.y + box.height - h, w, h };
	});
	const pipX = (i: number) => holder.x + holder.w * (0.155 + 0.137 * i);
	const pipY = $derived(holder.y + holder.h * 0.5);
	/** kunai drawn point down into its pocket, the ring above the holder */
	const pip = $derived({ h: Math.min(box.height * 0.5, holder.w * 0.26), w: Math.min(box.height * 0.5, holder.w * 0.26) * 0.5 });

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
				sparks = [...sparks, { id, from, t: 0 }];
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
					await waitForTimeout(featureScaled((i === 1 ? 1.0 : REF_TIMING.meterPip) * 1000));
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

	// the reward panel, over the board's centre, shrinking into the meter
	const panelBox = $derived.by(() => {
		const b = context.stateGameDerived.boardLayout();
		const h = BOARD_SIZES.height * b.scale * 0.78;
		const w = (h * 571) / 900;
		const cx = b.x;
		const cy = b.y;
		const tx = box.x + box.width / 2;
		const ty = box.y + box.height / 2;
		const k = panelShrink;
		const scale = (0.2 + 0.8 * Math.sin((Math.min(1, panel) * Math.PI) / 2)) * (1 - 0.85 * k);
		return { x: cx + (tx - cx) * k, y: cy + (ty - cy) * k, w: w * scale, h: h * scale, alpha: 1 - 0.6 * k };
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
		<GoldText
			x={box.x + box.width / 2}
			y={label.y}
			text="SLASH SPIN"
			fontSize={label.size}
			maxWidth={label.maxWidth}
			letterSpacing={label.spacing}
			fill={ready ? UI_COLORS.vermilion : UI_COLORS.gold}
			fontFamily={TITLE_FONT}
			fontWeight={TITLE_FONT_WEIGHT}
		/>
		{#each Array(STEP) as _, i (i)}
			<Sprite
				key={i < lit ? 'bbMeterPipLit' : 'bbMeterPipUnlit'}
				anchor={{ x: 0.5, y: 0.82 }}
				x={pipX(i)}
				y={pipY}
				width={i < lit ? pip.w * (268 / 261) : pip.w}
				height={pip.h}
			/>
		{/each}
		<Sprite key="bbMeterHolder" x={holder.x} y={holder.y} width={holder.w} height={holder.h} />
		<Graphics
			draw={(g) => {
				g.clear();
				for (const spark of sparks) {
					const p = spark.t;
					const tx = pipX(Math.min(STEP - 1, lit));
					const x = spark.from.x + (tx - spark.from.x) * p;
					const y = spark.from.y + (pipY - spark.from.y) * p - Math.sin(p * Math.PI) * 80;
					g.circle(x, y, 10).fill({ color: 0xfff0c0, alpha: 0.9 });
					g.circle(x, y, 18).fill({ color: 0xffb040, alpha: 0.35 });
				}
			}}
		/>
		{#if fireLine > 0}
			{@const f = fireLineBox}
			<!-- the flame line burns along the bottom edge of the board, left to right -->
			<FlameFrame
				rect={{ x: f.x, y: f.y, width: Math.max(20, f.w * Math.min(1, fireLine * 1.4)), height: 0 }}
				t={fireLine * 3}
				alpha={fireLine < 0.8 ? 1 : (1 - fireLine) / 0.2}
				strength={1.2}
			/>
		{/if}
		{#if panel > 0}
			{@const p = panelBox}
			<Container x={p.x} y={p.y} alpha={p.alpha}>
				<Sprite key="bbScrollPanel" anchor={0.5} width={p.w} height={p.h} />
				<!-- text on the scroll's paper (x 14-80 %, y 18-86 % of the picture) -->
				<GoldText x={-p.w * 0.03} y={-p.h * 0.1} text="SLASH SPIN" fontSize={p.h * 0.075} maxWidth={p.w * 0.6} variant="ink" fontFamily={TITLE_FONT} fontWeight={TITLE_FONT_WEIGHT} />
				<GoldText x={-p.w * 0.03} y={p.h * 0.1} text={`+${panelAdded}`} fontSize={p.h * 0.16} maxWidth={p.w * 0.6} fill={UI_COLORS.vermilion} stroke={UI_COLORS.ink} fontFamily={DISPLAY_FONT} fontWeight={DISPLAY_FONT_WEIGHT} />
			</Container>
		{/if}
	</FadeContainer>
</MainContainer>
