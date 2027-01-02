<script lang="ts">
	import { stateModal, stateUi, stateUrlDerived } from 'state-shared';

	import { base } from '$app/paths';

	import config from '../../game/config';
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
	import GlassSheet from './GlassSheet.svelte';
	import { gameText } from '../../game/i18nText';
	import { gameRulesText } from '../../game/rulesText';
	import { FEATURE_NAMES } from '../../game/featureRules';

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
	const G = gameRulesText(lang, T, social);

	// Controls guide, in the order the controls sit on the bet bar (bar v5, ui/GlassBar.svelte): the left corner, the
	// foot, the right corner. Each row shows the control as the bar draws it (ui/BarIcon.svelte).
	type BarKind = 'buy' | 'menu' | 'info' | 'paytable' | 'settings' | 'sfx' | 'music' | 'readout' | 'bet' | 'step' | 'spin' | 'auto' | 'turbo';
	const balanceLabel = i18nDerived.balance();
	const betLabel = i18nDerived.betAmount();
	const CONTROL_ICONS: Record<ControlKey, { kind: BarKind; label?: string }[]> = {
		buy: [{ kind: 'buy' }],
		menu: [{ kind: 'menu' }],
		info: [{ kind: 'info' }],
		paytable: [{ kind: 'paytable' }],
		settings: [{ kind: 'settings' }],
		sound: [{ kind: 'sfx' }, { kind: 'music' }],
		readout: [{ kind: 'readout', label: balanceLabel }],
		amount: [{ kind: 'bet', label: betLabel }],
		stepper: [{ kind: 'step' }],
		spin: [{ kind: 'spin' }],
		auto: [{ kind: 'auto' }],
		turbo: [{ kind: 'turbo' }],
	};
	// The guide's texts name the bar's own labels and the autoplay panel's
	// range ({balance} {win} {start} {info} {paytable} {settings} {min} {max}),
	// read from where the bar reads them so the two cannot disagree.
	const rounds = [10, 1000]; // GlassBar AUTO_OPTIONS
	const fillIn: Record<string, string> = {
		balance: balanceLabel,
		win: i18nDerived.win(),
		start: gameText('start'),
		info: i18nDerived.info(),
		paytable: i18nDerived.payTable(),
		settings: i18nDerived.settings(),
		min: String(Math.min(...rounds)),
		max: String(Math.max(...rounds)),
		// the feature names the buy control's line lists
		b1: FEATURE_NAMES.buy1,
		b2: FEATURE_NAMES.buy2,
		b3: FEATURE_NAMES.buy3,
		a1: FEATURE_NAMES.act1,
		a2: FEATURE_NAMES.act2,
	};
	const fill = (text: string) => text.replace(/\{(\w+)\}/g, (m, k) => fillIn[k] ?? m);
	const controls = CONTROL_ORDER.map((key) => ({
		key,
		icons: CONTROL_ICONS[key],
		name: C.controls[key][0],
		text: fill(C.controls[key][1]),
	}));

	// The modes are not all on one number: they climb with the price ladder
	// (config.ts, from the maths). Two sentences below used to assert they were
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
	// the maths cap, from config (never typed: brief 1123E)
	const maxWin = config.betModes.base.max_win;
	// One line per feature card, in the order the buy menu shows them.
	const buyCards = [
		{ name: FEATURE_NAMES.buy1, text: G.tiers[0] },
		{ name: FEATURE_NAMES.buy2, text: G.tiers[1] },
		{ name: FEATURE_NAMES.buy3, text: G.tiers[2] },
	];
	const reelCount = config.numReels;
	const rowCount = config.numRows[0];

	const vars: RulesVars = {
		game: FEATURE_NAMES.game,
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
	const buyFor = (cost: number | undefined) =>
		C.buyFor(lang === 'en' || cost === undefined ? String(cost) : num(cost));
	const modeRows = (
		[
			[C.baseGame, 'base', C.everySpin],
			// 12-18 the active modes: every spin at this price, kept on until switched off
			[FEATURE_NAMES.act1, 'wolf_tracks', gameText('activePerSpin', { times: config.betModes.wolf_tracks.cost })],
			[FEATURE_NAMES.act2, 'building_day', gameText('activePerSpin', { times: config.betModes.building_day.cost })],
			[FEATURE_NAMES.buy1, 'bonus', buyFor(config.betModes.bonus.cost)],
			[FEATURE_NAMES.buy2, 'super_bonus', buyFor(config.betModes.super_bonus.cost)],
			[FEATURE_NAMES.buy3, 'mega_bonus', buyFor(config.betModes.mega_bonus.cost)],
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
	/** the menu opened this page: back to it */
	const close = () => (stateModal.modal = null);
	const back = () => {
		close();
		stateUi.menuOpen = true;
	};
</script>

{#if stateModal.modal?.name === 'gameRules'}
	<GlassSheet title={C.gameRulesCaps} place="centre" onclose={close} onback={back}>
		<div class="wp-rules" dir={C.dir}>
			<section class="wp-card">
				<h3>{C.howTitle}</h3>
				<p>{C.how(vars)}</p>
			</section>

			<!-- Certification asked for a user interaction guide in the game
			     information. Kept as a definition list of the actual on-screen
			     controls, in the order they sit on the bar. -->
			<section class="wp-card">
				<h3>{C.controlsTitle}</h3>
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
				<p class="wp-modes-note">{C.skipNote}</p>
			</section>

			<section class="wp-card">
				<h3>{C.modesTitle}</h3>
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

			<section class="wp-card">
				<h3>{C.wildTitle}</h3>
				<p>{G.wild}</p>
			</section>

			{#each G.sections as section, si (section.title)}
				<section class="wp-card">
					<h3>{section.title}</h3>
					{#each section.body as text, i (i)}
						<p>{text}</p>
					{/each}
				</section>
			{/each}

			<section class="wp-card">
				<h3>{C.entryTitle}</h3>
				<p>{C.entry(vars)}</p>
				<ul class="wp-controls">
					{#each buyCards as card (card.name)}
						<li class="no-icon"><div>
							<span class="wp-control-name">{card.name}</span>
							<span class="wp-control-text">{card.text}</span>
						</div></li>
					{/each}
				</ul>
				<!-- Stake asked a sibling game for this after approval: "if there is no
				     limit to the number of free spins, clarify". Here the limit exists
				     and is stated in the EXTRA LAP section; GREEN FLAG retriggers are
				     unlimited. -->
				<p>{G.limits}</p>
			</section>

			<section class="wp-card">
				<h3>{C.maxTitle}</h3>
				<p>{C.max(vars)}</p>
			</section>

			<p class="wp-foot">
				{C.foot} TM and &copy; 2026 Engine.
			</p>
			<!--
				"Engine." is DICTATED by review, not chosen. Do not "correct" it to a
				studio name.

				Hot Miami took two rounds on this exact line. 2026-09-04: "remove the
				word Stake from the General Disclaimer" — the fix reasoned about it and
				put the studio's name in. 2026-09-06 came back with the literal
				instruction: "replace Silverstars Studio with Engine". It is not the
				studio's line even though it reads like one.

				Hard Time inherited "Silverstars Studio" through the scaffold copy and
				would have shipped the already-rejected wording — which is precisely the
				regression game-reskin/references/review-findings.md §1 predicted would
				happen to the next person on perfectly sensible grounds.
			-->
			<!-- verify against the BUILD, not src: a shared component can reintroduce it
			     grep -rl "Silverstars\|Stake Engine" apps/HardTime/build/ | wc -l  -> 0 -->
		</div>
	</GlassSheet>
{/if}

<style lang="scss">
	/* the page inside ui/GlassSheet.svelte: its colours are the bar's (--gs-accent, white on glass) */
	.wp-rules {
		display: flex;
		flex-direction: column;
		gap: 10px;
		font-weight: 600;
	}

	.wp-card {
		padding: 14px 16px;
		border: 1px solid #ffffff2e;
		border-radius: 14px;
		background: #ffffff0a;

		h3 {
			margin: 0 0 8px;
			font: 800 15px/1.25 var(--gs-font);
			letter-spacing: 0.03em;
			color: var(--gs-accent);
		}

		p {
			margin: 0;
			font-size: 14px;
			line-height: 1.5;
			color: #ffffffd9;
		}

		p + p {
			margin-top: 6px;
		}
	}

	/* Controls guide: each row pairs the control as the bar draws it with what it does */
	.wp-controls {
		list-style: none;
		margin: 0;
		padding: 0;
		display: grid;
		gap: 12px;
	}

	.wp-controls li {
		display: grid;
		/* wide enough for the two-key rows; a single icon sits at the start of the same column */
		grid-template-columns: 84px 1fr;
		align-items: start;
		gap: 14px;

		&.no-icon {
			grid-template-columns: 1fr;
		}
	}

	.wp-control-icons {
		display: flex;
		gap: 6px;
	}

	.wp-bar-icon {
		width: 39px;
		height: 39px;
		flex: none;
	}

	/* a readout is wider than it is tall: it takes the whole column */
	.wp-bar-plate {
		width: 84px;
	}

	.wp-control-name {
		display: block;
		font-size: 14px;
		font-weight: 800;
		line-height: 1.3;
	}

	.wp-control-text {
		display: block;
		margin-top: 2px;
		font-size: 13px;
		line-height: 1.45;
		color: #ffffffc7;
	}

	/* RTP and max win per mode: the numbers being certified, in full white */
	.wp-modes {
		width: 100%;
		border-collapse: collapse;
		font-size: 13px;
		line-height: 1.3;

		th,
		td {
			padding: 8px 8px 8px 0;
			text-align: start;
			border-bottom: 1px solid #ffffff24;
		}

		thead th {
			font-weight: 800;
			font-size: 12px;
			color: #ffffffb8;
		}

		tbody th {
			font-weight: 800;
		}

		tbody td {
			color: #ffffffc7;
		}

		tbody td:nth-child(3),
		tbody td:nth-child(4) {
			color: #fff;
			font-weight: 800;
			font-variant-numeric: tabular-nums;
			white-space: nowrap;
		}

		tbody tr:last-child th,
		tbody tr:last-child td {
			border-bottom: 0;
		}
	}

	.wp-card .wp-modes-note {
		margin-top: 10px;
		font-size: 12.5px;
		color: #ffffffa6;
	}

	.wp-card .wp-controls + p {
		margin-top: 12px;
	}

	.wp-foot {
		margin: 4px 8px 2px;
		font-size: 12px;
		line-height: 1.5;
		text-align: center;
		color: #ffffffa6;
	}

	@media (max-width: 480px) {
		.wp-card {
			padding: 12px;
		}
		.wp-controls li {
			grid-template-columns: 70px 1fr;
			gap: 10px;
		}
		.wp-bar-icon {
			width: 32px;
			height: 32px;
		}
		.wp-bar-plate {
			width: 70px;
		}
		.wp-modes {
			font-size: 12px;
		}
	}
</style>
