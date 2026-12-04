<script lang="ts">
	import { stateBet, stateReplay, stateUrlDerived } from 'state-shared';
	import { API_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
	import { zIndex } from 'constants-shared/zIndex';
	import { numberToCurrencyString, WIN_MAX_FRACTION_DIGITS } from 'utils-shared/amount';

	import { getContext } from '../game/context';
	import { gameText } from '../game/i18nText';
	import config from '../game/config';

	/**
	 * The card a replay opens on — DOM, mounted outside <App> (Game.svelte).
	 *
	 * Ported 2026-12-04 from Delft Tulips (wp-obsidian), whose themed pixi card was
	 * raised in review; Hypno Monkey had the same pixi plaque (REPLAY + win, one
	 * cost line). Stake review of Delft Tulips, 2026-12-03: "ensure that the replay behavior and
	 * presentation closely resemble the provided example screenshot and that all
	 * required information is clearly visible during the replay". The example is a
	 * card with a REPLAY badge, a title, Mode / Base Bet / Cost Multiplier / Total
	 * Bet Cost / Payout Multiplier / Total Win, a Start Replay button and a footnote.
	 * What was here was the free-game end plaque with REPLAY and the win on it, the
	 * mode and one cost line under it, the win left out at 0 and the cost breakdown
	 * left out at 1x. Layout ported from Wild Alchemy's card (passed 2026-11-17,
	 * incl. Popout S), restyled in the bet bar's console colours; all six rows are
	 * always shown.
	 *
	 * Stake.us wording, exactly as the reviewer gave it: Base Bet → Base Play,
	 * Cost Multiplier → Feature Multiplier, Total Bet Cost → Total Play Worth,
	 * Payout Multiplier → Final Multiplier. (Wild Alchemy says "Total Play Amount";
	 * this review named "Total Play Worth".)
	 *
	 * The same six rows go to stateReplay.summary, which the bet bar (MummyBar)
	 * draws in place of balance + bet box while the replay is on screen — the
	 * "visible during the replay" half of the review.
	 *
	 * ── how the round is held ──
	 * A replay link is not a bet: nothing is staked and no round is ended. The
	 * xstate resumeGame actor takes `stateBet.betToResume` and NULLS it before
	 * playing, so the round is lifted out of `betToResume` as soon as Authenticate
	 * puts it there (which also stops the machine auto-playing it), kept here, and
	 * put back for each run. When a run finishes the card comes back so the round
	 * can be watched again.
	 */
	const context = getContext();
	const isReplay = stateUrlDerived.replay();
	const social = stateUrlDerived.social();
	const lang = stateUrlDerived.lang();

	// Real-money play reads the card in the player's language; social play is
	// English with the Stake.us naming. pick(normal, social) like everywhere else so
	// design/check_social_words guards the social argument.
	const pick = (key: Parameters<typeof gameText>[0], socialText: string) => (social ? socialText : gameText(key));
	const L = {
		badge: pick('replayBadge', 'REPLAY'),
		title: pick('replayTitle', 'Play Replay'),
		mode: pick('replayMode', 'Mode'),
		baseBet: pick('replayBaseBet', 'Base Play'),
		costMultiplier: pick('replayCostMult', 'Feature Multiplier'),
		totalCost: pick('replayTotalCost', 'Total Play Worth'),
		payoutMultiplier: pick('replayPayoutMult', 'Final Multiplier'),
		totalWin: pick('replayTotalWin', 'Total Win'),
		start: pick('replayStart', 'Start Replay'),
		foot: pick('replayFoot', 'This is a replay of a previous round. No plays will be placed.'),
	};
	const rtl = lang === 'ar' ? 'rtl' : undefined;

	type Round = typeof stateBet.betToResume;
	let round = $state<Round>(null);
	let show = $state(false);

	// 'waiting'  — the card is up
	// 'starting' — the round has been handed back, the machine has not left idle
	// 'running'  — the machine is playing it
	// The middle state exists because the machine leaves idle asynchronously:
	// without it the effect that starts the round would see idle still true on
	// the next tick and put the card straight back up.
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

	// ── the six rows ──
	// Hypno Monkey's math modes: base, bonus (free spins buy) and super (cost 100 / 400)
	const MODE_NAMES: Record<string, string> = {
		BASE: social ? 'Base Game' : gameText('modeBase'),
		BONUS: 'FREE SPINS',
		SUPER: 'SUPER FREE SPINS',
	};
	const modeKey = $derived(`${stateBet.activeBetModeKey || 'BASE'}`.toUpperCase());
	const modeName = $derived(MODE_NAMES[modeKey] ?? modeKey.replace(/_/g, ' '));
	const costMultiplier = $derived(
		(config.betModes as Record<string, { cost?: number }>)[modeKey.toLowerCase()]?.cost ?? 1,
	);
	// stateBet.betAmount is the base bet the replay link carried (Authenticate).
	const baseBet = $derived(stateBet.betAmount);
	const totalCost = $derived(baseBet * costMultiplier);
	const r = $derived(round as unknown as { payoutMultiplier?: number; payout?: number } | null);
	const payoutMultiplier = $derived(Number(r?.payoutMultiplier ?? 0) || 0);
	// `payout` (API units) is authoritative when the replay carries it; otherwise the
	// multiplier, which like every book amount is quoted against the base bet.
	const totalWin = $derived(
		typeof r?.payout === 'number' ? r.payout / API_AMOUNT_MULTIPLIER : baseBet * payoutMultiplier,
	);
	const fmtMult = (value: number) => `${Number(value.toFixed(4))}x`;

	$effect(() => {
		if (!isReplay) return;
		stateReplay.summary = [
			{ label: L.mode, value: modeName },
			{ label: L.baseBet, value: numberToCurrencyString(baseBet) },
			{ label: L.costMultiplier, value: fmtMult(costMultiplier) },
			{ label: L.totalCost, value: numberToCurrencyString(totalCost) },
			{ label: L.payoutMultiplier, value: fmtMult(payoutMultiplier), tone: 'win' },
			{ label: L.totalWin, value: numberToCurrencyString(totalWin, WIN_MAX_FRACTION_DIGITS), tone: 'win' },
		];
	});
</script>

<!-- after the loading screen's PRESS ANYWHERE, as the pixi card was (it sat in Game's {:else} branch) -->
{#if isReplay && show && !context.stateLayout.showLoadingScreen}
	<!-- over the paytable/info layer: the round must not start behind an open panel -->
	<div class="replay-backdrop" style:z-index={zIndex.info + 10}>
		<div class="replay-card" dir={rtl} data-testid="replay-card">
			<span class="replay-badge">{L.badge}</span>
			<h2>{L.title}</h2>

			<dl class="replay-rows">
				<div class="row">
					<dt>{L.mode}</dt>
					<dd class="accent mode">{modeName}</dd>
				</div>

				<div class="row spacer">
					<dt>{L.baseBet}</dt>
					<dd class="accent">{numberToCurrencyString(baseBet)}</dd>
				</div>
				<div class="row">
					<dt>{L.costMultiplier}</dt>
					<dd class="accent">{fmtMult(costMultiplier)}</dd>
				</div>
				<div class="row highlight">
					<dt>{L.totalCost}</dt>
					<dd class="accent big">{numberToCurrencyString(totalCost)}</dd>
				</div>

				<div class="row spacer">
					<dt>{L.payoutMultiplier}</dt>
					<dd class="win">{fmtMult(payoutMultiplier)}</dd>
				</div>
				<div class="row highlight">
					<dt>{L.totalWin}</dt>
					<!-- up to four decimals like every win: a sub-cent payout must not read 0.00 -->
					<dd class="win big">{numberToCurrencyString(totalWin, WIN_MAX_FRACTION_DIGITS)}</dd>
				</div>
			</dl>

			<!-- the play mark is drawn, not typed: a ▶ character arrives as a colour emoji on most systems -->
			<button class="replay-start" onclick={start}>
				<svg class="replay-start-mark" viewBox="0 0 12 14" aria-hidden="true">
					<path d="M1 1v12l10-6z" />
				</svg>
				{L.start}
			</button>

			<p class="replay-foot">{L.foot}</p>
		</div>
	</div>
{/if}

<style lang="scss">
	/* Hypno palette: the bet bar's dark console with its gold, gold for the stake
	   side and a fresh green for the win side, as the example separates them. */
	.replay-backdrop {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 1rem;
		background: rgba(10, 8, 14, 0.66);
		overflow-y: auto;
		box-sizing: border-box;
	}

	/* A column whose rows block is the only part that may shrink: the Start
	   button and the footnote always stay on screen (Popout S, 400×225). */
	.replay-card {
		width: min(24rem, 100%);
		max-height: 100%;
		display: flex;
		flex-direction: column;
		overflow: hidden;
		box-sizing: border-box;
		padding: 1.25rem;
		border-radius: 14px;
		background: linear-gradient(180deg, #223740 0%, #121d22 100%);
		border: 1.5px solid rgba(236, 194, 84, 0.6);
		box-shadow: 0 14px 44px rgba(0, 0, 0, 0.7);
		color: #f5e3c3;
		font-family: 'Nunito', 'Arial Rounded MT Bold', 'Segoe UI', Arial, sans-serif;
		text-align: center;
	}

	.replay-badge {
		display: inline-block;
		align-self: center;
		padding: 0.2rem 0.75rem;
		border-radius: 999px;
		background: #ecc254;
		color: #0a0804;
		font-weight: 800;
		font-size: 0.72rem;
		letter-spacing: 0.12em;
	}

	h2 {
		margin: 0.55rem 0 1rem;
		font-weight: 800;
		font-size: 1.55rem;
		color: #ffffff;
	}

	.replay-rows {
		flex: 1 1 auto;
		min-height: 0;
		overflow-y: auto;
		margin: 0;
		padding: 0.85rem;
		border-radius: 10px;
		background: rgba(6, 7, 10, 0.55);
		text-align: left;
	}

	.row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		padding: 0.32rem 0;
		font-size: 0.88rem;
	}

	/* a rule between the mode, the cost group and the win group, as in the example */
	.row.spacer {
		margin-top: 0.55rem;
		padding-top: 0.75rem;
		border-top: 1px solid rgba(245, 227, 195, 0.14);
	}

	.row.highlight {
		margin-top: 0.2rem;
		padding: 0.5rem 0.6rem;
		border-radius: 8px;
		background: rgba(245, 227, 195, 0.08);
	}

	dt {
		color: rgba(245, 227, 195, 0.78);
	}

	dd {
		margin: 0;
		font-weight: 800;
		white-space: nowrap;
	}

	.accent {
		color: #ecc254;
	}
	.mode {
		letter-spacing: 0.06em;
	}
	.win {
		color: #4fd88a;
	}
	.big {
		font-size: 1.12rem;
	}

	.replay-start {
		flex: none;
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		width: 100%;
		margin-top: 1rem;
		padding: 0.8rem 1rem;
		border: none;
		border-radius: 10px;
		background: linear-gradient(90deg, #f3cf63 0%, #e2a93a 100%);
		color: #0a0804;
		font-family: inherit;
		font-size: 1.08rem;
		font-weight: 800;
		cursor: pointer;
		transition:
			filter 0.2s ease,
			transform 0.1s ease;
	}

	.replay-start-mark {
		height: 0.85em;
		width: auto;
		fill: currentColor;
		flex: none;
	}

	/* house rule: hover lights the control in its own colour, never greys it */
	.replay-start:hover {
		filter: brightness(1.08);
	}
	.replay-start:active {
		transform: scale(0.985);
	}

	.replay-foot {
		margin: 0.7rem 0 0;
		font-size: 0.72rem;
		color: rgba(245, 227, 195, 0.6);
	}

	/* Short landscape windows (Popout S is 400×225): the six rows go into a 3×2
	   grid and the heading shrinks, so the whole summary and the Start button fit
	   without scrolling (Wild Alchemy review 2026-11-17). */
	@media (max-height: 420px) {
		.replay-backdrop {
			padding: 0.4rem;
		}
		.replay-card {
			width: min(34rem, 100%);
			padding: 0.5rem 0.7rem 0.45rem;
			border-radius: 10px;
		}
		.replay-badge {
			font-size: 0.55rem;
			padding: 0.1rem 0.5rem;
		}
		h2 {
			margin: 0.15rem 0 0;
			font-size: 1rem;
		}
		.replay-rows {
			margin-top: 0.4rem;
			padding: 0.3rem 0.4rem;
			display: grid;
			grid-template-columns: repeat(3, 1fr);
			/* column by column, like the bar: mode / base bet, multiplier / cost, payout / win */
			grid-template-rows: repeat(2, auto);
			grid-auto-flow: column;
			gap: 0.2rem 0.5rem;
			text-align: center;
		}
		.row,
		.row.spacer,
		.row.highlight {
			margin: 0;
			padding: 0.2rem 0.25rem;
			border-top: none;
			flex-direction: column;
			justify-content: center;
			gap: 0.05rem;
			font-size: 0.68rem;
			line-height: 1.15;
		}
		.big {
			font-size: 0.8rem;
		}
		.replay-start {
			margin-top: 0.4rem;
			padding: 0.4rem 0.8rem;
			font-size: 0.9rem;
			border-radius: 8px;
		}
		.replay-foot {
			margin-top: 0.25rem;
			font-size: 0.58rem;
		}
	}
</style>
