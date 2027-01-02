<script lang="ts">
	import Panel from './Panel.svelte';
	import FeatureScene, { type Scene } from './FeatureScene.svelte';
	import { page } from '../../game/pageDot.svelte';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import { base } from '$app/paths';

	import config from '../../game/config';
	import assets from '../../game/assets';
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
	import { gameRulesText } from '../../game/rulesText';
	import { FEATURE_NAMES, featureTextVars } from '../../game/featureRules';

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

	// Controls guide, in the order the controls sit on the bet bar (bar v3,
	// ui/MummyBar.svelte, 2026-11-11): the buy tile, then along the console the
	// menu bars and the menu panel's rows, BALANCE / WIN, the BET box and its
	// arrows, Spin, and Auto Spin over Turbo. Each row shows the control as the
	// bar draws it (ui/BarIcon.svelte), so a player matches what they read to
	// what they see; every pressable control is listed (house-rules D2 item 9:
	// the old guide still showed the shared bar's icons and promised autoplay
	// stop conditions this bar does not have).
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
	const rounds = AUTO_ROUNDS.map(Number).filter((n) => Number.isFinite(n));
	const fillIn: Record<string, string> = {
		balance: balanceLabel,
		win: i18nDerived.win(),
		start: gameText('start'),
		info: i18nDerived.info(),
		paytable: i18nDerived.payTable(),
		settings: i18nDerived.settings(),
		min: String(Math.min(...rounds)),
		max: String(Math.max(...rounds)),
		// the feature names the buy control's line lists (featureRules FEATURE_NAMES)
		car: FEATURE_NAMES.car,
		duel: FEATURE_NAMES.duel,
		fg: FEATURE_NAMES.fg,
		sfg: FEATURE_NAMES.sfg,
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
		{ name: FEATURE_NAMES.car, text: G.tiers[2] },
		{ name: FEATURE_NAMES.duel, text: G.tiers[3] },
		{ name: FEATURE_NAMES.fg, text: G.tiers[0] },
		{ name: FEATURE_NAMES.sfg, text: G.tiers[1] },
	];
	const reelCount = config.numReels;
	const rowCount = config.numRows[0];
	const featureVars = featureTextVars(lang);
	const highlights = (
		[
			{ title: FEATURE_NAMES.car, scene: 'dash', text: gameText('tipCar', featureVars) },
			{ title: FEATURE_NAMES.duel, scene: 'duel', text: gameText('tipDuel', featureVars) },
			{ title: FEATURE_NAMES.extra, scene: 'chest', text: gameText('tipExtraLap', featureVars) },
		] as { title: string; scene: Scene; text: string }[]
	).map((item) => ({ ...item, text: item.text.startsWith(item.title) ? item.text.slice(item.title.length).replace(/^[\s:：—–-]+/, '') : item.text }));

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
			[FEATURE_NAMES.car, 'buy_car', buyFor(config.betModes.buy_car.cost)],
			[FEATURE_NAMES.duel, 'buy_vs', buyFor(config.betModes.buy_vs.cost)],
			[FEATURE_NAMES.fg, 'bonus', buyFor(config.betModes.bonus.cost)],
			[FEATURE_NAMES.sfg, 'super_bonus', buyFor(config.betModes.super_bonus.cost)],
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
	<Panel book title={C.gameRulesCaps} dir={C.dir} onclose={() => (stateModal.modal = null)}>
		<div class="wp-rules">
			<!-- the first page: the game's name, its figures, its three features -->
			<div class="front">
				<img src={assets.bbLogo.src} alt={FEATURE_NAMES.game} />
				<dl>
					<div><dt>{reelCount}×{rowCount} · {C.factLines}</dt><dd>{num(lineCount)}</dd></div>
					<div><dt>{C.modesHead[2]}</dt><dd>{rtpRangePct}</dd></div>
					<div><dt>{C.modesHead[3]}</dt><dd>{num(maxWin)}×</dd></div>
				</dl>
				<div class="features {page.shape}">
					{#each highlights as item (item.title)}
						<div><FeatureScene scene={item.scene} dot={page.dot} /><strong>{item.title}</strong><p>{item.text}</p></div>
					{/each}
				</div>
			</div>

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
									<BarIcon kind={icon.kind} label={icon.label} />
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

			{#each G.sections as section (section.title)}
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
	</Panel>
{/if}

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	/* ink on the handbook's pages (Panel.svelte); a red heading ruled off under each chapter's name */
	.front { break-after: column; display: flex; flex-direction: column; align-items: center; gap: dots(5); margin-bottom: dots(8);
		img { width: dots(124); image-rendering: pixelated; margin-top: dots(-2); }
	}
	dl { align-self: stretch; margin: 0; display: grid; grid-template-columns: repeat(3, 1fr); gap: dots(3);
		div { border: dots(8) solid transparent; border-image: var(--pl-well); text-align: center; margin: 0; display: flex; flex-direction: column; justify-content: space-between; gap: dots(2); }
		dt { font: 700 max(10px, dots(5)) / 1.1 var(--hm-title-font); color: var(--capo-gold-light); margin: 0 dots(-5); }
		dd { margin: 0 dots(-5); font: 700 dots(6.667) / 1 var(--hm-number-font); color: var(--capo-bone); }
	}
	.features { display: grid; grid-template-columns: repeat(3, dots(62)); justify-content: space-between; align-self: stretch; text-align: center; --cut: 13; p { margin: 0; } strong { display: block; margin: dots(3) dots(-3) dots(1); font-size: max(10px, dots(5)); } }
	strong, .wp-control-name { font: 700 max(10px, dots(6.667)) / 1.3 var(--hm-title-font); color: #9c263d; }
	.port, .small { grid-template-columns: 1fr; gap: dots(6); text-align: start; > div { display: grid; grid-template-columns: auto 1fr; column-gap: dots(6); align-content: center; } > div :global(.window) { grid-row: 1 / 3; } strong { margin: 0; align-self: end; } }
	h3 {
		break-after: avoid;
		margin: 0 0 dots(3);
		padding-bottom: dots(2);
		border-bottom: var(--d) solid var(--capo-gold-dark);
		font: 700 max(10px, dots(6.667)) / 1.3 var(--hm-title-font);
		text-transform: uppercase;
		color: #9c263d;
	}
	.wp-card { margin: 0 0 dots(8); }
	p { margin: 0 0 dots(3); orphans: 2; widows: 2; }
	ul { list-style: none; margin: 0 0 dots(3); padding: 0; }
	li { break-inside: avoid; display: flex; align-items: center; gap: dots(5); padding: dots(2) 0; & + li { border-top: var(--d) dotted var(--capo-gold-dark); } > div { flex: 1; min-width: 0; } }
	.wp-control-icons { flex: none; display: grid; gap: dots(2); }
	.wp-control-name { display: block; }
	table { width: 100%; border-collapse: collapse; margin-bottom: dots(3); break-inside: avoid; }
	th, td { padding: dots(2) dots(1); text-align: start; border-bottom: var(--d) dotted var(--capo-gold-dark); vertical-align: top; }
	th { font-weight: 700; }
	thead th { font: 700 max(10px, dots(5)) / 1.2 var(--hm-title-font); color: #9c263d; }
</style>
