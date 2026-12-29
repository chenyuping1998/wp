<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import { base } from '$app/paths';

	import config from '../../game/config';
	import { featureTextVars, saleTextVars } from '../../game/featureRules';
	import { ANTE_ORDER, ANTE_NAME, BUY_ORDER, BUY_NAME, modeSummary } from '../../game/betModeMeta';
	import { popupGhost } from './popupGhost';
	import { getSocialTerms } from '../../game/socialTerms';
	import {
		CONTROL_ORDER,
		commonText,
		numberIn,
		pctIn,
		rulesLang,
		type ControlKey,
		type RulesVars,
	} from '../../game/rulesCommon';
	import { i18nDerived } from 'components-ui-pixi';
	import BarIcon from './BarIcon.svelte';
	import { AUTO_ROUNDS } from './mummyBarGeometry';
	import { gameText } from '../../game/i18nText';
	import { say, type CopyKey } from '../../game/say';

	// Social play forbids betting terminology in player-facing copy, and the rules
	// page is the densest concentration of it in the game. The vocabulary lives in
	// one module shared with the pay table — two panels with their own copies
	// drift, and the drift is what gets flagged.
	const T = getSocialTerms();
	const social = stateUrlDerived.social();

	// Every sentence comes from game/rulesCommon.ts (the sections all three games
	// share) or game/rulesText.ts (this game's own), in the player's language
	// (2026-10-13 — this page was English-only while the bar and the intro card
	// followed ?lang=). English is built from T, so social play, which is
	// English-only, reads word for word what it read before.
	const lang = rulesLang();
	const C = commonText(lang, T, social);
	const V = featureTextVars(lang);

	// Controls guide, in the order the controls sit on the bet bar (bar v3,
	// ui/MummyBar.svelte): the BUY BONUS plate, then along the
	// console the menu button and the menu panel's rows, BALANCE / WIN, − / BET
	// / +, Spin, Auto Spin and Turbo, and last the replay-again button. Each row shows the control as the bar draws
	// it (ui/BarIcon.svelte, from the bar's own kit), so a player matches what
	// they read to what they see; every pressable control is listed (house-rules
	// D2 item 9).
	type BarKind = 'buy' | 'menu' | 'info' | 'paytable' | 'settings' | 'sfx' | 'music' | 'readout' | 'bet' | 'minus' | 'plus' | 'spin' | 'auto' | 'turbo' | 'turbo2' | 'replay';
	const balanceLabel = i18nDerived.balance();
	const betLabel = i18nDerived.betAmount();
	const CONTROL_ICONS: Record<ControlKey, { kind: BarKind; label?: string }[]> = {
		buy: [{ kind: 'buy', label: i18nDerived.buyBonus() }],
		menu: [{ kind: 'menu' }],
		info: [{ kind: 'info' }],
		paytable: [{ kind: 'paytable' }],
		settings: [{ kind: 'settings' }],
		sound: [{ kind: 'sfx' }, { kind: 'music' }],
		readout: [{ kind: 'readout', label: balanceLabel }],
		amount: [{ kind: 'bet', label: betLabel }],
		stepper: [{ kind: 'minus' }, { kind: 'plus' }],
		spin: [{ kind: 'spin' }],
		auto: [{ kind: 'auto' }],
		turbo: [{ kind: 'turbo' }, { kind: 'turbo2' }],
		replay: [{ kind: 'replay' }],
	};
	// The guide's texts name the bar's own labels and the autoplay panel's
	// range ({buy} {balance} {win} {bet} {start} {info} {paytable} {settings} {min} {max}),
	// read from where the bar reads them so the two cannot disagree.
	const rounds = AUTO_ROUNDS.map(Number).filter((n) => Number.isFinite(n));
	const fillIn: Record<string, string> = {
		// {buy} / {bet}: the BUY BONUS and BET plates' own words (social: PLAY BONUS / AMOUNT)
		buy: i18nDerived.buyBonus(),
		bet: betLabel,
		balance: balanceLabel,
		win: i18nDerived.win(),
		start: gameText('start'),
		info: i18nDerived.info(),
		paytable: i18nDerived.payTable(),
		settings: i18nDerived.settings(),
		min: String(Math.min(...rounds)),
		max: String(Math.max(...rounds)),
	};
	const fill = (text: string) => text.replace(/\{(\w+)\}/g, (m, k) => fillIn[k] ?? m);
	const controls = CONTROL_ORDER.map((key) => ({
		key,
		icons: CONTROL_ICONS[key],
		name: C.controls[key][0],
		text: fill(C.controls[key][1]),
	}));

	// The modes are not all on one number: they climb with the price ladder
	// (maths game_config.py — 94.58 / 94.63 / 94.67 / 94.78 as of the
	// 2026-09-03 retarget). Two sentences below used to assert they were
	// identical, which certification reads as a claim about the game. Derive
	// the span from the config instead, so it collapses back to a single figure
	// by itself if the modes are ever levelled again, and tracks any future
	// retarget without needing this comment updated again.
	const modeRtpValues = Object.values(
		(config.betModes ?? {}) as Record<string, { rtp?: number }>,
	)
		.map((mode) => mode?.rtp)
		.filter((value): value is number => typeof value === 'number');
	const rtpLow = modeRtpValues.length ? Math.min(...modeRtpValues) : config.rtp;
	const rtpHigh = modeRtpValues.length ? Math.max(...modeRtpValues) : config.rtp;
	// Numbers in the player's locale; English keeps exactly the formatting it had.
	const pct = (value: number) => (lang === 'en' ? `${(value * 100).toFixed(2)}%` : pctIn(lang, value));
	const num = (value: number) => (lang === 'en' ? value.toLocaleString() : numberIn(lang, value));
	const rtpRangePct = rtpLow === rtpHigh ? pct(rtpLow) : `${pct(rtpLow)}\u2013${pct(rtpHigh)}`;
	const lineCount = Object.keys(config.paylines).length;
	const maxWin = config.betModes.base.max_win;
	// the natural trigger's (and QUALIFIER's) spin count, from the one module that states the feature's rules
	const reelCount = config.numReels;
	const rowCount = config.numRows?.[0] ?? 4;

	const vars: RulesVars = {
		game: 'Sold to the Swan',
		reels: reelCount,
		rows: rowCount,
		lines: lineCount,
		rtpRange: rtpRangePct,
		rtpLow: pct(rtpLow),
		rtpHigh: pct(rtpHigh),
		maxWin: num(maxWin),
		buyName: C.controls.buy[0],
	};

	// Feature names stay in English in every language, as on the intro card.

	// Per-mode RTP and max win, read straight out of the maths config rather than
	// written into the prose. Certification asks for both to be clearly stated for
	// every mode available; spelling them out in one table is harder to miss than
	// leaving them scattered through the sections, and taking the numbers from
	// config means they cannot drift away from what the game actually pays.
	type BetMode = { cost?: number; rtp?: number; max_win?: number };
	// 1,000×, not 1000×: the price grouped like every other figure in the table
	const costText = (cost: number) => (lang === 'en' ? cost.toLocaleString('en-US') : num(cost));
	const buyFor = (cost: number) => C.buyFor(costText(cost));
	/** the order of a spin: what pays, what a paddle does, how the number is read, the push, the two features, the cap */
	const RULES = ['lines', 'wild', 'paddle', 'multiplier', 'swan', 'push', 'reserve', 'glove', 'max'] as const;

	const modeRows = (
		[
			[C.baseGame, 'base', C.everySpin],
			// the two switches cost their multiple on every spin; the four buys are one-off entries
			...ANTE_ORDER.map((key) => [ANTE_NAME[key], key, C.perSpin(costText(config.betModes[key].cost))] as const),
			...BUY_ORDER.map((key) => [BUY_NAME[key], key, buyFor(config.betModes[key].cost)] as const),
		] as const
	).map(([label, key, entry]) => {
		const mode = config.betModes?.[key] as BetMode | undefined;
		return {
			label,
			entry,
			rtp: pct(mode?.rtp ?? config.rtp),
			maxWin: C.maxWinCell(num(mode?.max_win ?? maxWin)),
		};
	});
</script>

{#if stateModal.modal?.name === 'gameRules'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="ui-popup-standard-content-wrap swan-book" use:popupGhost dir={C.dir}>
			<h2 class="ui-modal-title-wrap wp-title"><span>SOLD TO THE SWAN<i>—</i></span> <span>{C.gameRulesCaps}</span></h2>
			<div class="wp-rules swan-book-scroll">

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{C.howTitle}</h3>
				<p>{C.how(vars)}</p>
			</section>

			<!-- Certification asked for a user interaction guide in the game
			     information. Kept as a definition list of the actual on-screen
			     controls, in the order they sit on the bar. -->
			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{C.controlsTitle}</h3>
				<ul class="wp-controls">
					{#each controls as control (control.key)}
						<li>
							<span class="wp-control-icons" aria-hidden="true">
								{#each control.icons as icon, i (i)}
									<span class={icon.kind === 'readout' || icon.kind === 'buy' ? 'wp-bar-icon wp-bar-plate' : 'wp-bar-icon'}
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
				<p class="wp-modes-note">{C.skipNote}</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{C.modesTitle}</h3>
				<table class="wp-modes">
					<thead>
						<tr>
							{#each C.modesHead as head (head)}
								<th scope="col">{head}</th>
							{/each}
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
				<p class="wp-modes-note">{C.modesNote}</p>
			</section>

			{#each RULES as key (key)}
				<section class="wp-card" data-sec={key}>
					<h3><span class="wp-accent-bar"></span>{say(`rules.${key}.title` as CopyKey, V)}</h3>
					<p>{say(`rules.${key}.body` as CopyKey, key === 'glove' ? saleTextVars(lang) : V)}</p>
					{#if key === 'reserve'}<p>{C.noLimit}</p>{/if}
				</section>
			{/each}

			<section class="wp-card" data-sec="modes">
				<h3><span class="wp-accent-bar"></span>{C.entryTitle}</h3>
				<ul class="wp-controls">
					{#each [...ANTE_ORDER, ...BUY_ORDER] as key (key)}
						<li class="no-icon"><div>
							<span class="wp-control-name">{key in ANTE_NAME ? ANTE_NAME[key as 'warm'] : BUY_NAME[key as 'reserve']} · {key in ANTE_NAME ? C.perSpin(costText(config.betModes[key].cost)) : buyFor(config.betModes[key].cost)}</span>
							<span class="wp-control-text">{modeSummary(key, lang)}</span>
						</div></li>
					{/each}
				</ul>
			</section>

			<p class="wp-foot">
				{C.foot} TM and &copy; 2026 Engine.
			</p>
			<!--
				"Engine." is DICTATED by review, not chosen. Do not "correct" it to a
				studio name.

				Two games were sent back over this line: "remove the word Stake from the General Disclaimer", and then, for
				the studio's name in its place, "replace [the studio's name] with Engine". Check the BUILD too: a shared
				component can bring the old words back.
			-->
			</div>
		</div>
	</Popup>
{/if}

<style lang="scss">
	/* on the painted paper card (Modals.svelte .swan-book): ink words, red headings, a red rule between the sections */
	.wp-rules {
		display: flex;
		flex-direction: column;
		color: var(--swan-kit-panel-text);
		text-align: start;
	}

	.wp-title {
		/* each half stays whole: Japanese broke in the middle of a word */
		span {
			display: inline-block;
		}
		i {
			font-style: normal;
			margin-inline-start: 0.35em;
		}
		/* a phone held upright has the two halves on two lines: no dash between them */
		@media (max-width: 30rem) {
			i {
				display: none;
			}
		}
	}

	/* Controls guide — each row pairs the button's own art with what it does, so
	   the guide can be matched against the bar by sight rather than by name. */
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
		/* wide enough for the two-key stepper; a single icon sits left-aligned in
		   the same column so every row's text starts on one line */
		grid-template-columns: 4.6rem 1fr;
		align-items: start;
		gap: 0.7rem;
	}

	/* Rows that are genuinely text-only (the mode table notes below) still take
	   the whole width. Every Controls row has an icon (ui/BarIcon.svelte). */
	.wp-controls li.no-icon {
		grid-template-columns: 1fr;
	}

	.wp-control-icons {
		display: flex;
		align-items: center;
		gap: 0.4rem;
	}

	/* the bar's own controls (ui/BarIcon.svelte), drawn as the v3 bar draws them */
	.wp-bar-icon {
		width: 2.1rem;
		height: 2.1rem;
		flex: none;
		/* nudge down so the glyph optically centres on the first line of text */
		margin-top: -0.1rem;
	}

	/* the BUY BONUS plate and the BALANCE readout are wider than they are tall: they take the whole column */
	.wp-bar-plate {
		width: 4.6rem;
	}

	.wp-control-name {
		display: block;
		font-weight: 700;
		font-size: max(0.86rem, var(--swan-least));
		line-height: 1.3;
	}

	.wp-control-text {
		display: block;
		font-size: max(0.8rem, var(--swan-least));
		line-height: 1.35;
	}

	/* Mode comparison table — RTP and max win per mode, as certification asks
	   these be clearly stated for every mode. Values come from the maths config
	   (see modeRows), so the table cannot drift from what the game pays. */
	.wp-modes {
		width: 100%;
		border-collapse: collapse;
		font-size: max(0.82rem, var(--swan-least));
		margin-top: 0.35rem;
	}

	.wp-modes th,
	.wp-modes td {
		padding: 0.42rem 0.5rem;
		text-align: start;
		border-bottom: 1px solid rgba(var(--swan-ink-rgb), 0.18);
	}

	.wp-modes thead th {
		color: var(--swan-wine-deep);
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		font-size: max(0.72rem, var(--swan-least));
		border-bottom-color: rgba(var(--swan-wine-rgb), 0.55);
	}

	.wp-modes tbody th {
		font-weight: 700;
		white-space: nowrap;
	}

	/* RTP and max win are the two numbers being certified — keep them legible
	   rather than letting them sit in body-copy grey. Tabular figures: they are a
	   column of values to be compared down the page. */
	.wp-modes tbody td:nth-child(3),
	.wp-modes tbody td:nth-child(4) {
		font-family: var(--hm-number-font);
		font-variant-numeric: tabular-nums;
		font-weight: 600;
		white-space: nowrap;
	}

	.wp-modes tbody tr:last-child th,
	.wp-modes tbody tr:last-child td {
		border-bottom: none;
	}

	/* a phone: the table has no room for four columns that never break, so names
	   and the cap may take two lines */
	@media (max-width: 40rem) {
		.wp-modes th,
		.wp-modes td {
			padding: 0.42rem 0.25rem;
		}
		.wp-modes thead th {
			letter-spacing: 0;
		}
		.wp-modes tbody th,
		.wp-modes tbody td:nth-child(4) {
			white-space: normal;
		}
	}
	/* the smallest phones: MAXIMALGEWINN is as wide as two columns */
	@media (max-width: 22rem) {
		.wp-modes thead th {
			text-transform: none;
			font-size: var(--swan-least);
			letter-spacing: 0;
		}
		.wp-modes th,
		.wp-modes td {
			padding-inline: 0 0.12rem;
			letter-spacing: 0;
		}
		.wp-modes tr > :last-child {
			padding-inline-end: 0;
		}
	}

	.wp-card .wp-modes-note {
		padding-inline-start: 0;
		margin-top: 0.5rem;
		font-size: max(0.76rem, var(--swan-least));
		color: var(--swan-kit-panel-sub);
	}

	.wp-card {
		padding: 0.85rem 0;

		& + .wp-card {
			border-top: 1px solid rgba(var(--swan-wine-rgb), 0.55);
		}
		&:first-child {
			padding-top: 0;
		}

		h3 {
			display: flex;
			align-items: center;
			gap: 0.5rem;
			margin: 0 0 0.35rem;
			font-size: 1.05rem;
			font-weight: 700;
			color: var(--swan-wine-deep);
		}

		p {
			margin: 0;
			font-size: max(0.88rem, var(--swan-least));
			line-height: 1.5;
			padding-inline-start: 0.7rem;
		}
		p + p {
			margin-top: 0.4rem;
		}
	}

	.wp-accent-bar {
		display: inline-block;
		width: 3px;
		height: 1.1em;
		border-radius: 2px;
		background: var(--swan-wine);
		flex-shrink: 0;
	}

	.wp-foot {
		margin: 0;
		padding-top: 0.85rem;
		border-top: 1px solid rgba(var(--swan-wine-rgb), 0.55);
		font-size: max(0.75rem, var(--swan-least));
		color: var(--swan-kit-panel-sub);
		text-align: center;
		line-height: 1.45;
		letter-spacing: 0.02em;
	}
</style>
