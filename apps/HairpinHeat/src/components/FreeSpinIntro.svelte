<script lang="ts" module>
	export type EmitterEventFreeSpinIntro =
		| { type: 'freeSpinIntroShow' }
		| { type: 'freeSpinIntroHide' }
		| { type: 'freeSpinIntroUpdate'; totalFreeSpins: number; bonusType: 'FG' | 'SFG'; extraSpins?: number };
</script>

<script lang="ts">
	import { UI_COLORS } from '../game/palette';
	import { onDestroy } from 'svelte';
	import { TITLE_FONT, TITLE_FONT_WEIGHT, DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { featureTimeScale } from '../game/timeScale';
	import { CanvasSizeRectangle } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { waitForResolve } from 'utils-shared/wait';
	import { Container, Sprite } from 'pixi-svelte';
	import Petals from './Petals.svelte';

	import { getContext } from '../game/context';
	import { canvasLine, gameText } from '../game/i18nText';
	import { FEATURE_NAMES } from '../game/featureRules';
	import { stateGame } from '../game/stateGame.svelte';
	import { MainContainer } from 'components-layout';
	import PressToContinue from './PressToContinue.svelte';
	import { shouldAutoAdvance } from '../game/autoAdvance';
	import FreeSpinAnimation, { SIGN_DROP_MS } from './FreeSpinAnimation.svelte';
	import FxBurst from './FxBurst.svelte';
	import GoldText from './GoldText.svelte';
	import CardCast from './CardCast.svelte';
	import { cardCastNow, clipEventTime, preloadCardCast, type CardAct } from '../game/cardCast';
	import { CAST_BIG } from '../game/castBigTimeline';

	const context = getContext();

	let show = $state(false);
	let freeSpinsFromEvent = $state(0);
	let oncomplete = $state(() => {});

	// The description panel is for the moment a feature OPENS, not for every time
	// this component is shown: retriggers reuse the same event to slam a "+N" onto
	// the plaque, and re-explaining the rules on a retrigger is noise in the middle
	// of a feature the player is already inside.
	let isEntry = $state(true);
	// The reference's entry card is the plain CONGRATULATIONS / YOU HAVE WON N
	// FREE SPINS / START panel (SPEC §2.6): no tier, no rules panel. The plaque
	// below carries the count for entry and retrigger alike until the themed
	// panel art exists.
	
	const showPanel = false;

	// "FREE SPINS" and "AWARDED", both translated. On the entry card they compose
	// the header strip's one line — "AWARDED 10 FREE SPINS" — which is where the
	// reference puts its count; on a retrigger they stay the plaque's two labels.
	// SPEC §3.3: CONGRATULATIONS / YOU HAVE WON / N / FREE SPINS, hint START
	// SPEC §2.6: the feature's name, then "10 FREE SPINS", waiting for START
	let bonusType = $state<'FG' | 'SFG'>('FG');
	const title = $derived(bonusType === 'SFG' ? FEATURE_NAMES.sfg : FEATURE_NAMES.fg);
	const lead = canvasLine(gameText('youHaveWon'));
	const subtitle = canvasLine(gameText('freeSpins'));

	// ── the entry card's geometry, from the reference ─────────────────────────
	//
	// Measured off the WE SPLIT screenshot the user supplied (1421x808):
	// title at 0.136 of the height, one panel from 0.208 to 0.780 spanning
	// 0.32..0.70 of the width, character down the left edge at full height, click
	// prompt at 0.968. See FeatureSplashPanel for the rest.
	//
	// The PLAQUE does not appear on entry any more. It is the retrigger's card
	// now: the reference's entry has no plaque, and with one the announcement was
	// two objects — a wooden sign saying FREE SPINS floating above a panel saying
	// what the feature is — where the reference has one. The plaque's drop, slam
	// and burst are untouched and still play on every "+N".
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const titleY = $derived(layout.height * 0.145);
	// Centred, not top-weighted. It was at 0.24 of the height with the card hanging
	// off that point; the user's read was that it sat too high, and it did — the
	// title above it plus a top-anchored card left the whole lower half empty.
	const panelCenterY = $derived(layout.height * 0.54);
	const portraitEntry = $derived(context.stateLayoutDerived.canvasSizes().width < context.stateLayoutDerived.canvasSizes().height);
	const panelWidth = $derived(Math.min(layout.width * (portraitEntry ? 0.88 : 0.4), portraitEntry ? 960 : 620));
	// Content-driven, with a floor. The reference's card is tall because its copy
	// runs to seven lines; ours runs to four, and forcing the same proportion left
	// a third of the card empty under the last line.
	const panelMinHeight = $derived(layout.height * 0.26);


	// The character: the rival, drawn on the NEAR side of the scrim so the dimming does not touch her.
	// The side-strip rival stands down while an entry card is up: freeSpinIntroUpdate sets
	// stateGame.featureSplashShow = isEntry (Cast.svelte hides on it) and freeSpinIntroHide clears it,
	// so only one of her is on screen (fixed 11-26 after 1126J; the outro does the same in
	// bookEventHandlerMap freeSpinEnd).

	// The number's slam, timed against the plaque's drop.
	//
	// The sign drops with backOut, which reaches its target well before the tween
	// ends, so the lead is shorter than SIGN_DROP_MS: the number starts falling
	// while the sign is arriving and makes contact just as it settles. Holding the
	// number invisible for the lead matters — at 3x it is wider than the sign, and
	// slamming during the drop threw a giant numeral across the whole board.
	//
	// On the entry card there is no plaque any more, but the same three constants
	// drive the header strip's arrival, so the count still lands rather than
	// appearing.
	const LEAD_S = (SIGN_DROP_MS * 0.6) / 1000;
	const SLAM_S = 0.3;
	const SETTLE_S = 0.35;

	let animT = $state(-1);
	let burstShown = $state(false);
	let raf = 0;

	// Time is accumulated frame-by-frame against timeScale() rather than divided
	// out of a fixed start stamp, so toggling turbo mid-animation changes the rate
	// from here on instead of jumping the number to a different pose. Same reason
	// Searchlights passes duration at .set() time.
	// Review 2026-11-18: the slam used to start at once and play out under the
	// poster transition, so the player only ever saw a number already resting.
	// The clock now waits for the cover to clear (stateGame.sceneCovered), the
	// same gate FreeSpinAnimation uses for the card's drop, so both run together.
	let shake = $state(0);
	const startNumberAnim = (immediate: boolean) => {
		cancelAnimationFrame(raf);
		animT = -1;
		burstShown = false;
		let impactFired = false;
		let last = performance.now();
		const tick = (now: number) => {
			const dt = Math.min(0.05, (now - last) / 1000) * featureTimeScale();
			last = now;
			raf = requestAnimationFrame(tick);
			if (animT < 0) {
				if (immediate || !stateGame.sceneCovered) animT = 0;
				return;
			}
			animT += dt;
			if (!impactFired && animT >= LEAD_S + SLAM_S) {
				impactFired = true;
				burstShown = true;
				shake = 1;
				context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_multiplier_landing' });
			}
			if (shake > 0) shake = Math.max(0, shake - dt * 3.2);
		};
		raf = requestAnimationFrame(tick);
	};

	const stopNumberAnim = () => {
		cancelAnimationFrame(raf);
		animT = -1;
		burstShown = false;
	};
	onDestroy(stopNumberAnim);

	const numberPose = $derived.by(() => {
		// -1 is "never started" — hold the resting pose so a stray render before
		// freeSpinIntroUpdate never shows a 3x number.
		if (animT < 0) return { scale: 3, rotation: 0, glow: 0, alpha: 0 };
		// lead: sign still dropping, number withheld entirely
		if (animT < LEAD_S) return { scale: 3, rotation: 0, glow: 0, alpha: 0 };
		if (animT < LEAD_S + SLAM_S) {
			// accelerating drop from 3x: the fall, not an ease-in-out settle
			const p = (animT - LEAD_S) / SLAM_S;
			return { scale: 3 - 2 * p * p, rotation: 0, glow: 0.18, alpha: 1 };
		}
		const t = animT - LEAD_S - SLAM_S;
		const settle = t < SETTLE_S ? 1 - 0.14 * Math.sin((t / SETTLE_S) * Math.PI) : 1;
		// a heartbeat every 1.6 s so the waiting card is never still
		const beat = Math.max(0, Math.sin(((t % 1.6) / 1.6) * Math.PI * 2)) ** 6;
		return {
			scale: settle * (1 + 0.035 * Math.sin(t * 2.1) + 0.08 * beat),
			rotation: 0.04 * Math.sin(t * 1.7),
			glow: 0.45 + 0.22 * Math.sin(t * 2.6) + 0.4 * beat,
			alpha: 1,
		};
	});

	// ── the card's size (same formula as FreeSpinAnimation) and the posters ──
	const board = $derived(context.stateGameDerived.boardLayout());
	const cardW = $derived(Math.min(board.width * board.scale * 0.8, layout.width * 0.94));
	const cardH = $derived((cardW * 607) / 1318);
	/**
	 * The rival driver jumps in beside the card: FG and SFG alike (SFG larger). `w` is the slot's width as
	 * before; the figure keeps the slot's height (w × 900/710). 1126J: she is her Spine rig (CardCast), drawn
	 * exactly where and as tall as the still people/rival.png was (402×1024, crown to soles); the still is the
	 * fallback for a showing whose rig is missing or not yet loaded.
	 */
	const PERSON_ASPECT = 402 / 1024;
	preloadCardCast('rival');
	/** posterPose: each figure is thrown in from this card time (s) and lands POSTER_FLY later */
	const POSTER_START = 0.25;
	const POSTER_FLY = 0.28;
	/**
	 * Her beat on the card's clock: she flies in in her rest pose, and her win_big starts so that its `pump`
	 * (keyed in the rig, read here) falls on the count's slam (LEAD_S + SLAM_S): the wind-up as she lands,
	 * the fist on the impact, then idle while the card waits for START. A rig without the event pumps from
	 * the landing.
	 */
	let pumpAt: number | null | undefined;
	const pumpTime = () => {
		if (pumpAt === undefined) {
			const rig = cardCastNow('rival');
			if (rig === undefined) return null;
			// a drawn big reaction (castBigTimeline) lands its high point at peakS; the rig's own at `pump`
			pumpAt = rig ? (CAST_BIG.rival?.peakS ?? clipEventTime(rig, 'win_big', 'pump')) : null;
		}
		return pumpAt;
	};
	const introAct = $derived.by<CardAct>(() => {
		const pump = pumpTime();
		const start = pump === null ? POSTER_START + POSTER_FLY : Math.max(POSTER_START, LEAD_S + SLAM_S - pump);
		return animT >= start ? { clip: 'win_big', seq: 1 } : { clip: 'idle', seq: 0 };
	});
	const posters = $derived.by(() => {
		const portrait = portraitEntry;
		if (portrait) {
			const w = cardW * (bonusType === 'SFG' ? 0.42 : 0.36);
			const y = -cardH * 0.5 - w * 0.62;
			// above the card's centre: no side to turn to, she keeps the still's facing
			return [{ key: 'hhRival', x: 0, y, rot: -0.03, w, from: -1, facing: 'left' as const }];
		}
		const w = cardH * (bonusType === 'SFG' ? 1.12 : 0.98);
		// left of the card: mirrored to look at it (1126L; the still looked away). The lean keeps its sign:
		// flipped, it swung her hat toward the card edge (the card is drawn over her)
		return [{ key: 'hhRival', x: -cardW * 0.5 - w * 0.12, y: -cardH * 0.04, rot: -0.04, w, from: -1, facing: 'right' as const }];
	});
	/** each figure is thrown in 0.16 s after the last, overshoots and lands (a star pops at the feet) */
	const posterPose = (i: number) => {
		const start = POSTER_START + i * 0.16;
		if (animT < start) return { alpha: 0, dx: 0, dy: 0, drot: 0, scale: 1, flash: 0 };
		const k = Math.min(1, (animT - start) / POSTER_FLY);
		const e = 1 - (1 - k) ** 3;
		const from = posters[i]?.from ?? -1;
		const after = Math.max(0, animT - start - POSTER_FLY);
		const wobble = 0.05 * Math.exp(-5 * after) * Math.sin(after * 22) + 0.008 * Math.sin(animT * 1.3 + i * 2);
		return {
			alpha: Math.min(1, k * 3),
			dx: from * 900 * (1 - e),
			dy: -260 * (1 - e),
			drot: from * 0.5 * (1 - e) + wobble * 0.4,
			scale: 1.25 - 0.25 * e,
			flash: after < 0.35 ? 1 - after / 0.35 : 0,
		};
	};
	const shakeX = $derived(shake > 0 ? Math.sin(animT * 90) * 14 * shake : 0);
	const shakeY = $derived(shake > 0 ? Math.cos(animT * 77) * 10 * shake : 0);

	// how long a retrigger's +N plaque stays up before the feature resumes
	const RETRIGGER_HOLD_MS = 2000;

	context.eventEmitter.subscribeOnMount({
		freeSpinIntroShow: () => {
			show = true;
		},
		freeSpinIntroHide: () => {
			show = false;
			stateGame.featureSplashShow = false;
			stopNumberAnim();
		},
		freeSpinIntroUpdate: async (emitterEvent) => {
			isEntry = emitterEvent.extraSpins === undefined;
			bonusType = emitterEvent.bonusType;
			// Only now is it known whether this showing is an entry (a card with a
			// character and a panel) or a retrigger (the plaque). `freeSpinIntroShow`
			// fires first and cannot tell them apart. An entry card shows the rival
			// herself (CardCast), so the side-strip rival steps out while it is up
			// (Cast.svelte hides on featureSplashShow); a retrigger plaque keeps her.
			stateGame.featureSplashShow = isEntry;
			freeSpinsFromEvent = emitterEvent.extraSpins ?? emitterEvent.totalFreeSpins;
			// Arm the resolver BEFORE the slam starts (the oncomplete race: an
			// animation that finishes between the two statements finds the old,
			// no-op callback and the feature waits forever).
			let resolveThis: () => void = () => {};
			const done = waitForResolve((resolve) => {
				oncomplete = resolve;
				resolveThis = resolve;
			});
			// retriggers reuse this event, so the slam replays for the +N as well
			startNumberAnim(!isEntry);
			// The entry card waits for START (SPEC §2.6); autoplay presses it
			// (shouldAutoAdvance). The timer resolves THIS showing only.
			// The autoplay hold counts from when the card can be SEEN (the cover has
			// cleared), not from the event (review 2026-11-18: the card now waits for
			// the cover before it drops).
			let autoContinue: ReturnType<typeof setTimeout> | undefined;
			let coverPoll: ReturnType<typeof setInterval> | undefined;
			if (shouldAutoAdvance() || !isEntry) {
				const arm = () => {
					autoContinue = setTimeout(resolveThis, isEntry ? 2500 / featureTimeScale() : RETRIGGER_HOLD_MS / featureTimeScale());
				};
				if (!isEntry || !stateGame.sceneCovered) arm();
				else
					coverPoll = setInterval(() => {
						if (stateGame.sceneCovered) return;
						clearInterval(coverPoll);
						arm();
					}, 50);
			}
			await done;
			clearTimeout(autoContinue);
			clearInterval(coverPoll);
		},
	});
</script>

<FadeContainer {show}>
	<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={showPanel ? 0.74 : 0.55} />

	<!--
		Review 2026-11-18: the entry is the feature's key moment. Beside the card
		the rival driver jumps in and lands (a star pops at her feet), a warm glow
		breathes behind the card, and confetti drifts across the whole screen.
		1126J: she is her rig and pumps her fist on the count's slam (introAct).
	-->
	{#if isEntry}
		<MainContainer>
			<Container x={board.x} y={board.y}>
				<Sprite
					key="fxGlow"
					anchor={0.5}
					width={cardW * 1.9}
					height={cardW * 1.2}
					tint={0xf3c86a}
					alpha={animT < 0 ? 0 : Math.min(1, animT / 0.6) * (0.32 + 0.1 * Math.sin(animT * 2.2))}
					blendMode="add"
				/>
				{#each posters as poster, i (poster.key)}
					{@const p = posterPose(i)}
					{#if p.alpha > 0}
						<Container x={poster.x + p.dx} y={poster.y + p.dy} rotation={poster.rot + p.drot} scale={p.scale}>
							{#if p.flash > 0}
								<Sprite key="hhStar1" anchor={0.5} y={poster.w * (900 / 710) * 0.46} width={poster.w * 0.6 * (1 + (1 - p.flash))} height={poster.w * 0.6 * (1 + (1 - p.flash)) * (189 / 168)} alpha={p.flash} />
							{/if}
							<!-- 1126J: the rival's rig, feet on the still's bottom edge, the still's height -->
							<CardCast who="rival" y={(poster.w * (900 / 710)) / 2} height={poster.w * (900 / 710)} act={introAct} rate={featureTimeScale()} facing={poster.facing} again={1.4}>
								{#snippet fallback()}
									<!-- mirrored by a container: pixi's width setter keeps the scale's current sign, so a negative
									     width would flip back on the next sync -->
									<Container scale={{ x: poster.facing === 'right' ? -1 : 1, y: 1 }}>
										<Sprite key={poster.key} anchor={0.5} width={poster.w * (900 / 710) * PERSON_ASPECT} height={poster.w * (900 / 710)} />
									</Container>
								{/snippet}
							</CardCast>
						</Container>
					{/if}
				{/each}
			</Container>
		</MainContainer>
	{/if}

	<!-- petals drift BEHIND the card: they never cross the count -->
	{#if isEntry}
		<Petals active={show} />
	{/if}

	<!-- the parchment card; runtime owns every word on it (sepia ink on cream) -->
	<!-- 12-02: the pit board (chalk on slate): cream lettering, the count in gold -->
	<FreeSpinAnimation immediate={!isEntry} art="pitboard">
		{#snippet children({ sizes })}
			<Container x={shakeX} y={shakeY}>
				<GoldText
					variant="gold"
					fill={UI_COLORS.paper}
					y={-sizes.height * 0.34}
					text={title}
					fontSize={Math.min(sizes.height * 0.14, (sizes.width * 1.4) / title.length)}
					maxWidth={sizes.width * 0.94}
					letterSpacing={4}
					fontFamily={TITLE_FONT}
					fontWeight={TITLE_FONT_WEIGHT}
				/>
				<GoldText
					variant="gold"
					fill={UI_COLORS.paper}
					y={-sizes.height * 0.16}
					text={lead}
					fontSize={Math.min(sizes.height * 0.075, (sizes.width * 1.1) / lead.length)}
					maxWidth={sizes.width * 0.9}
					letterSpacing={3}
					fontFamily={TITLE_FONT}
					fontWeight={TITLE_FONT_WEIGHT}
				/>
				<Container y={sizes.height * 0.06}>
					<Sprite
						key="fxGlow"
						anchor={0.5}
						width={sizes.height * 0.72}
						height={sizes.height * 0.5}
						tint={UI_COLORS.gold}
						alpha={numberPose.alpha * numberPose.glow * 0.55}
						blendMode="add"
					/>
					<Container scale={numberPose.scale} rotation={numberPose.rotation} alpha={numberPose.alpha}>
						<GoldText
							variant="gold"
							text={freeSpinsFromEvent}
							fontSize={sizes.height * 0.3}
							fontFamily={DISPLAY_FONT}
							fontWeight={DISPLAY_FONT_WEIGHT}
						/>
					</Container>
				</Container>
				{#if burstShown}
					<FxBurst y={sizes.height * 0.06} scale={1.5} oncomplete={() => (burstShown = false)} />
				{/if}
				<GoldText
					variant="gold"
					fill={UI_COLORS.paper}
					y={sizes.height * 0.3}
					text={subtitle}
					fontSize={Math.min(sizes.height * 0.09, (sizes.width * 1.1) / subtitle.length)}
					maxWidth={sizes.width * 0.9}
					letterSpacing={3}
					fontFamily={TITLE_FONT}
					fontWeight={TITLE_FONT_WEIGHT}
				/>
			</Container>
		{/snippet}
	</FreeSpinAnimation>

	<PressToContinue showLabel={isEntry} tone="light" label={gameText('start')} onpress={() => oncomplete()} />
</FadeContainer>
