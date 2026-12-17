<script lang="ts">
	import MineWordmarkImage from './MineWordmarkImage.svelte';
	import PixelAnim from './PixelAnim.svelte';
	import { symbolAct, figureIdle } from '../../game/htmlActs';
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import { base } from '$app/paths';

	import config from '../../game/config';
	import assets from '../../game/assets';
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
	const highlights = [
		{ title: FEATURE_NAMES.car, icon: assets.hhCarRest.src, text: G.special.CAR, accent: '#d34242', anim: { atlas: assets.hhCarDrive.src, fps: 14 } },
		{ title: FEATURE_NAMES.duel, icon: assets.bbVS.src, text: G.special.VS, accent: '#9b5ad8', anim: { ...symbolAct('VS'), pauseMs: 1200 } },
		{ title: FEATURE_NAMES.extra, icon: assets.bbKILL.src, text: G.tiers[1], accent: '#5cd0b4', anim: { ...symbolAct('KILL'), pauseMs: 1700 } },
	].map((item) => ({ ...item, text: item.text.startsWith(item.title) ? item.text.slice(item.title.length).replace(/^[\s:：—–-]+/, '') : item.text }));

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
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div
			class="wp-rules"
			use:popupGhost
			dir={C.dir}
			style:--scene={`url("${assets.bbSceneMg.src}")`}
			style:--rules-sign={`url("${assets.bbScrollPanel.src}")`}
			style:--btn={`url("${assets.lkBtnGold.src}")`}
			style:--btn-lit={`url("${assets.lkBtnGoldLit.src}")`}
		>
			<div class="lk-hero" aria-hidden="true">
				<img class="lk-hero-logo" src={assets.mrLogo.src} alt="" />
				<span class="lk-hero-fig"><PixelAnim class="lk-hero-c" {...figureIdle('driver')} /></span>
			</div>
			<h2 class="mr-rules-title">{C.gameRulesCaps}</h2>

			<div class="lk-overview">
				<div class="lk-facts">
					<div class="lk-fact"><span>{reelCount}×{rowCount} · {C.factLines}</span><b>{num(lineCount)}</b></div>
					<div class="lk-fact"><span>{C.modesHead[2]}</span><b>{rtpRangePct}</b></div>
					<div class="lk-fact lk-fact-max"><span>{C.modesHead[3]}</span><b>{num(maxWin)}×</b></div>
				</div>
				<div class="lk-features">
					{#each highlights as item (item.title)}
						<div style:--accent={item.accent}>
							<span class="lk-well">
								{#if item.anim}
									<PixelAnim class="lk-anim" {...item.anim} />
								{:else}
									<img src={item.icon} alt="" />
								{/if}
							</span>
							<strong><MineWordmarkImage text={item.title} height="1.5em" /></strong><p>{item.text}</p>
						</div>
					{/each}
				</div>
				<button class="lk-paytable" type="button" onclick={() => (stateModal.modal = { name: 'payTable' })}>{C.payTableTitle}</button>
			</div>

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

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span><MineWordmarkImage text={C.wildTitle} /></h3>
				<p>{G.wild}</p>
			</section>

			{#each G.sections as section (section.title)}
				<section class="wp-card">
					<h3><span class="wp-accent-bar"></span>{section.title}</h3>
					{#each section.body as text, i (i)}
						<p>{text}</p>
					{/each}
				</section>
			{/each}

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{C.entryTitle}</h3>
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
				<h3><span class="wp-accent-bar"></span>{C.maxTitle}</h3>
				<p>{C.max(vars)}</p>
			</section>

			<div class="wp-divider"></div>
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
	</Popup>
{/if}

<style lang="scss">
	.wp-rules .mr-rules-title {
		margin: 0.3rem auto 0;
		width: min(68%, 18rem);
		padding: 0.56rem 8%;
		background: var(--rules-sign) center 57% / 100% 290% no-repeat;
		color: #311a16;
		text-shadow: none;
		box-sizing: border-box;
		overflow-wrap: anywhere;
	}

	/* 12-12 polish: hero banner, stat plaques, feature wells, a gold pixel paytable button */
	.lk-hero {
		position: relative;
		display: flex;
		align-items: flex-end;
		justify-content: center;
		gap: 0.6rem;
		margin: -0.2rem -0.3rem 0;
		padding: 0.6rem 0.5rem 0;
		min-height: 6.6rem;
		background:
			linear-gradient(180deg, rgba(var(--capo-ink-deep-rgb), 0.25) 0%, rgba(var(--capo-ink-deep-rgb), 0.15) 55%, rgba(var(--capo-ink-deep-rgb), 0.85) 100%),
			var(--scene) 50% 38% / 135% auto;
		image-rendering: pixelated;
		box-shadow: inset 3px 3px 0 #000, inset -3px -3px 0 var(--lk-stone);
		overflow: hidden;
	}
	.lk-hero-fig {
		position: absolute;
		right: 8%;
		bottom: 0;
		height: 6.4rem;
		margin-bottom: -0.25rem;
		filter: drop-shadow(3px 3px 0 rgba(var(--capo-ink-deep-rgb), 0.6));
	}
	.lk-hero-fig :global(.lk-hero-c) { height: 100%; width: auto; }
	.lk-hero-logo {
		align-self: center;
		width: auto;
		height: 5.4rem;
		max-width: 54%;
		object-fit: contain;
		margin-bottom: 0.4rem;
		filter: drop-shadow(0 4px 0 rgba(var(--capo-ink-deep-rgb), 0.7));
	}
	@media (max-width: 520px) { .lk-hero-fig { height: 4.6rem; } .lk-hero { min-height: 5rem; } }

	.lk-overview { display: grid; gap: 10px; padding-block: 6px 14px; }
	.lk-facts, .lk-features { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
	.lk-fact {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 2px;
		padding: 8px 6px 7px;
		background: linear-gradient(180deg, #2c3148 0%, var(--capo-ink-deep) 100%);
		box-shadow: inset 3px 3px 0 var(--lk-stone), inset -3px -3px 0 #000;
		text-align: center;
	}
	.lk-fact span {
		font-family: var(--hm-title-font);
		font-size: 0.7rem;
		letter-spacing: 0.1em;
		color: var(--capo-parchment);
		opacity: 0.85;
	}
	.lk-fact b {
		font-family: var(--hm-number-font);
		font-size: 1.45rem;
		line-height: 1.05;
		color: var(--capo-gold-light);
		text-shadow: 2px 2px 0 #000;
	}
	.lk-fact-max b { font-size: 1.6rem; }
	.lk-features > div {
		position: relative;
		padding: 10px 8px 9px;
		text-align: center;
		background: var(--capo-ink-deep);
		box-shadow: inset 3px 3px 0 #000, inset -3px -3px 0 var(--lk-stone);
		border-top: 4px solid var(--accent);
	}
	.lk-features strong {
		display: block;
		margin-top: 4px;
		font-family: var(--hm-title-font);
		letter-spacing: 0.06em;
		color: var(--capo-gold-light);
		text-shadow: 2px 2px 0 #000;
	}
	.lk-well {
		display: flex;
		align-items: center;
		justify-content: center;
		height: 4.2rem;
		margin: 0 auto;
		background: radial-gradient(ellipse 50% 60% at 50% 65%, color-mix(in srgb, var(--accent) 40%, transparent) 0%, transparent 72%);
	}
	.lk-well img { width: 52px; height: 52px; object-fit: contain; image-rendering: pixelated; }
	.lk-well :global(.lk-anim) { height: 100%; width: auto; max-width: 100%; }
	.lk-features p { margin: 4px 0 0; font-size: 0.85em; overflow-wrap: anywhere; }
	.lk-paytable {
		justify-self: center;
		min-width: 14rem;
		padding: 2px 1.4rem;
		border: 12px solid transparent;
		border-image: var(--btn) 32 fill / 12px stretch;
		image-rendering: pixelated;
		background: none;
		font-family: var(--hm-title-font);
		font-weight: 700;
		font-size: 0.95rem;
		letter-spacing: 0.1em;
		color: var(--capo-ink-deep);
		cursor: pointer;
		transition: transform 0.1s steps(2);
	}
	.lk-paytable:hover, .lk-paytable:focus-visible { border-image-source: var(--btn-lit); transform: translateY(-2px); }
	@media (max-width: 520px) { .lk-features { grid-template-columns: 1fr; } }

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

	@keyframes cardFadeIn {
		from {
			opacity: 0;
			transform: translateY(10px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	@keyframes shimmer {
		0% { background-position: -200% center; }
		100% { background-position: 200% center; }
	}

	@keyframes accentPulse {
		0%, 100% { opacity: 0.7; box-shadow: 0 0 6px rgba(var(--capo-gold-rgb), 0.3); }
		50% { opacity: 1; box-shadow: 0 0 12px rgba(var(--capo-gold-rgb), 0.55); }
	}

	.wp-rules {
		/* sit above the Popup's full-screen click-to-close layer (z-index 2),
		   otherwise the overlay swallows wheel/touch events and blocks scrolling */
		position: relative;
		z-index: 100;
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
		/* 12-12: wider, for the hero banner and three plaques side by side */
		width: min(46rem, 92vw);
		max-width: 46rem;
		max-height: 86vh;
		overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		overscroll-behavior: contain;
		padding: 0.6rem 0.9rem;
		/* Loot Knight 12-05: the panel is a stepped slate plate (ui/frame_panel.png, game/pixelFrames.ts) */
		box-sizing: border-box;
		border: 24px solid transparent;
		border-image: var(--lk-frame-panel) 32 fill / 24px stretch;
		image-rendering: pixelated;
		color: var(--capo-bone);
		text-align: left;
		/* Body copy in Saira.

		   These two panels are NOT rendered inside .pop-up-wrap — verified in the
		   running game, the parent chain is div > div > body — so every
		   :global(.pop-up-wrap p) rule in Modals.svelte misses them and they
		   inherited the font from <body>, which the shared template still sets to
		   'proxima-nova'. That is a domain-locked Adobe Typekit face this app never
		   loads, so it resolved to the browser's default sans and these panels ran
		   in the operating system's UI font: the exact "standard fonts" finding
		   game/fonts.ts records certification raising once already. Confirmed live
		   with getComputedStyle before the fix, which reported proxima-nova on the
		   paragraph under the PAY TABLE heading. */
		font-family: var(--gb-body-font);
		animation: slideUp 0.4s cubic-bezier(0.22, 1, 0.36, 1) both;

		/* custom scrollbar */
		/* square gold scrollbar on an ink track (pixel UI) */
		&::-webkit-scrollbar {
			width: 6px;
		}


		&::-webkit-scrollbar-track {
			background: rgba(var(--capo-bone-rgb), 0.04);
			border-radius: 4px;
		}
		&::-webkit-scrollbar-thumb {
			background: linear-gradient(180deg, var(--capo-gold) 0%, var(--capo-gold-light) 100%);
			border-radius: 4px;
		}

		h2 {
			margin: 0 0 0.35rem;
			text-align: center;
			font-size: 1.65rem;
			font-weight: 700;
			letter-spacing: 0.08em;
			font-family: var(--hm-title-font);
			color: var(--capo-gold-light);
			text-shadow: 3px 3px 0 var(--capo-ink-deep);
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

	/* the BALANCE readout is wider than it is tall: it takes the whole column */
	.wp-bar-plate {
		width: 4.6rem;
	}

	.wp-control-name {
		display: block;
		color: var(--capo-bone);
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

	/* Mode comparison table — RTP and max win per mode, as certification asks
	   these be clearly stated for every mode. Values come from the maths config
	   (see modeRows), so the table cannot drift from what the game pays. */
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
		border-bottom: 3px solid var(--lk-slate);
	}

	.wp-modes thead th {
		color: rgba(var(--capo-gold-rgb), 0.9);
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		font-size: 0.72rem;
		border-bottom-color: var(--capo-gold-dark);
	}

	.wp-modes tbody th {
		color: var(--capo-bone);
		font-weight: 700;
		white-space: nowrap;
	}

	/* RTP and max win are the two numbers being certified — keep them legible
	   rather than letting them sit in body-copy grey. And set them in the number
	   face (Orbitron, --hm-number-font) with tabular figures, per ART_BRIEF §9.5:
	   they are a column of values to be compared down the page, which is exactly
	   what proportional running-text figures make harder. */
	.wp-modes tbody td:nth-child(3),
	.wp-modes tbody td:nth-child(4) {
		color: var(--capo-bone);
		font-family: var(--hm-number-font);
		font-variant-numeric: tabular-nums;
		font-weight: 600;
		white-space: nowrap;
	}

	.wp-modes tbody tr:last-child th,
	.wp-modes tbody tr:last-child td {
		border-bottom: none;
	}

	.wp-modes-note {
		margin-top: 0.5rem;
		font-size: 0.76rem;
		opacity: 0.75;
	}

	.wp-card {
		padding: 0.85rem 1rem;
		background: var(--capo-ink-deep);
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--lk-stone);
		animation: cardFadeIn 0.3s steps(3) both;

		&:hover {
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--capo-gold-dark);
		}

		h3 {
			display: flex;
			align-items: center;
			gap: 0.55rem;
			margin: 0 0 0.45rem;
			font-family: var(--hm-title-font);
			font-size: 1.05rem;
			font-weight: 700;
			letter-spacing: 0.08em;
			color: var(--capo-gold);
		}

		p {
			margin: 0;
			font-size: 0.88rem;
			line-height: 1.55;
			color: var(--capo-parchment);
			padding-left: 0.9rem;
		}
	}

	/* a gold pixel stud before each heading (was a pulsing gradient bar) */
	.wp-accent-bar {
		display: inline-block;
		width: 6px;
		height: 6px;
		background: var(--capo-gold-light);
		box-shadow: 3px 3px 0 var(--capo-gold-dark);
		flex-shrink: 0;
	}

	.wp-divider {
		width: 60%;
		height: 3px;
		margin: 0.25rem auto;
		background: repeating-linear-gradient(90deg, var(--capo-gold-dark) 0 6px, transparent 6px 12px);
	}

	.wp-foot {
		margin: 0;
		font-size: 0.75rem;
		opacity: 0.5;
		text-align: center;
		line-height: 1.45;
		letter-spacing: 0.02em;
	}
</style>
