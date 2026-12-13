<script lang="ts">
	import BarIcon from './BarIcon.svelte';
	import { pearlRules } from '../../game/pearlRules';
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, LEGAL_NOTICE } from 'state-shared';

	import { base } from '$app/paths';

	import config from '../../game/config';
	import { socialTerms } from '../../game/socialTerms';
	import { MEDUSA_GAZE_BET_MODE_META, BUY_MODE_ORDER, BUY_MODE_NAME, buySpins } from '../../game/betModeMeta';
	const galaValues = (config as unknown as { galaValues: number[] }).galaValues;

	// One vocabulary map for this page and the pay table (game/socialTerms), so
	// the social build can never ship a sentence that says "pays".
	const T = socialTerms();
	const social = T.social;

	// Controls guide, in the order the controls sit on the bet bar (bar v3,
	// ui/MummyBar.svelte): the buy tile, then along the console the menu bars
	// (and the menu panel's rows), BALANCE, the BET box and its arrows, Spin,
	// and Auto Spin over Turbo at the right end. Each row shows the control as
	// the bar draws it (ui/BarIcon.svelte), so a player matches what they read
	// to what they see. Every pressable control is listed — a guide that leaves
	// one out fails the engine guideline.
	type Icon = { kind: 'buy' | 'menu' | 'info' | 'paytable' | 'settings' | 'sfx' | 'music' | 'readout' | 'bet' | 'step' | 'spin' | 'auto' | 'turbo'; label?: string };
	type Control = { icons: Icon[]; name: string; text: string };
	const controls: Control[] = [
		{
			icons: [{ kind: 'buy' }],
			name: T.buyBonusName,
			text: `The tile at the left end of the bar, marked with a chip. Opens the feature menu, where Free Spins can be ${T.bought} outright for the stated multiple of your ${T.bet}; the amount is shown before you confirm, and the ${T.bet} can still be changed with the − and + keys at the top of that menu. It is unlit while a round is playing and hidden during Free Spins.`,
		},
		{
			icons: [{ kind: 'menu' }],
			name: 'Menu',
			text: `The three bars at the left of the console. Opens a panel with Info, the ${T.payTable} and Settings, and sliders for the sound and music volume. While the panel is open the bars show an X: press it again, or Esc, to close it.`,
		},
		{
			icons: [{ kind: 'info' }],
			name: 'Info',
			text: 'Opens these game rules.',
		},
		{
			icons: [{ kind: 'paytable' }],
			name: T.payTableLabel,
			text: `Lists every symbol and what each count of it ${T.pays}.`,
		},
		{
			icons: [{ kind: 'settings' }],
			name: 'Settings',
			text: 'Opens the volume controls: master volume, music and sound effects, each set separately.',
		},
		{
			icons: [{ kind: 'sfx' }, { kind: 'music' }],
			name: 'Sound and music',
			text: 'The two sliders in the menu panel: the speaker sets the volume of the sound effects, the note the music. Drag a slider all the way to the left to silence it.',
		},
		{
			icons: [{ kind: 'readout', label: 'BALANCE' }],
			name: 'Balance and win',
			text: 'BALANCE, beside the menu bars, shows what you have. While a round has a win to show, WIN appears next to it in gold and counts up as each chain and multiplier lands.',
		},
		{
			icons: [{ kind: 'bet', label: T.betPanel.toUpperCase() }],
			name: social ? 'Amount' : 'Bet amount',
			text: `The box on the console shows the current ${T.bet}; the line along its foot shows where it sits among the ${T.betLevels}. Press it to open the ${T.betMenu} beside it and choose any level directly.`,
		},
		{
			icons: [{ kind: 'step' }],
			name: 'Decrease / increase',
			text: `The two arrows right of that box step the ${T.bet} up or down one level per press, through the available ${T.betLevels}.`,
		},
		{
			icons: [{ kind: 'spin' }],
			name: 'Spin',
			text: `The large round button near the right end of the console. Starts a round for the current ${T.bet}; the space bar does the same. Its arrows turn while the board is moving — press it again then to play the rest of the round at Turbo speed.`,
		},
		{
			icons: [{ kind: 'auto' }],
			name: 'Auto Spin',
			text: 'The upper small button at the right end of the console. Opens a panel to choose how many rounds to play automatically, from 10 up to 1000 or unlimited (∞); pick a number, then press START or Spin. While it runs, Spin counts down the rounds left. Press Auto Spin or Spin again to stop.',
		},
		{
			icons: [{ kind: 'turbo' }],
			name: 'Turbo',
			text: "The lower small button at the right end of the console. Press once for Turbo (the button turns black with a gold bolt): quicker drops and win presentations. Press again for Turbo 2 (two gold bolts): the board drops quicker still and each chain step is shorter. A third press turns turbo off. High-Roller Chips are always shown at a readable speed.",
		},
	];

	// Every figure is read from the maths config (design/sync_math_config.mjs),
	// never typed in, so the rules cannot drift from what the game pays.
	const entryVerb = social ? 'Play' : 'Buy';
	const extraName = 'Front Row';
	const rtpPct = `${(config.betModes.base.rtp * 100).toFixed(2)}%`;
	const maxWin = config.betModes?.base?.max_win ?? 15000;
	const reelCount = config.numReels;
	const rowCount = config.numRows?.[0] ?? 6;
	const minPayingCount = 8;
	const fs = config.freeSpins;
	const pearls = pearlRules;
	const scatterPays = Object.entries(config.scatterPays)
		.map(([count, value]) => ({ count: Number(count), value: Number(value) }))
		.sort((a, b) => a.count - b.count);
	const topScatter = scatterPays[scatterPays.length - 1]?.count ?? 6;

	// Every mode needs a description AND its price (Stake review 2026-10-04). The
	// bought mode reuses the confirmation dialog's own text, so the two read alike.
	const modeCards = [
		{
			name: 'Base game',
			price: `1× ${T.bet}`,
			text: `Every spin. ${minPayingCount}+ of a symbol anywhere ${T.pays}, chains continue until nothing more does, chips multiply a spin that won, and ${fs.trigger}+ Starburst Signs award ${fs.spins} Free Spins.`,
		},
		{
			name: extraName,
			price: `${config.betModes?.ante?.cost}× ${T.bet}`,
			text: `A switch in the feature menu for base-game spins. While it is on, every spin is ${config.betModes?.ante?.cost}× your ${T.bet} and Starburst Signs land more often, so Free Spins come more often. Wins are worked out on your ${T.bet} as usual. Turn it off in the same menu.`,
		},
		// Fishnet Fatale: the four shows, cheapest first, each with the confirmation dialog's own text
		...BUY_MODE_ORDER.map((key) => ({
			name: BUY_MODE_NAME[key],
			price: `${config.betModes[key].cost}× ${T.bet}`,
			text: MEDUSA_GAZE_BET_MODE_META[key.toUpperCase()].text.dialog,
		})),
	];

	// Per-mode RTP and max win: certification asks for both, clearly, for every mode.
	type BetMode = { cost?: number; rtp?: number; max_win?: number };
	const modeRows = (
		[
			['Base game', 'base', `Every spin — or land ${fs.trigger} or more Starburst Signs`],
			[extraName, 'ante', `Every spin at ${config.betModes?.ante?.cost}× with ${extraName} on`],
			...BUY_MODE_ORDER.map((key) => [BUY_MODE_NAME[key], key, `${entryVerb} for ${config.betModes[key].cost}× — ${buySpins(key)} Free Spins`] as const),
		] as const
	).map(([label, key, entry]) => {
		const mode = config.betModes?.[key] as BetMode | undefined;
		return {
			label,
			entry,
			rtp: mode?.rtp !== undefined ? `${(mode.rtp * 100).toFixed(2)}%` : rtpPct,
			maxWin: `${(mode?.max_win ?? maxWin).toLocaleString()}×`,
		};
	});
</script>

{#if stateModal.modal?.name === 'gameRules'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="wp-rules">
			<h2>FISHNET FATALE — GAME RULES</h2>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>How to play</h3>
				<p>
					Fishnet Fatale is a {reelCount}&times;{rowCount} {T.payAnywhere} video slot. There are no
					{T.paylines} and symbols do not need to touch: if {minPayingCount} or more of the same symbol
					are anywhere on the board, they {T.pay}. The more of that symbol there are, the higher the
					{T.payValue}. Winning symbols then shatter and are removed, the symbols above them fall,
					and new ones drop in from the top &mdash; if that leaves {minPayingCount} or more of a symbol
					again it {T.pays} too, and the chain continues until nothing more {T.pays}. Wins from
					different symbols are added together. The theoretical return to player (RTP) is {rtpPct}.
				</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>Controls</h3>
				<ul class="wp-controls">
					{#each controls as control (control.name)}
						<li>
							<span class="wp-control-icons" aria-hidden="true">
								{#each control.icons as icon, i (i)}
									<span class={icon.kind === 'readout' ? 'wp-bar-icon wp-bar-plate' : 'wp-bar-icon'}
										><BarIcon kind={icon.kind} label={icon.label} /></span
									>
								{/each}
							</span>
							<div>
								<span class="wp-control-name">{control.name}</span>
								<span class="wp-control-text">{control.text}</span>
							</div>
						</li>
					{/each}
				</ul>
				<p class="wp-modes-note">Where a win presentation is playing, tapping anywhere skips to the end of it. Esc closes the menu and Auto Spin panels.</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>Game modes</h3>
				{#each modeCards as mode (mode.name)}
					<p><strong>{mode.name}</strong> &mdash; {T.costLabel}: {mode.price}. {mode.text}</p>
				{/each}
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>RTP &amp; Max Win by mode</h3>
				<!-- scrolls sideways rather than clipping on the narrowest layouts -->
				<div class="wp-modes-scroll">
					<table class="wp-modes">
						<thead>
							<tr>
								<th scope="col">Mode</th>
								<th scope="col">How to enter</th>
								<th scope="col">RTP</th>
								<th scope="col">Max win<br />(&times; {T.totalBet})</th>
							</tr>
						</thead>
						<tbody>
							{#each modeRows as row (row.label)}
								<tr>
									<th scope="row">{row.label}</th>
									<td>{row.entry}</td>
									<td>{row.rtp}</td>
									<td>{row.maxWin}</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
				<p class="wp-modes-note">
					Max wins are multiples of the {T.totalBet}. When a round reaches the cap it ends
					immediately and the capped amount is {T.paid}.
				</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>High-Roller Chips</h3>
				<p>
					A chip can land in any cell, on the first board or among the new symbols that drop
					in, and a chain never removes it. Each chip shows its multiplier, from
					{pearls.values.join('×, ')}×. Any number of chips can be on the board; their values add up.
				</p>
				<p>
					When the chain has finished, <strong>if the spin had a win from the chain</strong>, that
					chain win is multiplied by the sum of every chip on the board. If the spin had no chain win
					(nothing, or only a Starburst Sign {T.payout}), the chips add nothing.
				</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>Free Spins &mdash; TOTAL MULTIPLIER</h3>
				<p>
					In Free Spins the chips feed a <strong>TOTAL MULTIPLIER</strong>. On a spin with a win
					from the chain, the sum of the chips on the board is added to the total, and that spin's
					chain win is multiplied by the new total. Chips are worth {pearls.values.join('×, ')}×.
					In {BUY_MODE_NAME.super_bonus} chips land about twice as often, with the same values
					({pearls.superMin}&times; to {Math.max(...pearls.superValues)}&times;). In {BUY_MODE_NAME.gala}
					every chip is worth {Math.min(...galaValues)}&times; to {Math.max(...galaValues)}&times;.
				</p>
				<ul class="wp-tiers">
					<li>A spin with a win and chips: the chips are added, then the win is multiplied by the total.</li>
					<li>A spin with a win and no chip: the win is {T.paid} as it is, &times;1. The total is kept.</li>
					<li>Chips on a spin with no chain win are not added.</li>
				</ul>
				<p>The total starts at 0, never goes down during the feature, and resets when the feature ends.</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>Starburst Sign &mdash; Scatter</h3>
				<p>
					The Starburst Sign can land anywhere and is never removed by a chain. If {scatterPays[0]?.count ?? 4}
					or more are on the board when the chain ends they {T.pay}
					{#each scatterPays as pay, i (pay.count)}{i > 0 ? (i === scatterPays.length - 1 ? ' or ' : ', ') : ''}{pay.value}&times;
						for {pay.count === topScatter ? `${pay.count} or more` : pay.count}{/each}
					the {T.totalBet}. This {T.payout} is never multiplied by a chip. {fs.trigger} or more Starburst Signs in
					the base game award <strong>{fs.spins} Free Spins</strong>.
				</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>Retriggers</h3>
				<p>
					During Free Spins, {fs.retrigger} or more Starburst Signs on the board when a chain ends add
					<strong>{fs.retriggerSpins} more Free Spins</strong>. There is no maximum number of Free
					Spins; the feature ends when its spins run out or the maximum win is reached. This applies to
					Free Spins won with Starburst Signs and to rounds {T.bought} from the menu.
				</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{T.buyBonusName}</h3>
				<p>
					Instead of waiting for the Starburst Signs, you can {T.buy} direct entry into Free Spins from the
					feature menu. There are four shows:
				</p>
				<ul>
					{#each BUY_MODE_ORDER as key (key)}
						<li>
							<strong>{BUY_MODE_NAME[key]}</strong> — {config.betModes[key].cost}&times; your {T.bet}
							({(config.betModes[key].rtp * 100).toFixed(2)}% RTP), {buySpins(key)} Free Spins{#if key === 'super_bonus'}; chips
								land about twice as often, with the same values{:else if key === 'gala'}; every chip is worth
								&times;{Math.min(...galaValues)} to &times;{Math.max(...galaValues)}{/if}.
						</li>
					{/each}
				</ul>
				<p>
					Every round {T.bought} from the menu opens with {fs.trigger} or more Starburst Signs on the board and
					plays like Free Spins won in the base game; retriggers add {fs.retriggerSpins} more Free Spins in every show.
				</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>Max Win</h3>
				<p>
					The maximum {T.payout} is capped at {maxWin.toLocaleString()}&times; the {T.totalBet} in every
					mode. Once the cap is reached the round ends immediately and the maximum win is {T.paid}.
				</p>
			</section>

			<div class="wp-divider"></div>
			<!-- The legal notice is shared (state-shared/src/legal.ts) — render the constant, never retype it. -->
			<p class="wp-foot">{LEGAL_NOTICE}</p>
		</div>
	</Popup>
{/if}

<style lang="scss">
	@keyframes slideUp {
		from {
			opacity: 0;
			transform: translateY(18px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@keyframes cardIn {
		from {
			opacity: 0;
			transform: translateY(10px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	/* Flat sitcom-cartoon panel: marble paper, one ink for every outline, coral
	   headings, gold accent bar. No gradients, no glow — the art rules apply. */
	.wp-rules {
		/* above the Popup's full-screen click-to-close layer (z-index 2), or the
		   overlay swallows wheel and touch events and blocks scrolling */
		position: relative;
		z-index: 100;
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
		width: min(36rem, 90vw);
		max-width: 36rem;
		max-height: 80vh;
		overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		overscroll-behavior: contain;
		padding: 1.5rem 1.75rem;
		background: #efe8d8;
		border: 5px solid #2a1f24;
		border-radius: 18px;
		color: #2a1f24;
		text-align: left;
		animation: slideUp 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;

		&::-webkit-scrollbar {
			width: 6px;
		}
		&::-webkit-scrollbar-thumb {
			background: #2a1f24;
			border-radius: 4px;
		}

		h2 {
			margin: 0 0 0.35rem;
			text-align: center;
			font-size: 1.6rem;
			letter-spacing: 0.06em;
			color: #2a1f24;
		}
	}

	.wp-card {
		padding: 0.85rem 1rem;
		border-radius: 0.75rem;
		background: #fffaf0;
		border: 2px solid #2a1f24;
		animation: cardIn 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;

		h3 {
			display: flex;
			align-items: center;
			gap: 0.5rem;
			margin: 0 0 0.35rem;
			font-size: 1.05rem;
			color: #1c2d4b;
		}

		p {
			margin: 0 0 0.4rem;
			font-size: 0.88rem;
			line-height: 1.55;
			padding-left: 0.9rem;

			&:last-child {
				margin-bottom: 0;
			}
		}
	}

	.wp-accent-bar {
		display: inline-block;
		width: 4px;
		height: 1.1em;
		border-radius: 2px;
		background: #f2b632;
		flex-shrink: 0;
	}

	/* Controls guide: each row pairs the button's own art with what it does. */
	.wp-controls {
		list-style: none;
		margin: 0.5rem 0 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 0.55rem;
	}

	.wp-controls li {
		display: grid;
		/* wide enough for the two-key stepper, so every row's text starts on one line */
		grid-template-columns: 5rem 1fr;
		align-items: start;
		gap: 0.7rem;
	}

	.wp-control-icons {
		display: flex;
		align-items: center;
		gap: 0.3rem;
	}

	/* the bar's own controls (ui/BarIcon.svelte), drawn as the v3 bar draws them */
	.wp-bar-icon {
		width: 2.2rem;
		height: 2.2rem;
		flex: none;
		/* nudge down so the glyph optically centres on the first line of text */
		margin-top: -0.1rem;
	}

	/* the BALANCE readout is wider than it is tall: give it the whole column */
	.wp-bar-plate {
		width: 4.4rem;
	}

	/* Match the bar's single gold edge and red face, including the controls guide. */
	.wp-icon-plate {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		width: 2.2rem;
		height: 2.2rem;
		box-sizing: border-box;
		border: 2px solid #f2b632;
		border-radius: 50%;
		background: #970d21;

		img {
			width: 1.4rem;
			height: 1.4rem;
			object-fit: contain;
		}
	}

	.wp-sign {
		width: 3rem;
		height: 3rem;
		object-fit: contain;
	}

	/* the bet readout: caption plus the chevron the bar draws beside it */
	.wp-readout {
		display: inline-flex;
		align-items: center;
		gap: 0.3rem;
		padding: 0.2rem 0.45rem;
		border: 2px solid #2a1f24;
		border-radius: 0.4rem;
		background: #1d3051;
		color: #efe8d8;
		font: 400 0.7rem var(--gb-display-font, sans-serif);
	}
	.wp-readout svg {
		width: 0.7rem;
		height: 0.5rem;
		fill: none;
		stroke: #efe8d8;
		stroke-width: 2;
	}

	.wp-control-name {
		display: block;
		font-weight: 700;
		font-size: 0.86rem;
		line-height: 1.3;
	}

	.wp-control-text {
		display: block;
		font-size: 0.8rem;
		line-height: 1.35;
		opacity: 0.88;
	}

	.wp-modes-scroll {
		overflow-x: auto;
		-webkit-overflow-scrolling: touch;
	}

	.wp-modes {
		width: 100%;
		border-collapse: collapse;
		font-size: 0.82rem;
		margin-top: 0.35rem;
	}

	.wp-modes th,
	.wp-modes td {
		padding: 0.42rem 0.5rem;
		text-align: left;
		border-bottom: 1px solid rgba(42, 31, 36, 0.25);
	}

	.wp-modes thead th {
		color: #1c2d4b;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		font-size: 0.72rem;
		border-bottom: 2px solid #2a1f24;
	}

	.wp-modes tbody th {
		font-weight: 700;
		white-space: nowrap;
	}

	/* RTP and max win are the two certified numbers — keep them prominent */
	.wp-modes tbody td:nth-child(3),
	.wp-modes tbody td:nth-child(4) {
		font-weight: 700;
		white-space: nowrap;
	}

	.wp-modes tbody tr:last-child th,
	.wp-modes tbody tr:last-child td {
		border-bottom: none;
	}

	.wp-modes-note {
		margin-top: 0.5rem !important;
		font-size: 0.76rem !important;
		opacity: 0.8;
	}

	.wp-tiers {
		margin: 0.4rem 0 0.5rem;
		padding-left: 1.9rem;
		display: flex;
		flex-direction: column;
		gap: 0.3rem;

		li {
			font-size: 0.85rem;
			line-height: 1.45;
		}
	}

	.wp-divider {
		width: 60%;
		height: 2px;
		margin: 0.25rem auto;
		background: #2a1f24;
		opacity: 0.25;
	}

	.wp-foot {
		margin: 0;
		font-size: 0.75rem;
		opacity: 0.6;
		text-align: center;
		line-height: 1.45;
	}
</style>
