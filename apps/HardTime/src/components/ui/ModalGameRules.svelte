<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import { base } from '$app/paths';

	import config from '../../game/config';
	import { popupGhost } from './popupGhost';
	import { getSocialTerms } from '../../game/socialTerms';
	import {
		commonText,
		numberIn,
		pctIn,
		rulesLang,
		type ControlKey,
		type RulesVars,
	} from '../../game/rulesCommon';
	import { gameRulesText } from '../../game/rulesText';
	import { gameText, gameTextEn } from '../../game/i18nText';
	import { INMATE_SPECS } from '../../game/inmates';
	import { stateGame } from '../../game/stateGame.svelte';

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

	// Controls guide. Each row shows the actual button art from the bet bar, so a
	// player matches what they read to what they see rather than decoding a name.
	// Icons come from static/, not the pixi asset pipeline — this panel is DOM.
	// hardTimeUiIcons, not capoUiIcons. This is built as a TEMPLATE LITERAL —
	// `${ICONS}/${name}.png` — so the folder and the filename never appear next to
	// each other in the source. A grep for "sprites/capoUiIcons/" finds nothing,
	// which is how the dead-asset pass deleted the folder on 2026-09-15 and left
	// every control icon in this panel a broken image. Path-literal greps cannot
	// see a split path; the build's asset guard reads assets.ts and this is a DOM
	// panel, so nothing caught it either.
	const ICONS = `${base}/assets/sprites/hardTimeUiIcons`;
	// `icons` is a list because a control can be a pair — the stepper is two keys,
	// and showing only one of them would misrepresent it. Buy Bonus has none: on
	// the bar it is a labelled plate rather than a glyph, so there is no icon that
	// would actually match what the player sees.
	const CONTROL_ICONS: [ControlKey, string[]][] = [
		['spin', ['spin']],
		['stepper', ['decrease', 'increase']],
		['amount', []],
		['buy', []],
		// Engine [235] (v34 self-check 2026-12-24): the steel tile with the inmate's face and the two arrows
		['inmate', []],
		['auto', ['autoSpin']],
		['turbo', ['turbo']],
		['menu', ['menu']],
		['info', ['info']],
		['settings', ['settings']],
		['paytable', ['payTable']],
		// bar v3 (2026-11-12): no mute button on the bar — the menu carries the
		// effects and music volume sliders (see 'menu' / 'settings')
	];
	const controls = CONTROL_ICONS.map(([key, icons]) => ({
		icons,
		plate: key === 'amount' ? C.amountPlate : undefined,
		// bar v3: the buy tile carries the brass padlock (ui/MummyBar.svelte)
		padlock: key === 'buy',
		swap: key === 'inmate',
		name: C.controls[key][0],
		text: C.controls[key][1],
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
	// Fallback 12000, not Capo Nostra's 20000 — it can only be read if the config
	// is missing, and then it would advertise a cap this game cannot pay.
	const maxWin = config.betModes?.base?.max_win ?? 12000;
	const buyCost = config.betModes?.bonus?.cost;
	// Every tier awards the same number of spins; the scatter count selects which
	// tier is played rather than how long it lasts (maths: freespin_triggers).
	// 8, not 10 — see the note on FREE_SPINS in ModalPayTable.svelte. Both were
	// left at Capo Nostra's count by the scaffold copy, and both are player-facing.
	const baseFreeSpins = 8;
	const reelCount = config.numReels;
	// 4, not 3 — this game is 5x4. The old ?? 3 would have printed "5X3" if the
	// key ever went missing, disagreeing with LoadingScreen and ModalPayTable,
	// which both fall back to 4.
	const rowCount = config.numRows?.[0] ?? 4;

	const vars: RulesVars = {
		game: 'Rap Sheet',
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
	const TIERS = [
		['Lockdown', 3],
		['Riot', 4],
		['Breakout', 5],
	] as const;

	// Per-mode RTP and max win, read straight out of the maths config rather than
	// written into the prose. Certification asks for both to be clearly stated for
	// every mode available; spelling them out in one table is harder to miss than
	// leaving them scattered through the sections, and taking the numbers from
	// config means they cannot drift away from what the game actually pays.
	type BetMode = { cost?: number; rtp?: number; max_win?: number };
	const buyFor = (cost: number | undefined) =>
		C.buyFor(lang === 'en' || cost === undefined ? String(cost) : num(cost));
	// The three base modes (SPEC 選角), one row each. What their lights do is the
	// maths' own measurement (config.inmates, from design/check_inmates.py).
	const inmateText = (key: Parameters<typeof gameText>[0], en: string) => (social ? en : gameText(key));
	const BEAMS = {
		1: inmateText('pickBeamsLow', 'Searchlights often, smaller multipliers'),
		2: inmateText('pickBeamsMedium', 'Balanced searchlights and multipliers'),
		3: inmateText('pickBeamsHigh', 'Searchlights rare, bigger multipliers'),
	};
	const inmates = INMATE_SPECS.map((spec) => ({
		name: spec.name,
		key: spec.configKey,
		beams: BEAMS[spec.volatility],
		range: `1×–${num(config.inmates[spec.configKey].lightMax)}×`,
	}));
	const modeRows = (
		[
			...inmates.map((inmate) => [`${inmate.name} (${C.baseGame})`, inmate.key, C.everySpin] as const),
			[`${TIERS[0][0]} (${C.scatters(TIERS[0][1])})`, 'bonus', buyFor(config.betModes?.bonus?.cost)],
			[`${TIERS[1][0]} (${C.scatters(TIERS[1][1])})`, 'bonus_hits', buyFor(config.betModes?.bonus_hits?.cost)],
			[`${TIERS[2][0]} (${C.scatters(TIERS[2][1])})`, 'bonus_epic', buyFor(config.betModes?.bonus_epic?.cost)],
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
		<div class="wp-rules" use:popupGhost dir={C.dir}>
			<h2>RAP SHEET — {C.gameRulesCaps}</h2>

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
					{#each controls as control (control.name)}
						<li>
							<span class="wp-control-icons">
								{#each control.icons as name (name)}
									<img src={`${ICONS}/${name}.png`} alt="" aria-hidden="true" />
								{/each}
								<!--
									Buy Bonus has no glyph on the bar, it has a labelled plate, so
									the icon column carries a miniature of that plate. Dropping the
									column entirely (what `no-icon` did here) pulled this one row's
									name 4.6rem left of every other one, and it stopped reading as
									an entry in the list at all — it read as a section heading
									sitting between "Decrease / increase" and "Auto Spin".
								-->
								{#if control.plate}
									<span class="wp-control-plate">{control.plate}</span>
								{/if}
								{#if control.padlock}
									<!-- the buy tile's glyph, drawn as the bar draws it -->
									<svg class="wp-control-padlock" viewBox="-50 -56 100 104" aria-hidden="true">
										<path d="M-24 -2 V-24 A24 24 0 0 1 24 -24 V-2" fill="none" stroke="#0b0c0e" stroke-width="15" stroke-linecap="round" />
										<path d="M-24 -2 V-24 A24 24 0 0 1 24 -24 V-2" fill="none" stroke="#b8bec4" stroke-width="8" stroke-linecap="round" />
										<rect x="-38" y="-6" width="76" height="58" rx="10" fill="#d8b24a" stroke="#0b0c0e" stroke-width="6" />
										<circle cx="0" cy="16" r="8" fill="#0b0c0e" />
										<path d="M-5 18 H5 L7 38 H-7 Z" fill="#0b0c0e" />
									</svg>
								{/if}
								{#if control.swap}
									<!-- the change-inmate tile as the bar draws it: whoever stands beside the reels now, and the two arrows -->
									<span class="wp-control-inmate">
										<img src={`${base}/assets/sprites/hardTimeUi/button_plate.png`} alt="" aria-hidden="true" />
										<img class="face" src={`${base}/assets/sprites/hardTimePick/${stateGame.inmate}_head.webp`} alt="" aria-hidden="true" />
										<svg viewBox="-12 -12 24 24" aria-hidden="true">
											<circle r="10" fill="#0b0c0e" stroke="#d8b24a" stroke-width="1.4" />
											<path d="M5 -2.7 H-4.6 M-2 -5.1 L-5 -2.7 L-2 -0.3 M-5 2.7 H4.6 M2 0.3 L5 2.7 L2 5.1" fill="none" stroke="#e6e3dc" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" />
										</svg>
									</span>
								{/if}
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
				<h3><span class="wp-accent-bar"></span>{inmateText('inmatesTitle', gameTextEn('inmatesTitle'))}</h3>
				<p>{inmateText('inmatesRule', gameTextEn('inmatesRule'))}</p>
				<ul class="wp-controls">
					{#each inmates as inmate (inmate.key)}
						<li class="no-icon"><div>
							<span class="wp-control-name">{inmate.name}</span>
							<span class="wp-control-text">{inmate.beams} (<bdi>{inmate.range}</bdi>)</span>
						</div></li>
					{/each}
				</ul>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{C.wildTitle}</h3>
				<p>{G.wild}</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{G.lightTitle}</h3>
				<p>{@html G.light[0]}</p>
				<p>{@html G.light[1]}</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{G.beamsTitle}</h3>
				<p>{@html G.beams}</p>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{C.scatterTitle}</h3>
				<p>{@html G.scatter(baseFreeSpins)}</p>
				<ul class="wp-controls">
					<li class="no-icon"><div>
						<span class="wp-control-name">{C.scatters(3)} &mdash; Lockdown</span>
						<span class="wp-control-text">{@html G.tiers[0]}</span>
					</div></li>
					<li class="no-icon"><div>
						<span class="wp-control-name">{C.scatters(4)} &mdash; Riot</span>
						<span class="wp-control-text">{@html G.tiers[1]}</span>
					</div></li>
					<li class="no-icon"><div>
						<span class="wp-control-name">{C.scatters(5)} &mdash; Breakout</span>
						<span class="wp-control-text">{@html G.tiers[2]}</span>
					</div></li>
				</ul>
			</section>

			<section class="wp-card">
				<h3><span class="wp-accent-bar"></span>{C.retrigTitle}</h3>
				<p>{C.retrig}</p>
				<!-- Stake asked Deadwood Express for this after approval (2026-10-04): "if
				     there is no limit to the number of free spins, clarify". -->
				<p>{C.noLimit}</p>
			</section>

			{#if buyCost}
				<section class="wp-card">
					<h3><span class="wp-accent-bar"></span>{C.entryTitle}</h3>
					<p>{C.entry(vars)}</p>
				</section>
			{/if}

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
		width: min(36rem, 90vw);
		max-width: 36rem;
		max-height: 80vh;
		overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		overscroll-behavior: contain;
		padding: 1.5rem 1.75rem;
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
		&::-webkit-scrollbar {
			width: 5px;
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
			font-weight: 800;
			letter-spacing: 0.08em;
			font-family: var(--hm-title-font);
			background: linear-gradient(135deg, var(--capo-gold-light) 0%, var(--capo-gold) 50%, var(--capo-gold-dark) 100%);
			background-size: 200% auto;
			-webkit-background-clip: text;
			-webkit-text-fill-color: transparent;
			background-clip: text;
			animation: shimmer 4s linear infinite;
			filter: drop-shadow(0 0 18px rgba(var(--capo-gold-rgb), 0.4));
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
	   the whole width. The Controls list no longer uses this: see the miniature
	   plate in .wp-control-plate. */
	.wp-controls li.no-icon {
		grid-template-columns: 1fr;
	}

	/* A miniature of the bar's Buy Bonus plate, sized to the same 4.6rem column
	   the glyphs occupy so the row's name lines up with every other row's.

	   Its face was #14171a — the platform-chrome grey from uiTheme.ts's hacksaw
	   block, copied here while that skin was the default. It is a picture of the
	   bar, so it has to track whichever bar is actually drawn; now that the game's
	   own skin is the default it takes the game's own panel colour. */
	.wp-control-padlock {
		width: 2.1rem;
		height: 2.1rem;
	}
	/* the change-inmate tile: plate, face, arrows, at the padlock's size plus a third so the face can be read */
	.wp-control-inmate {
		position: relative;
		width: 2.8rem;
		height: 2.8rem;
	}
	.wp-controls .wp-control-inmate img {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		margin: 0;
	}
	.wp-controls .wp-control-inmate img.face {
		inset: 13%;
		width: 74%;
		height: 74%;
	}
	.wp-control-inmate svg {
		position: absolute;
		right: 2%;
		bottom: 2%;
		width: 40%;
		height: 40%;
	}
	.wp-control-plate {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 4.6rem;
		min-height: 2.1rem;
		padding: 0.2rem 0.15rem;
		box-sizing: border-box;
		border: 1px solid rgba(var(--capo-gold-light-rgb), 0.45);
		border-radius: 4px;
		background: var(--capo-ink);
		color: var(--capo-bone);
		font-size: 0.5rem;
		font-weight: 700;
		letter-spacing: 0.04em;
		line-height: 1.15;
		text-align: center;
		text-transform: uppercase;
	}

	.wp-control-icons {
		display: flex;
		align-items: center;
		gap: 0.4rem;
	}

	.wp-controls img {
		width: 2.1rem;
		height: 2.1rem;
		object-fit: contain;
		/* nudge down so the glyph optically centres on the first line of text */
		margin-top: -0.15rem;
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
		border-bottom: 1px solid rgba(var(--capo-bone-rgb), 0.07);
	}

	.wp-modes thead th {
		color: rgba(var(--capo-gold-rgb), 0.9);
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		font-size: 0.72rem;
		border-bottom-color: rgba(var(--capo-gold-rgb), 0.35);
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
		border: 8px solid transparent;
		border-image: url('/assets/sprites/hardTimeUi/buy_card_frame.svg') 96 stretch;
		border-radius: 0.75rem;
		background: rgba(var(--capo-bone-rgb), 0.03);
		backdrop-filter: blur(6px);
		-webkit-backdrop-filter: blur(6px);
		border: 1px solid rgba(var(--capo-bone-rgb), 0.05);
		transition: all 0.3s cubic-bezier(0.22, 1, 0.36, 1);
		animation: cardFadeIn 0.4s cubic-bezier(0.22, 1, 0.36, 1) both;

		&:nth-child(2) { animation-delay: 0.05s; }
		&:nth-child(3) { animation-delay: 0.1s; }
		&:nth-child(4) { animation-delay: 0.15s; }
		&:nth-child(5) { animation-delay: 0.2s; }
		&:nth-child(6) { animation-delay: 0.25s; }
		&:nth-child(7) { animation-delay: 0.3s; }
		&:nth-child(8) { animation-delay: 0.35s; }
		&:nth-child(9) { animation-delay: 0.4s; }
		&:nth-child(10) { animation-delay: 0.45s; }
		&:nth-child(11) { animation-delay: 0.5s; }

		&:hover {
			background: rgba(var(--capo-gold-rgb), 0.06);
			border-color: rgba(var(--capo-gold-rgb), 0.18);
			box-shadow: 0 0 16px rgba(var(--capo-gold-rgb), 0.1);
		}

		h3 {
			display: flex;
			align-items: center;
			gap: 0.5rem;
			margin: 0 0 0.35rem;
			font-size: 1.05rem;
			font-weight: 700;
			color: var(--capo-gold);
		}

		p {
			margin: 0;
			font-size: 0.88rem;
			line-height: 1.55;
			opacity: 0.88;
			padding-left: 0.9rem;
		}
	}

	.wp-accent-bar {
		display: inline-block;
		width: 3px;
		height: 1.1em;
		border-radius: 2px;
		background: linear-gradient(180deg, var(--capo-gold), var(--capo-gold-dark));
		flex-shrink: 0;
		animation: accentPulse 3s ease-in-out infinite;
	}

	.wp-divider {
		width: 60%;
		height: 1px;
		margin: 0.25rem auto;
		background: linear-gradient(90deg, transparent, rgba(var(--capo-gold-rgb), 0.3), rgba(var(--capo-gold-light-rgb), 0.2), transparent);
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
