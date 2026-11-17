<script lang="ts">
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { CanvasSizeRectangle, MainContainer } from 'components-layout';
	import { FadeContainer } from 'components-pixi';
	import { stateBet, stateUrlDerived } from 'state-shared';
	import { numberToCurrencyString } from 'utils-shared/amount';

	import { getContext } from '../game/context';
	import { GAME_FONT, TITLE_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { SYMBOL_SIZE } from '../game/constants';
	import { socialTerms } from '../game/socialTerms';
	import GoldText from './GoldText.svelte';
	import PressToContinue from './PressToContinue.svelte';
	import geometry from '../game/artGeometry.json';
	import config from '../game/config';

	/**
	 * The card a replay opens on.
	 *
	 * A replay link is not a bet: nothing is staked and no round is ended (see
	 * handleRequestEndRound's early return), so the same round can be watched as
	 * many times as the viewer likes. What the shared code does by default is play
	 * it immediately, once, the instant `betToResume` lands — which means someone
	 * following a link arrives mid-animation with no idea what they are looking at,
	 * and no way to see it again.
	 *
	 * This holds the round instead. The card names it, the viewer starts it, and
	 * when it finishes the card comes back so it can be run again.
	 *
	 * ── how the round is held ──
	 * The xstate resumeGame actor takes `stateBet.betToResume` and NULLS it before
	 * playing, so it is a one-shot by construction. The round is therefore lifted
	 * out of `betToResume` as soon as Authenticate puts it there — which also stops
	 * the machine from auto-playing it — kept here, and put back for each run.
	 */
	const context = getContext();
	const T = socialTerms();

	const isReplay = stateUrlDerived.replay();

	type Round = typeof stateBet.betToResume;
	let round = $state<Round>(null);
	let show = $state(false);

	// 'waiting'  — the card is up
	// 'starting' — the round has been handed back, the machine has not left idle
	// 'running'  — the machine is playing it
	//
	// The middle state exists because the machine leaves idle asynchronously:
	// without it, the same effect that starts the round would see idle still true
	// on the next tick and put the card straight back up.
	let phase = $state<'waiting' | 'starting' | 'running'>('waiting');

	$effect(() => {
		if (!isReplay) return;
		const pending = stateBet.betToResume;
		if (pending && !round) {
			round = pending;
			stateBet.betToResume = null;
			show = true;
		}
	});

	$effect(() => {
		if (!isReplay || !round) return;
		const idle = context.stateXstateDerived.isIdle();
		if (phase === 'starting' && !idle) phase = 'running';
		else if (phase === 'running' && idle) {
			phase = 'waiting';
			show = true;
		}
	});

	const start = () => {
		if (!round || phase !== 'waiting') return;
		show = false;
		phase = 'starting';
		// The actor consumes this and nulls it; `round` is the copy that survives.
		stateBet.betToResume = round;
		context.eventEmitter.broadcast({ type: 'soundOnce', name: 'sfx_btn_general' });
		context.eventEmitter.broadcast({ type: 'resumeBet' });
	};

	// What the round was worth, if the replay link carried a multiplier. Shown
	// because it is generally the reason the link was sent at all.
	const wonAmount = $derived(
		round?.payoutMultiplier ? stateBet.betAmount * round.payoutMultiplier : 0,
	);

	// Full precision (Stake review 2026-10-04): a 0.01 stake x 125.9 must read
	// 1.259, not 1.26. Up to 6 decimals; Intl prints the fewest that are exact.
	const FULL = 6;
	const fmtMoney = (value: number) => numberToCurrencyString(Number(value.toFixed(FULL)), FULL);

	// Engine guideline 174: the replay names the mode and, for a mode costing more than 1x, the
	// base bet, the cost multiplier and the real cost (self-check 2026-11-12; Capo Nostra's card
	// has the same three rows). stateBet.betAmount is the base bet the link carried.
	const MODE_NAMES: Record<string, string> = {
		BASE: 'BASE GAME',
		ANTE: T.social ? 'EXTRA PLAY' : 'EXTRA BET',
		BONUS: 'FREE SPINS',
		SUPER_BONUS: 'SUPER FREE SPINS',
	};
	const modeKey = $derived(`${stateBet.activeBetModeKey || 'BASE'}`.toUpperCase());
	const modeName = $derived(MODE_NAMES[modeKey] ?? modeKey.replace(/_/g, ' '));
	const costMultiplier = $derived(
		(config.betModes as Record<string, { cost?: number }>)[modeKey.toLowerCase()]?.cost ?? 1,
	);
	const costLine = $derived(
		costMultiplier > 1
			? `${T.social ? 'BASE AMOUNT' : 'BASE BET'} ${numberToCurrencyString(stateBet.betAmount)}  ×  ${costMultiplier}  =  ${T.social ? 'TOTAL AMOUNT' : 'TOTAL COST'} ${numberToCurrencyString(stateBet.betAmount * costMultiplier)}`
			: `${T.social ? 'AMOUNT' : 'BET'} ${numberToCurrencyString(stateBet.betAmount)}`,
	);
	const PLAQUE_H = (SYMBOL_SIZE * 6.4 * 922) / 1706;
</script>

{#if isReplay}
	<FadeContainer {show}>
		<CanvasSizeRectangle backgroundColor={0x000000} backgroundAlpha={0.62} />

		<MainContainer>
			<!-- landscape: lifted like the big win (the board stands on the bar since D7, 11-17) so the
			     PRESS ANYWHERE line under it never covers the mode / cost lines (self-check 11-17 [174]) -->
			<Container
				x={context.stateGameDerived.boardLayout().x}
				y={context.stateGameDerived.boardLayout().y - (context.stateLayoutDerived.layoutType() === 'portrait' ? 0 : 52)}
			>
				<!-- the gold water gate the free game ends on; its cream plaque carries the text -->
				<Sprite
					key="mgFsSignOut"
					anchor={0.5}
					width={SYMBOL_SIZE * 6.4}
					height={(SYMBOL_SIZE * 6.4 * 922) / 1706}
				/>
				<Container y={((SYMBOL_SIZE * 6.4 * 922) / 1706) * (geometry.fsOutro.y - 0.5)}>
				<Text
					anchor={0.5}
					y={-SYMBOL_SIZE * 0.6}
					text="REPLAY"
					style={{
						fontFamily: TITLE_FONT,
						fontWeight: GAME_FONT_WEIGHT,
						fontSize: SYMBOL_SIZE * 0.52,
						letterSpacing: 6,
						fill: 0xf2b632,
						stroke: { color: 0x2a1f24, width: 5 },
						dropShadow: { color: 0x000000, blur: 10, distance: 3, angle: Math.PI / 2, alpha: 1 },
					}}
				/>

				{#if wonAmount > 0}
					<GoldText
						y={SYMBOL_SIZE * 0.14}
						text={fmtMoney(wonAmount)}
						fontSize={SYMBOL_SIZE * 0.62}
						maxWidth={SYMBOL_SIZE * 5}
					/>
					<Text
						anchor={0.5}
						y={SYMBOL_SIZE * 0.74}
						text={`THIS ROUND ${T.paid.toUpperCase()}`}
						style={{
							fontFamily: TITLE_FONT,
							fontWeight: GAME_FONT_WEIGHT,
							fontSize: SYMBOL_SIZE * 0.2,
							letterSpacing: 3,
							fill: 0x1d4a44,
						}}
					/>
				{/if}
				</Container>
				<!-- mode and stake, under the plaque on the dimmed board -->
				<Container y={PLAQUE_H / 2 + SYMBOL_SIZE * 0.3}>
					<Text
						anchor={0.5}
						text={modeName}
						style={{
							fontFamily: TITLE_FONT,
							fontWeight: GAME_FONT_WEIGHT,
							fontSize: SYMBOL_SIZE * 0.22,
							letterSpacing: 3,
							fill: 0xf2b632,
							stroke: { color: 0x10241f, width: 5 },
						}}
					/>
					<Text
						anchor={0.5}
						y={SYMBOL_SIZE * 0.3}
						text={costLine}
						style={{
							fontFamily: GAME_FONT,
							fontWeight: GAME_FONT_WEIGHT,
							fontSize: SYMBOL_SIZE * 0.17,
							fill: 0xfdf6e3,
							stroke: { color: 0x10241f, width: 4 },
							wordWrap: true,
							wordWrapWidth: SYMBOL_SIZE * 7.4,
							align: 'center',
						}}
					/>
				</Container>
			</Container>
		</MainContainer>

		<PressToContinue position="betweenBoardAndBottom" onpress={start} />
	</FadeContainer>
{/if}
