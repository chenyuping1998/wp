<script lang="ts">
	import BarIcon from './BarIcon.svelte';
	import { i18nDerived } from 'components-ui-pixi';
	import { CONTROL_ORDER, controlsLang, controlsText, fillControl, type ControlKey } from '../../game/rulesControls';
	import { AUTO_ROUNDS } from './mummyBarGeometry';
	import { gameText } from '../../game/i18nText';
	import { pearlRules } from '../../game/pearlRules';
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, LEGAL_NOTICE } from 'state-shared';

	import { base } from '$app/paths';

	import config from '../../game/config';
	import { socialTerms } from '../../game/socialTerms';
	import { MEDUSA_GAZE_BET_MODE_META, BUY_MODE_ORDER, BUY_MODE_NAME, buySpins, ANTE_ORDER, rtpText, type AnteKey } from '../../game/betModeMeta';
	const galaValues = (config as unknown as { galaValues: number[] }).galaValues;

	// One vocabulary map for this page and the pay table (game/socialTerms), so
	// the social build can never ship a sentence that says "pays".
	const T = socialTerms();
	const social = T.social;

	// Controls guide (Fishnet 12-13, ported with the bar from Hypno 12-09): the bet bar is in Sumo Monkey / Hairpin
	// Heat v14's arrangement (ui/MummyBar.svelte), and the guide follows it in the player's language
	// (game/rulesControls.ts: 16 languages; social play English, socialTerms' wording). Each row shows the control as
	// the bar draws it — the kit's own drawing with the bar's mark (ui/BarIcon.svelte) — and names it with the bar's
	// own labels, so a player matches what they read to what they see. Every pressable control is listed: a guide
	// that leaves one out fails the engine guideline.
	type Icon = { kind: 'buy' | 'menu' | 'info' | 'paytable' | 'settings' | 'sfx' | 'music' | 'readout' | 'bet' | 'minus' | 'plus' | 'spin' | 'auto' | 'turbo'; label?: string };
	const CT = controlsText(T, social);
	const autoCounts = AUTO_ROUNDS.filter((o) => o !== '∞').map(Number);
	// FRONT ROW (math mode `ante`) and VIP BOOTH (`ante_vip`): named here, ahead of barWords, which fills the guide's
	// {extra} with both ("FRONT ROW / VIP BOOTH": a slash reads the same in all 16 languages, an "or" would not)
	const ANTE_TITLE: Record<AnteKey, string> = { ante: 'Front Row', ante_vip: 'VIP Booth' };
	const extraName = ANTE_ORDER.map((key) => ANTE_TITLE[key]).join(' / ');
	const barWords: Record<string, string> = {
		buy: i18nDerived.buyBonus(),
		balance: i18nDerived.balance(),
		win: i18nDerived.win(),
		bet: i18nDerived.betAmount(),
		start: 'START',
		info: i18nDerived.info(),
		paytable: i18nDerived.payTable(),
		settings: i18nDerived.settings(),
		min: String(Math.min(...autoCounts)),
		max: String(Math.max(...autoCounts)),
		// the five shows on the buy menu, by their English names (as on the menu's tickets): "{fg} or {sfg}"
		fg: BUY_MODE_ORDER.slice(0, -1).map((k) => BUY_MODE_NAME[k]).join(', '),
		sfg: BUY_MODE_NAME[BUY_MODE_ORDER[BUY_MODE_ORDER.length - 1]],
		// "hidden during {free}": every show, bought or triggered, plays Free Spins (social play: the English guide)
		free: social ? 'FREE SPINS' : gameText('freeSpins'),
		// FRONT ROW / VIP BOOTH by their menu names: "while {extra} is on the sign shows ON" (12-13 self-check [235])
		extra: extraName.toUpperCase(),
	};
	const ICONS: Record<ControlKey, Icon[]> = {
		buy: [{ kind: 'buy', label: barWords.buy }],
		menu: [{ kind: 'menu' }],
		info: [{ kind: 'info' }],
		paytable: [{ kind: 'paytable' }],
		settings: [{ kind: 'settings' }],
		sound: [{ kind: 'sfx' }, { kind: 'music' }],
		readout: [{ kind: 'readout', label: barWords.balance }],
		amount: [{ kind: 'bet', label: barWords.bet }],
		stepper: [{ kind: 'minus' }, { kind: 'plus' }],
		spin: [{ kind: 'spin' }],
		auto: [{ kind: 'auto' }],
		turbo: [{ kind: 'turbo' }],
	};
	const controls = CONTROL_ORDER.map((key) => ({
		key,
		icons: ICONS[key],
		name: CT.controls[key][0],
		text: fillControl(CT.controls[key][1], barWords),
	}));

	// Every figure is read from the maths config (design/sync_math_config.mjs),
	// never typed in, so the rules cannot drift from what the game pays.
	const entryVerb = social ? 'Play' : 'Buy';
	const rtpPct = rtpText(config.betModes.base.rtp);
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
			text: `Every spin. ${minPayingCount}+ of a symbol anywhere ${T.pays}, chains continue until nothing more does, chips multiply a spin that won, and ${fs.trigger}+ Neon Stars award ${fs.spins} Free Spins.`,
		},
		// the two base-spin switches (v2 12-14: FRONT ROW and the dearer VIP BOOTH), cheapest first
		...ANTE_ORDER.map((key) => ({
			name: ANTE_TITLE[key],
			price: `${config.betModes[key].cost.toLocaleString('en-US')}× ${T.bet}`,
			text: `A switch in the feature menu for base-game spins. While it is on, every spin is ${config.betModes[key].cost.toLocaleString('en-US')}× your ${T.bet} and Neon Stars land ${key === 'ante' ? 'more often' : 'even more often than with ' + ANTE_TITLE.ante}, so Free Spins come more often. Wins are worked out on your ${T.bet} as usual. Only one of ${ANTE_TITLE.ante} and ${ANTE_TITLE.ante_vip} can be on at a time. While one is on, the ${T.buyBonusName} sign on the bar shows ON; press the sign to turn it off.`,
		})),
		// Fishnet Fatale: the five shows, cheapest first, each with the confirmation dialog's own text
		...BUY_MODE_ORDER.map((key) => ({
			name: BUY_MODE_NAME[key],
			price: `${config.betModes[key].cost.toLocaleString('en-US')}× ${T.bet}`,
			text: MEDUSA_GAZE_BET_MODE_META[key.toUpperCase()].text.dialog,
		})),
	];

	// Per-mode RTP and max win: certification asks for both, clearly, for every mode.
	type BetMode = { cost?: number; rtp?: number; max_win?: number };
	const modeRows = (
		[
			['Base game', 'base', `Every spin — or land ${fs.trigger} or more Neon Stars`],
			...ANTE_ORDER.map((key) => [ANTE_TITLE[key], key, `Every spin at ${config.betModes[key].cost.toLocaleString('en-US')}× with ${ANTE_TITLE[key]} on`] as const),
			...BUY_MODE_ORDER.map((key) => [BUY_MODE_NAME[key], key, `${entryVerb} for ${config.betModes[key].cost.toLocaleString('en-US')}× — ${buySpins(key)} Free Spins`] as const),
		] as const
	).map(([label, key, entry]) => {
		const mode = config.betModes?.[key] as BetMode | undefined;
		return {
			label,
			entry,
			rtp: mode?.rtp !== undefined ? rtpText(mode.rtp) : rtpPct,
			maxWin: `${(mode?.max_win ?? maxWin).toLocaleString('en-US')}×`,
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

			<section class="wp-card" dir={CT.dir} lang={social ? 'en' : controlsLang()}>
				<h3><span class="wp-accent-bar"></span>{CT.title}</h3>
				<ul class="wp-controls">
					{#each controls as control (control.key)}
						<li>
							<span class="wp-control-icons" aria-hidden="true">
								{#each control.icons as icon, i (i)}
									<span class={icon.kind === 'readout' || icon.kind === 'bet' ? 'wp-bar-icon wp-bar-plate' : 'wp-bar-icon'}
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
				<p class="wp-modes-note">{CT.note}</p>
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
								<th scope="col">Max win<br />(&times; {T.baseBet})</th>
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
					Max wins are multiples of the {T.baseBet}: the {T.bet} chosen with &minus; and +, before any
					{ANTE_TITLE.ante}, {ANTE_TITLE.ante_vip} or show price is added. When a round reaches the cap it ends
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
					(nothing, or only a Neon Star {T.payout}), the chips add nothing.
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
					every chip is worth {Math.min(...galaValues)}&times; to {Math.max(...galaValues)}&times;. In
					{BUY_MODE_NAME.revue} chips land about twice as often and every one is worth
					{Math.min(...galaValues)}&times; to {Math.max(...galaValues)}&times;.
				</p>
				<ul class="wp-tiers">
					<li>A spin with a win and chips: the chips are added, then the win is multiplied by the total.</li>
					<li>A spin with a win and no chip: the win is {T.paid} as it is, &times;1. The total is kept.</li>
					<li>Chips on a spin with no chain win are not added.</li>
				</ul>
				<p>The total starts at 0, never goes down during the feature, and resets when the feature ends.</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>Neon Star &mdash; Scatter</h3>
				<p>
					The Neon Star can land anywhere and is never removed by a chain. If {scatterPays[0]?.count ?? 4}
					or more are on the board when the chain ends they {T.pay}
					{#each scatterPays as pay, i (pay.count)}{i > 0 ? (i === scatterPays.length - 1 ? ' or ' : ', ') : ''}{pay.value}&times;
						for {pay.count === topScatter ? `${pay.count} or more` : pay.count}{/each}
					the {T.baseBet}. This {T.payout} is never multiplied by a chip. {fs.trigger} or more Neon Stars in
					the base game award <strong>{fs.spins} Free Spins</strong>.
				</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>Retriggers</h3>
				<p>
					During Free Spins, {fs.retrigger} or more Neon Stars on the board when a chain ends add
					<strong>{fs.retriggerSpins} more Free Spins</strong>. There is no maximum number of Free
					Spins; the feature ends when its spins run out or the maximum win is reached. This applies to
					Free Spins won with Neon Stars and to rounds {T.bought} from the menu.
				</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{T.buyBonusName}</h3>
				<p>
					Instead of waiting for the Neon Stars, you can {T.buy} direct entry into Free Spins from the
					feature menu. There are {BUY_MODE_ORDER.length} shows:
				</p>
				<ul>
					{#each BUY_MODE_ORDER as key (key)}
						<li>
							<strong>{BUY_MODE_NAME[key]}</strong> — {config.betModes[key].cost.toLocaleString('en-US')}&times; your {T.bet}
							({rtpText(config.betModes[key].rtp)} RTP), {buySpins(key)} Free Spins{#if key === 'super_bonus'}; chips
								land about twice as often, with the same values{:else if key === 'gala'}; every chip is worth
								&times;{Math.min(...galaValues)} to &times;{Math.max(...galaValues)}{:else if key === 'revue'}; chips land about twice as
								often and every chip is worth &times;{Math.min(...galaValues)} to &times;{Math.max(...galaValues)}{/if}.
						</li>
					{/each}
				</ul>
				<p>
					Every round {T.bought} from the menu opens with {fs.trigger} or more Neon Stars on the board and
					plays like Free Spins won in the base game; retriggers add {fs.retriggerSpins} more Free Spins in every show.
				</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>Max Win</h3>
				<p>
					The maximum {T.payout} is capped at {maxWin.toLocaleString('en-US')}&times; the {T.baseBet} in every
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

	/* The show's panel (12-18): painted chrome frame round a navy field, champagne headings, teal accent bar. */
	.wp-rules {
		/* above the Popup's full-screen click-to-close layer (z-index 2), or the
		   overlay swallows wheel and touch events and blocks scrolling */
		position: relative;
		z-index: 100;
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
		/* the painted frame's band takes 52 px of the width: 36rem of text column as before */
		width: min(calc(36rem + 52px), 94vw);
		max-width: calc(36rem + 52px);
		max-height: 84vh;
		overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		overscroll-behavior: contain;
		/* 12-18 (Stone 「info頁風格不太對」): the show's own panel, as Buy Bonus and Settings wear it — the pop-ups' painted
		   window frame (game/htmlKit.ts --fn-panel: chrome band, turquoise sequins, chrome starbursts, a navy field),
		   nine-sliced exactly as Modals.svelte frames the shared cards; cream words, champagne-gold headings, navy
		   cards with a silver edge (the Buy Bonus tickets). It was the template's cream paper with a dark ink outline. */
		box-sizing: border-box;
		padding: 0.9rem 1.25rem 1.1rem;
		background: none;
		border-style: solid;
		border-color: transparent;
		border-width: 28px 26px 29px;
		border-radius: 0;
		border-image: var(--fn-panel) 92 fill / 54px stretch;
		filter: drop-shadow(0 6px 0 rgba(11, 16, 32, 0.45));
		color: #f8f6f2;
		text-align: left;
		animation: slideUp 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;

		&::-webkit-scrollbar {
			width: 6px;
		}
		&::-webkit-scrollbar-thumb {
			background: #8a98b0;
			border-radius: 4px;
		}

		h2 {
			margin: 0 0 0.35rem;
			text-align: center;
			font-size: 1.6rem;
			letter-spacing: 0.06em;
			color: #e6cf9a;
		}
	}

	.wp-card {
		padding: 0.85rem 1rem;
		border-radius: 0.75rem;
		background: #24305e;
		border: 2px solid #8a98b0;
		box-shadow: 0 3px 0 #0b1020;
		animation: cardIn 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;

		h3 {
			display: flex;
			align-items: center;
			gap: 0.5rem;
			margin: 0 0 0.35rem;
			font-size: 1.05rem;
			color: #e6cf9a;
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
		background: #1fb5b0;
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
		border: 2px solid #c9d1d8;
		border-radius: 50%;
		background: #1b2546;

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
		border: 2px solid #8a98b0;
		border-radius: 0.4rem;
		background: #0e1530;
		color: #f8f6f2;
		font: 400 0.7rem var(--gb-display-font, sans-serif);
	}
	.wp-readout svg {
		width: 0.7rem;
		height: 0.5rem;
		fill: none;
		stroke: #f8f6f2;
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
		border-bottom: 1px solid rgba(184, 196, 220, 0.25);
	}

	.wp-modes thead th {
		color: #e6cf9a;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		font-size: 0.72rem;
		border-bottom: 2px solid #8a98b0;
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
		background: #8a98b0;
		opacity: 0.45;
	}

	.wp-foot {
		margin: 0;
		font-size: 0.75rem;
		opacity: 0.6;
		text-align: center;
		line-height: 1.45;
	}

	/* 12-18: phones — the painted frame's band leaves ~210 px of column at 320 wide: a thinner inner margin */
	@media (max-width: 480px) {
		.wp-rules {
			padding: 0.7rem 0.55rem 0.9rem;
		}
		.wp-card {
			padding: 0.7rem 0.7rem;
		}
		/* 320 px phones: the mode table fits without scrolling sideways (it was 18 px too wide) */
		.wp-modes th,
		.wp-modes td {
			padding: 0.4rem 0.28rem;
		}
		.wp-modes thead th {
			letter-spacing: 0.02em;
		}
	}
</style>
