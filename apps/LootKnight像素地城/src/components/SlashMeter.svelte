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
	import { FEATURE_NAMES, FEATURE_RULES } from '../game/featureRules';
	import { reelCenterX, rowCenterY, BOARD_SIZES } from '../game/constants';
	import GoldText from './GoldText.svelte';
	import FlameFrame from './FlameFrame.svelte';

	/**
	 * TITLE CHASE lap meter (SPEC §0 ③, §2.4): FEATURE_RULES.slashStep pips (Hairpin
	 * Heat: 10), one per cell a car drives; when full an EXTRA LAP unlocks. Both
	 * labels read FEATURE_NAMES.extra. Beats:
	 *
	 *   slashMeterAdd   a spark flies from each new WILD to the meter, one pip
	 *                   lights per spark (one at a time); the meter shows points % step, or full
	 *                   when this spin unlocks
	 *   slashUnlock     the reward panel grows in over the board (+3 spins),
	 *                   holds 2 s while the meter counts down (the source's 3.75 s
	 *                   spread over the pips, the last 1.0 s), then shrinks into the meter
	 *   slashSpinStart  a flame line burns along the bottom of the board; the
	 *                   five reels then spin framed (Anticipations.svelte)
	 *
	 * Dress (1123C): the ten-socket holder hud/meter_holder.png (1561x198; its
	 * sockets from manifest_1123.json, METER_SOCKETS below) with meter_pip_unlit /
	 * meter_pip_lit (117x117) in each; the reward panel is the flag-topped plate
	 * hud/unlock_panel.png (text on its face); the line along the board's bottom
	 * is the kerb warning frame (FlameFrame: old-gold-and-cream kerb + sparks, 1123D; red is
	 * kept for the car's own omen).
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
	/** hud/meter_holder.png and its ten sockets [x, y, w, h] (manifest_1123.json `sockets`, art px) */
	const HOLDER_ART = { w: 1561, h: 198 };
	const METER_SOCKETS = [
		[81, 39, 112, 117], [211, 39, 111, 117], [339, 39, 112, 117], [470, 39, 111, 117], [599, 39, 111, 117],
		[728, 39, 111, 117], [858, 39, 111, 117], [987, 39, 111, 117], [1116, 39, 111, 117], [1246, 39, 111, 117],
	] as const;
	/** the holder at the box's width and its own aspect (1561x198: flatter than the box was laid out
	 *  for), centred in the room between the label and the box's bottom */
	const holder = $derived.by(() => {
		const w = box.width;
		const h = (w * HOLDER_ART.h) / HOLDER_ART.w;
		const top = label.y + label.size * 0.6;
		const bottom = box.y + box.height;
		return { x: box.x, y: Math.max(top, (top + bottom) / 2 - h / 2), w, h };
	});
	const k = $derived(holder.w / HOLDER_ART.w);
	/** a pip's centre (STEP is 10 = the art's ten sockets; a different STEP spreads over them) */
	const socketOf = (i: number) => METER_SOCKETS[Math.min(METER_SOCKETS.length - 1, Math.round((i * (METER_SOCKETS.length - 1)) / Math.max(1, STEP - 1)))];
	const pipX = (i: number) => holder.x + (socketOf(i)[0] + socketOf(i)[2] / 2) * k;
	const pipY = $derived(holder.y + (METER_SOCKETS[0][1] + METER_SOCKETS[0][3] / 2) * k);
	const pip = $derived({ w: 112 * k, h: 117 * k });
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

	// the reward panel, over the board's centre, shrinking into the meter
	const panelBox = $derived.by(() => {
		const b = context.stateGameDerived.boardLayout();
		// hud/unlock_panel.png (697x228: a cream plate under two crossed chequered flags)
		const w = BOARD_SIZES.width * b.scale * 0.56;
		const h = (w * 228) / 697;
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
			text={FEATURE_NAMES.extra}
			fontSize={label.size}
			maxWidth={label.maxWidth}
			letterSpacing={label.spacing}
			fill={ready ? UI_COLORS.paper : UI_COLORS.gold}
			fontFamily={TITLE_FONT}
			fontWeight={TITLE_FONT_WEIGHT}
		/>
		<!-- the ten-socket holder, a pip in every socket (lit / unlit art) -->
		<Sprite key="bbMeterHolder" x={holder.x} y={holder.y} width={holder.w} height={holder.h} />
		{#each Array.from({ length: STEP }, (_, i) => i) as i (i)}
			<Sprite key={i < lit ? 'bbMeterPipLit' : 'bbMeterPipUnlit'} anchor={0.5} x={pipX(i)} y={pipY} width={pip.w} height={pip.h} />
		{/each}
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
			<!-- the kerb line runs along the bottom edge of the board, left to right -->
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
				<Sprite key="hhUnlockPanel" anchor={0.5} width={p.w} height={p.h} />
				<!-- text on the plate's cream face (x 6-94 %, y 30-94 % of the picture): the title left, the added spins right -->
				<GoldText x={-p.w * 0.13} y={p.h * 0.13} text={FEATURE_NAMES.extra} fontSize={p.h * 0.22} maxWidth={p.w * 0.52} variant="ink" fontFamily={TITLE_FONT} fontWeight={TITLE_FONT_WEIGHT} />
				<GoldText x={p.w * 0.29} y={p.h * 0.13} text={`+${panelAdded}`} fontSize={p.h * 0.42} maxWidth={p.w * 0.26} fill={UI_COLORS.indigo} stroke={UI_COLORS.paper} fontFamily={DISPLAY_FONT} fontWeight={DISPLAY_FONT_WEIGHT} />
			</Container>
		{/if}
	</FadeContainer>
</MainContainer>
