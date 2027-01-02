<script lang="ts" module>
	export type EmitterEventFreeSpinIntro =
		| { type: 'freeSpinIntroShow' }
		| { type: 'freeSpinIntroHide' }
		| { type: 'freeSpinIntroUpdate'; totalFreeSpins: number; bonusType: 'FG' | 'SFG'; extraSpins?: number };
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { displaySize } from '../game/displayText';
	import { BOARD_ART_DOT } from '../game/constants';
	import { featureTimeScale } from '../game/timeScale';
	import { CanvasSizeRectangle } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { waitForResolve } from 'utils-shared/wait';
	import type { Texture } from 'pixi.js';
	import { BaseSprite, Container } from 'pixi-svelte';
	import Embers from './Embers.svelte';

	import { getContext } from '../game/context';
	import { canvasLine, gameText } from '../game/i18nText';
	import { FEATURE_NAMES } from '../game/featureRules';
	import { stateGame } from '../game/stateGame.svelte';
	import { MainContainer } from 'components-layout';
	import PressToContinue from './PressToContinue.svelte';
	import { shouldAutoAdvance } from '../game/autoAdvance';
	import FreeSpinAnimation, { SIGN_DROP_MS } from './FreeSpinAnimation.svelte';
	import FxBurst from './FxBurst.svelte';
	import DisplayText from './DisplayText.svelte';
	import DisplaySlam from './DisplaySlam.svelte';
	import CardCast from './CardCast.svelte';
	import type { CardAct } from '../game/cardCast';
	import { jumpLeadMs } from '../game/castActs';
	import { musicClock } from '../game/musicClock';

	const context = getContext();

	let show = $state(false);
	let freeSpinsFromEvent = $state(0);
	let oncomplete = $state(() => {});

	// The description panel is for the moment a feature OPENS, not for every time
	// this component is shown: retriggers reuse the same event to slam a "+N" onto
	// the plaque, and re-explaining the rules on a retrigger is noise in the middle
	// of a feature the player is already inside.
	let isEntry = $state(true);
	let bonusType = $state<'FG' | 'SFG'>('FG');
	const title = $derived(bonusType === 'SFG' ? FEATURE_NAMES.sfg : FEATURE_NAMES.fg);
	/** the name a word to a line, as large as the card allows */
	const names = $derived(title.split(' '));
	const subtitle = canvasLine(gameText('freeSpins'));

	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const portraitEntry = $derived(layout.width < layout.height);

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
	// 12-25: the lead is stretched so that the number hits on a beat of the free games' music, and the figure beside the
	// card comes up with her staff on the same one.
	const LEAD_MIN_S = (SIGN_DROP_MS * 0.6) / 1000;
	let leadS = $state(LEAD_MIN_S);
	/** performance.now() of the hit; the figure starts winding up for it when it is known */
	let hitAt = $state(0);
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
				if (immediate || !stateGame.sceneCovered) {
					animT = 0;
					const scale = featureTimeScale();
					hitAt = musicClock.next(Math.max(((LEAD_MIN_S + SLAM_S) * 1000) / scale, immediate ? 0 : jumpLeadMs('rival', scale > 1) * 0.85));
					leadS = ((hitAt - now) / 1000) * scale - SLAM_S;
					if (isEntry) context.eventEmitter.broadcast({ type: 'soundVoice', cue: bonusType === 'SFG' ? 'greetLair' : 'greetDeep', who: 'rival', at: hitAt, delay: 420 });
				}
				return;
			}
			animT += dt;
			if (!impactFired && animT >= leadS + SLAM_S) {
				impactFired = true;
				burstShown = true;
				shake = 1;
				context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_multiplier_landing', at: hitAt });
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
		if (animT < 0) return { scale: 3, alpha: 0 };
		// lead: sign still dropping, number withheld entirely
		if (animT < leadS) return { scale: 3, alpha: 0 };
		if (animT < leadS + SLAM_S) {
			// accelerating drop from 3x: the fall, not an ease-in-out settle
			const p = (animT - leadS) / SLAM_S;
			return { scale: 3 - 2 * p * p, alpha: 1 };
		}
		const t = animT - leadS - SLAM_S;
		const settle = t < SETTLE_S ? 1 - 0.14 * Math.sin((t / SETTLE_S) * Math.PI) : 1;
		// a heartbeat every 1.6 s so the waiting card is never still; between two it stands, and can be read
		const beat = Math.max(0, Math.sin(((t % 1.6) / 1.6) * Math.PI * 2)) ** 6;
		return { scale: settle * (1 + 0.1 * beat), alpha: 1 };
	});

	// ── the card and who stands beside it ──
	const board = $derived(context.stateGameDerived.boardLayout());
	const dot = $derived(BOARD_ART_DOT * board.scale);
	/** in dots of the board: the name's two lines, the count, what it counts */
	const card = $derived(isEntry ? { width: Math.min(236, Math.floor(layout.width / dot) - 10), height: 216 } : { width: 190, height: 134 });
	/**
	 * The dungeon's boss comes in beside the card: FG and SFG alike (SFG larger), all of him to be seen, from the floor to the
	 * horns (12-26: half of him was behind the card). Portrait: he stands on the card's top edge.
	 */
	const boss = $derived.by(() => {
		const grand = bonusType === 'SFG' ? 1.08 : 1;
		if (portraitEntry) {
			const high = Math.min(layout.height * 0.3, board.y - (card.height * dot) / 2 - 20) * grand;
			return { x: layout.width / 2, y: board.y - (card.height / 2 - 4) * dot, high, cardX: layout.width / 2 - board.x };
		}
		const high = layout.height * 0.76 * grand;
		const wide = high * 0.74;
		const all = wide + card.width * dot;
		const left = (layout.width - all) / 2;
		return { x: left + wide / 2 - 4 * dot, y: layout.height * 0.9, high, cardX: left + wide + (card.width * dot) / 2 - board.x };
	});
	/** he is thrown in from this card time (s) and lands BOSS_FLY later */
	const BOSS_START = 0.2;
	const BOSS_FLY = 0.3;
	/** he winds up as he flies in, his staff is up on the count's hit, then again while the card waits */
	const introAct = $derived<CardAct>(
		animT >= 0 ? { clip: 'win_big', seq: 1, at: [hitAt], quick: featureTimeScale() > 1 } : { clip: 'idle', seq: 0 },
	);
	const bossPose = $derived.by(() => {
		if (animT < BOSS_START) return { alpha: 0, dx: 0, dy: 0, down: false };
		const k = Math.min(1, (animT - BOSS_START) / BOSS_FLY);
		return { alpha: 1, dx: -760 * (1 - k), dy: -900 * k * (1 - k) - 260 * (1 - k), down: k >= 1 };
	});
	const dust = $derived.by(() => {
		const drawings = (context.stateApp.loadedAssets?.lkCastSlam ?? []) as Texture[];
		return drawings[Math.floor((animT - BOSS_START - BOSS_FLY) * 24)];
	});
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
	<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.6} />

	<!-- the boss leaps in beside the card and lands in a cloud of dust -->
	<MainContainer>
		<Container alpha={isEntry ? bossPose.alpha : 0} x={boss.x + bossPose.dx} y={boss.y + bossPose.dy}>
			{#if isEntry}
				<CardCast who="rival" height={boss.high} act={introAct} facing={portraitEntry ? 'left' : 'right'} again={1.4}>
					{#snippet fallback()}{/snippet}
				</CardCast>
			{/if}
		</Container>
		<Container x={boss.x} y={boss.y}>
			{#if isEntry && dust}
				<BaseSprite texture={dust} anchor={dust.defaultAnchor ?? { x: 0.5, y: 1 }} scale={dot * 1.3} />
			{/if}
		</Container>
	</MainContainer>

	<!-- behind the card: they never cross the count -->
	<Container>
		{#if isEntry}
			<Embers active={show} />
		{/if}
	</Container>

	<!-- the card: the feature's name, and how many free spins it gives as large as it can say it -->
	<FreeSpinAnimation immediate={!isEntry} width={card.width} height={card.height} dx={isEntry ? boss.cardX : 0}>
		{#snippet children({ dot, t })}
			{@const face = card.width - 30}
			{@const count = isEntry ? String(freeSpinsFromEvent) : `+${freeSpinsFromEvent}`}
			{@const top = -card.height / 2}
			{@const numberY = isEntry ? top + 136 : top + 62}
			<Container x={Math.round(shakeX / dot) * dot} y={Math.round(shakeY / dot) * dot}>
				{#if isEntry}
					{#each names as name, i (i)}
						<DisplaySlam text={name} {dot} size={displaySize(name, face, 2)} metal={bonusType === 'SFG' ? 'ruby' : 'gold'} y={(top + 30 + i * 33) * dot} t={t - 0.34 - i * 0.2} maxWidth={face * dot} />
					{/each}
				{/if}
				<Container y={numberY * dot} scale={numberPose.scale} alpha={numberPose.alpha}>
					<DisplayText text={count} {dot} size={6} metal="ember" />
				</Container>
				<DisplayText text={subtitle} {dot} size={1} metal="bone" y={(card.height / 2 - 22) * dot} maxWidth={face * dot} />
				{#if burstShown}
					<FxBurst y={numberY * dot} scale={1.5} oncomplete={() => (burstShown = false)} />
				{/if}
			</Container>
		{/snippet}
	</FreeSpinAnimation>

	<PressToContinue showLabel={isEntry} label={gameText('start')} dx={isEntry ? boss.cardX + board.x - layout.width / 2 : 0} onpress={() => oncomplete()} />
</FadeContainer>
