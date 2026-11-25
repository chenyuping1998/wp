<script lang="ts" module>
	export type EmitterEventFreeSpinIntro =
		| { type: 'freeSpinIntroShow' }
		| { type: 'freeSpinIntroHide' }
		| { type: 'freeSpinIntroUpdate'; totalFreeSpins: number; bonusType: 'FG' | 'SFG'; extraSpins?: number };
</script>

<script lang="ts">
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
	import { stateGame } from '../game/stateGame.svelte';
	import { MainContainer } from 'components-layout';
	import PressToContinue from './PressToContinue.svelte';
	import { shouldAutoAdvance } from '../game/autoAdvance';
	import FreeSpinAnimation, { SIGN_DROP_MS } from './FreeSpinAnimation.svelte';
	import FxBurst from './FxBurst.svelte';
	import GoldText from './GoldText.svelte';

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
	const title = $derived(bonusType === 'SFG' ? 'SUPER BOUNTY HUNT' : 'BOUNTY HUNT');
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


	// The character. Cast.svelte stands its own copy down while this is up
	// (stateGame.featureSplashShow) so there is only ever one of him, and this one
	// is drawn on the NEAR side of the scrim so the dimming does not touch him —
	// in the same spot the board's copy stands (game/castPlacement.ts).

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
	/** FG: the fox and the butcher pinned either side of the card; SFG: the boss alone, larger, on the left */
	const posters = $derived.by(() => {
		const portrait = portraitEntry;
		if (portrait) {
			const w = cardW * (bonusType === 'SFG' ? 0.42 : 0.36);
			const y = -cardH * 0.5 - w * 0.62;
			return bonusType === 'SFG'
				? [{ key: 'bbPosterBoss', x: 0, y, rot: -0.05, w, from: -1 }]
				: [
						{ key: 'bbPosterFox', x: -cardW * 0.24, y, rot: -0.12, w, from: -1 },
						{ key: 'bbPosterButcher', x: cardW * 0.24, y, rot: 0.12, w, from: 1 },
					];
		}
		const w = cardH * (bonusType === 'SFG' ? 1.12 : 0.98);
		return bonusType === 'SFG'
			? [{ key: 'bbPosterBoss', x: -cardW * 0.5 - w * 0.12, y: -cardH * 0.04, rot: -0.12, w, from: -1 }]
			: [
					{ key: 'bbPosterFox', x: -cardW * 0.5 - w * 0.14, y: -cardH * 0.06, rot: -0.15, w, from: -1 },
					{ key: 'bbPosterButcher', x: cardW * 0.5 + w * 0.14, y: -cardH * 0.06, rot: 0.15, w, from: 1 },
				];
	});
	/** each poster is thrown in 0.16 s after the last, overshoots, and is pinned (impact star) */
	const posterPose = (i: number) => {
		const start = 0.25 + i * 0.16;
		if (animT < start) return { alpha: 0, dx: 0, dy: 0, drot: 0, scale: 1, flash: 0 };
		const k = Math.min(1, (animT - start) / 0.28);
		const e = 1 - (1 - k) ** 3;
		const from = posters[i]?.from ?? -1;
		const after = Math.max(0, animT - start - 0.28);
		const wobble = 0.05 * Math.exp(-5 * after) * Math.sin(after * 22) + 0.008 * Math.sin(animT * 1.3 + i * 2);
		return {
			alpha: Math.min(1, k * 3),
			dx: from * 900 * (1 - e),
			dy: -260 * (1 - e),
			drot: from * 0.9 * (1 - e) + wobble,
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
			// fires first and cannot tell them apart.
			stateGame.featureSplashShow = false;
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
		Review 2026-11-18: the entry is the feature's key moment. Behind the card
		the three bounty posters (the targets of this hunt; SFG: the boss alone)
		are thrown in and pinned one after another, a warm glow breathes behind
		the card, and petals drift across the whole screen while it waits.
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
							<Sprite key={poster.key} anchor={0.5} width={poster.w} height={poster.w * (900 / 710)} />
							<Sprite key="bbKunaiSide" anchor={{ x: 0.9, y: 0.5 }} x={poster.from * -poster.w * 0.44} y={-poster.w * 0.6} width={poster.w * 0.34} height={poster.w * 0.34 * 0.232} rotation={poster.from < 0 ? 0.9 : Math.PI - 0.9} />
							{#if p.flash > 0}
								<Sprite key="bbImpactStar" anchor={0.5} x={poster.from * -poster.w * 0.44} y={-poster.w * 0.6} width={poster.w * 0.5 * (1 + (1 - p.flash))} height={poster.w * 0.5 * (1 + (1 - p.flash))} alpha={p.flash} />
							{/if}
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
	<FreeSpinAnimation immediate={!isEntry}>
		{#snippet children({ sizes })}
			<Container x={shakeX} y={shakeY}>
				<GoldText
					variant="ink"
					y={-sizes.height * 0.34}
					text={title}
					fontSize={Math.min(sizes.height * 0.14, (sizes.width * 1.4) / title.length)}
					maxWidth={sizes.width * 0.94}
					letterSpacing={4}
					fontFamily={TITLE_FONT}
					fontWeight={TITLE_FONT_WEIGHT}
				/>
				<GoldText
					variant="ink"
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
						width={sizes.height * 0.9}
						height={sizes.height * 0.62}
						tint={0xd7362b}
						alpha={numberPose.alpha * numberPose.glow * 0.55}
						blendMode="add"
					/>
					<Container scale={numberPose.scale} rotation={numberPose.rotation} alpha={numberPose.alpha}>
						<GoldText
							variant="ink"
							text={freeSpinsFromEvent}
							fontSize={sizes.height * 0.34}
							fill={0xb02a20}
							fontFamily={DISPLAY_FONT}
							fontWeight={DISPLAY_FONT_WEIGHT}
						/>
					</Container>
				</Container>
				{#if burstShown}
					<FxBurst y={sizes.height * 0.06} scale={1.5} oncomplete={() => (burstShown = false)} />
				{/if}
				<GoldText
					variant="ink"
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
