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
	import MineFx from './MineFx.svelte';
	import GoldText from './GoldText.svelte';
	import MineWordmark from './MineWordmark.svelte';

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
	const subtitle = canvasLine(gameText('freeSpins'));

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

	const board = $derived(context.stateGameDerived.boardLayout());
	const cardW = $derived(board.width * board.scale * 0.8);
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
		{#snippet children({ sizes, art })}
			<Container x={shakeX} y={shakeY}>
				<MineWordmark text={title} y={art.top - art.height * 0.075} width={art.width * 1.05} height={art.height * 0.15} />
				<MineFx effect="mrOreDust" progress={(animT - LEAD_S - SLAM_S) / 0.62}
					y={sizes.height * 0.12} width={sizes.width * 1.05} alpha={0.85} />
				<Container y={-sizes.height * 0.10}>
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
							variant="ink"
							text={isEntry ? freeSpinsFromEvent : `+${freeSpinsFromEvent}`}
							fontSize={sizes.height * 0.65}
							maxWidth={sizes.width * 0.93}
							fontFamily={DISPLAY_FONT}
							fontWeight={DISPLAY_FONT_WEIGHT}
						/>
					</Container>
				</Container>
				{#if subtitle.toUpperCase() === 'FREE SPINS'}
					<MineWordmark text="FREE SPINS" y={sizes.height * 0.27} width={sizes.width * 0.88} height={sizes.height * 0.29} />
				{:else}
					<GoldText y={sizes.height * 0.27} text={subtitle} fontSize={sizes.height * 0.24}
						maxWidth={sizes.width * 0.91} variant="ink" fontFamily={TITLE_FONT} fontWeight={TITLE_FONT_WEIGHT} />
				{/if}
			</Container>
		{/snippet}
	</FreeSpinAnimation>

	<PressToContinue showLabel={isEntry} tone="light" label={gameText('start')} onpress={() => oncomplete()} />
</FadeContainer>
