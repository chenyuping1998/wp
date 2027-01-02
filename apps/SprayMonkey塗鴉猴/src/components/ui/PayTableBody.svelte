<script lang="ts">
	import { stateBet, stateUrlDerived } from 'state-shared';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { gameText, gameTextEn } from '../../game/i18nText';

	import config from '../../game/config';
	import { getSocialTerms } from '../../game/socialTerms';
	import assets from '../../game/assets';
	import { commonText, numberIn, rulesLang } from '../../game/rulesCommon';
	import { gameRulesText } from '../../game/rulesText';
	import { FEATURE_RULES } from '../../game/featureRules';

	type PayRow = { name: string; img: string; label: string; pays: { count: number; value: number }[] };

	const SYMBOL_ASSET: Record<string, keyof typeof assets> = {
		H1: 'hmH1',
		H2: 'hmH2',
		H3: 'hmH3',
		H4: 'hmH4',
		L1: 'hmL1',
		L2: 'hmL2',
		L3: 'hmL3',
		L4: 'hmL4',
		W: 'hmW',
		S: 'hmS',
	};

	// Must match the drawn art (ART_AUDIO_BRIEF.md §2). These were still Hot Miami's
	// names — the art is a briefcase of notes and the label read "Flamingo", the
	// art is a whiskey glass and the label read "Boombox". A paytable that names
	// the symbol beside a picture of a different symbol is the single most
	// checkable thing in the panel, and it does not survive submission.
	//
	// Named from the DELIVERED ART, not from the brief — the two disagreed on
	// H5, where ART_AUDIO_BRIEF.md §2 specified a uniform number patch and the
	// art drew tally marks on a cloth patch. The paytable has to say what the
	// player is looking at.
	//
	// This whole map was still Capo Nostra's on 2026-09-14 — Signet Ring, City
	// Skyline, Briefcase, Whiskey & Cigar, Black Sedan, Vault Door, Tommy Gun —
	// shipped in the built bundle over completely different prison artwork. It is
	// the same failure the reskin skill names as its own example ("a paytable
	// naming a briefcase Flamingo"), and no guard catches it: the labels are
	// valid strings and every asset resolves.
	//
	// "Cash Case" and "Money Case" are both out: design/check_social_words.mjs
	// bans `cash` and `money` in player-facing copy.
	// The names live in game/rulesText.ts, in every language the UI ships (2026-10-13).

	// keep high -> low ordering for readability
	const ORDER = ['W', 'H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'S'];

	// Fallback only if the config is missing; the maths cap is 20,000x.
	const maxWin = config.betModes?.base?.max_win ?? 20000;

	const imgSrc = (name: string) => {
		const key = SYMBOL_ASSET[name];
		const asset = key ? (assets[key] as { src?: string } | undefined) : undefined;
		return asset?.src ?? '';
	};

	// Social play forbids betting terminology in player-facing copy. The words are
	// shared with ModalGameRules through one module rather than re-declared here —
	// this panel and that one describe the same game, and when each kept its own
	// copy the two drifted, which is precisely what certification flagged.
	const T = getSocialTerms();
	// Same tables as ModalGameRules (game/rulesCommon.ts + game/rulesText.ts):
	// the player's language, English built from T for English and social play.
	const lang = rulesLang();
	const C = commonText(lang, T, stateUrlDerived.social());
	const G = gameRulesText(lang, T, stateUrlDerived.social());
	// English keeps exactly the formatting it had (0.4, 20,000).
	const num = (value: number) => (lang === 'en' ? value.toLocaleString() : numberIn(lang, value));
	const payValue = (value: number) => (lang === 'en' ? String(value) : numberIn(lang, value));

	// 12-11（使用者：寫清楚幾連線幾倍）：每列「N 連線 → X×（押注倍數）＋目前押注的金額」，由多到少
	const social = stateUrlDerived.social();
	const kind = (n: number) => (social ? gameTextEn('payKind', { n }) : gameText('payKind', { n }));
	const legend = social ? gameTextEn('payLegend', { base: T.baseBet }) : gameText('payLegend', { base: T.baseBet });
	const atBet = (value: number) => numberToCurrencyString(value * stateBet.betAmount);

	// FREE GAME's spin count, from the one module that states the feature's rules.
	const FREE_SPINS = FEATURE_RULES.freeSpins;

	// Fixed paylines, each an array of row indices (0 = top row). Rendered below
	// as mini boards with the line's cells lit, so a player can see the actual
	// shapes instead of being told a number.
	//
	// Both dimensions come from config. They were hardcoded 5x5 for this 5x4
	// game, so every payline thumbnail drew a permanently dead bottom row.
	const REELS = config.numReels;
	const ROWS = config.numRows?.[0] ?? 6;
	const paylines = Object.entries(config.paylines as Readonly<Record<string, readonly number[]>>)
		.map(([id, cells]) => ({ id: Number(id), cells }))
		.sort((a, b) => a.id - b.id);

	const isLit = (cells: readonly number[], reel: number, row: number) => cells[reel] === row;

	const rows: PayRow[] = ORDER.filter((name) => name in config.symbols).map((name) => {
		const symbol = (config.symbols as Record<string, { paytable?: readonly { readonly [k: string]: number }[] | null }>)[
			name
		];
		const pays = (symbol.paytable ?? []).map((entry) => {
			const [count, value] = Object.entries(entry)[0];
			return { count: Number(count), value: Number(value) };
		});
		return { name, img: imgSrc(name), label: G.symbols[name as keyof typeof G.symbols] ?? name, pays };
	});
</script>

<!-- 12-11 GAME INFO 的獎表兩頁（symbols / lines），由 ModalGameRules 嵌入 -->
  <div class="wp-paytable" dir={C.dir}>
			<p class="wp-note" data-page="symbols">{C.ptNote(Object.keys(config.paylines).length)}</p>

			<p class="wp-legend" data-page="symbols">{legend}</p>

			<div class="wp-grid" data-page="symbols">
				{#each rows as row, i (row.name)}
					<div class="wp-row" class:special={row.name === 'S'} style="animation-delay: {i * 50}ms">
						<div class="wp-symbol">
							{#if row.img}
								<div class="wp-symbol-glow">
									<img src={row.img} alt={row.label} />
								</div>
							{/if}
							<span class="wp-symbol-name">{row.label}</span>
						</div>
						<div class="wp-pays">
							{#if row.name === 'S'}
								<span class="wp-special">{G.scatter(FREE_SPINS)}</span>
							{:else if row.pays.length}
								{#each [...row.pays].sort((a, b) => b.count - a.count) as pay (pay.count)}
									<span class="wp-pay-chip"><b>{kind(pay.count)}</b><em>{payValue(pay.value)}×</em><i>{atBet(pay.value)}</i></span>
								{/each}
							{/if}
						</div>
					</div>
				{/each}
			</div>

			<h3 class="wp-lines-title" data-page="lines">{C.ptLinesTitle(paylines.length)}</h3>
			<p class="wp-note" data-page="lines">{C.ptLinesNote(paylines.length)}</p>

			<div class="wp-lines" data-page="lines">
				{#each paylines as line (line.id)}
					<div class="wp-line">
						<div class="wp-line-grid" style:--reels={REELS}>
							{#each Array(ROWS) as _, row (row)}
								{#each Array(REELS) as _, reel (reel)}
									<span class="wp-cell" class:lit={isLit(line.cells, reel, row)}></span>
								{/each}
							{/each}
						</div>
						<!-- numbered 1–50 for the player; config keys are 0-based -->
						<span class="wp-line-id">{line.id + 1}</span>
					</div>
				{/each}
			</div>

			<p class="wp-note" data-page="symbols">{G.ptFoot(num(maxWin))}</p>
		</div>

<style lang="scss">
	/* ─── entrance animation ─── */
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

	@keyframes rowSlideIn {
		from {
			opacity: 0;
			transform: translateX(-12px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}

	@keyframes shimmer {
		0% { background-position: -200% center; }
		100% { background-position: 200% center; }
	}

	.wp-paytable {
		/* sit above the Popup's full-screen click-to-close layer (z-index 2),
		   otherwise the overlay swallows wheel/touch events and blocks scrolling */
		position: relative;
		z-index: 100;
		display: flex;
		flex-direction: column;
		gap: 0.85rem;
		width: min(36rem, 90vw);
		max-width: 36rem;
		max-height: 80vh;
		overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		overscroll-behavior: contain;
		padding: 1.5rem 1.75rem;
		color: var(--capo-bone);
		text-align: center;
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
			margin: 0 0 0.25rem;
			font-size: 1.75rem;
			font-weight: 800;
			letter-spacing: 0.1em;
			/* Cinzel, same as the Buy Bonus card and the tier titles. The panel
			   headings were the last player-facing text still in the body face. */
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

	.wp-note {
		margin: 0;
		font-size: 0.82rem;
		opacity: 0.7;
		line-height: 1.5;
		letter-spacing: 0.02em;
	}

	.wp-grid {
		display: flex;
		flex-direction: column;
		gap: 0.35rem;
	}

	/* ─── payline diagrams: one mini board per payline, lit cells in reel gold.
	   Count and dimensions are derived from config (REELS/ROWS above), so no
	   number belongs in this comment — it used to say "15 mini 5x5 boards" for
	   a 14-payline 5x4 game. ─── */
	.wp-lines-title {
		margin: 0.5rem 0 0;
		font-size: 1.05rem;
		font-weight: 800;
		letter-spacing: 0.14em;
		color: var(--capo-gold);
	}

	.wp-lines {
		display: grid;
		/* auto-fit keeps the sheet readable from phone to desktop without
		   hard-coding a column count */
		grid-template-columns: repeat(auto-fit, minmax(4.6rem, 1fr));
		gap: 0.55rem;
	}

	.wp-line {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.28rem;
		padding: 0.45rem 0.3rem 0.35rem;
		border: 6px solid transparent;
		border-radius: 0.6rem;
		background: rgba(var(--capo-bone-rgb), 0.04);
		border: 1px solid rgba(var(--capo-bone-rgb), 0.06);
		transition: all 0.25s cubic-bezier(0.22, 1, 0.36, 1);

		&:hover {
			background: rgba(var(--capo-gold-rgb), 0.1);
			border-color: rgba(var(--capo-gold-rgb), 0.24);
		}
	}

	.wp-line-grid {
		display: grid;
		/* one column per reel, from config (this was a fixed 5 on a 6-reel grid) */
		grid-template-columns: repeat(var(--reels), 1fr);
		gap: 2px;
		width: 100%;
		max-width: 4.2rem;
	}

	.wp-cell {
		aspect-ratio: 1;
		border-radius: 2px;
		background: rgba(var(--capo-bone-rgb), 0.07);

		&.lit {
			background: linear-gradient(160deg, var(--capo-gold-light), var(--capo-gold));
			box-shadow: 0 0 6px rgba(var(--capo-gold-rgb), 0.65);
		}
	}

	.wp-line-id {
		font-size: 0.7rem;
		font-weight: 700;
		letter-spacing: 0.06em;
		color: rgba(var(--capo-gold-rgb), 0.85);
	}

	.wp-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		padding: 0.55rem 0.8rem;
		border: 7px solid transparent;
		border-radius: 0.75rem;
		background: rgba(var(--capo-bone-rgb), 0.04);
		border: 1px solid rgba(var(--capo-bone-rgb), 0.06);
		transition: all 0.3s cubic-bezier(0.22, 1, 0.36, 1);
		animation: rowSlideIn 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;

		&:hover {
			background: rgba(var(--capo-gold-rgb), 0.1);
			border-color: rgba(var(--capo-gold-rgb), 0.22);
			box-shadow: 0 0 20px rgba(var(--capo-gold-rgb), 0.14),
			            inset 0 0 20px rgba(var(--capo-gold-rgb), 0.05);
			transform: translateX(4px);
		}
	}

	.wp-symbol {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		min-width: 9.5rem;
	}

	.wp-symbol-glow {
		position: relative;
		width: 3.2rem;
		height: 3.2rem;
		display: flex;
		align-items: center;
		justify-content: center;

		img {
			width: 3rem;
			height: 3rem;
			object-fit: contain;
			transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1),
			            filter 0.3s ease;
			position: relative;
			z-index: 1;
		}

		/* glow ring on hover */
		&::after {
			content: '';
			position: absolute;
			inset: -3px;
			border-radius: 50%;
			background: radial-gradient(circle, rgba(var(--capo-gold-rgb), 0.3) 0%, transparent 70%);
			opacity: 0;
			transition: opacity 0.3s ease;
		}
	}

	.wp-row:hover .wp-symbol-glow {
		img {
			transform: scale(1.12);
			filter: drop-shadow(0 0 8px rgba(var(--capo-gold-light-rgb), 0.6));
		}
		&::after {
			opacity: 1;
		}
	}

	.wp-symbol-name {
		font-size: 0.95rem;
		font-weight: 700;
		letter-spacing: 0.03em;
		color: rgba(var(--capo-bone-rgb), 0.92);
	}

	.wp-pays {
		display: flex;
		gap: 0.5rem;
		flex-wrap: wrap;
		justify-content: flex-end;
		font-size: 0.92rem;
	}

	.wp-pay-chip {
		display: inline-flex;
		align-items: center;
		gap: 0.2rem;
		padding: 0.2rem 0.55rem;
		border-radius: 0.5rem;
		background: rgba(var(--capo-gold-light-rgb), 0.07);
		border: 1px solid rgba(var(--capo-gold-light-rgb), 0.12);
		transition: all 0.25s ease;

		/* Digits, so Orbitron — ART_BRIEF §9.5, "字詞跟美術走，數字跟可讀性走".
		   These chips were inheriting Saira from the panel's body rule, which is
		   the running-text face; a column of pay multipliers is a table of
		   figures and reads better in the number face the bet bar and the frame
		   multipliers already use. Tabular figures so the columns line up. */
		font-family: var(--hm-number-font);
		font-variant-numeric: tabular-nums;

		b {
			color: var(--capo-gold-light);
			font-weight: 800;
		}

		em {
			font-style: normal;
			font-weight: 600;
			background: linear-gradient(135deg, var(--capo-gold-light), var(--capo-gold));
			-webkit-background-clip: text;
			-webkit-text-fill-color: transparent;
			background-clip: text;
		}
	}

	.wp-row:hover .wp-pay-chip {
		background: rgba(var(--capo-gold-light-rgb), 0.12);
		border-color: rgba(var(--capo-gold-light-rgb), 0.2);
		box-shadow: 0 0 8px rgba(var(--capo-gold-light-rgb), 0.12);
	}

	/* The glow here was rgba(255, 122, 217, 0.4) — Hot Miami's hot pink, and the
	   only magenta left anywhere in this game's UI. It sat on the Scatter row,
	   which is one of the two lines a reviewer reads on this panel. Confirmed
	   live before the fix: getComputedStyle reported it on the rendered element,
	   so it was not dead CSS. */
	.wp-special {
		color: var(--capo-gold);
		font-weight: 700;
		text-shadow: 0 0 12px rgba(var(--capo-gold-rgb), 0.4);
	}

	/* ── 12-11 GAME INFO 合併後的獎表：Benthic Bounty 式小卡格。圖章＋名稱在左，右邊是一張
	   「連數 → 金額」小表（數字欄對齊，一列一個連數），寬面板四欄。 ── */
	.wp-paytable .wp-grid {
		display: grid !important;
		grid-template-columns: repeat(auto-fill, minmax(16rem, 1fr));
		gap: 0.6rem !important;
	}
	.wp-paytable .wp-row {
		display: grid !important;
		grid-template-columns: 5rem minmax(0, 1fr);
		align-items: center;
		gap: 0.6rem;
		margin: 0 !important;
		padding: 0.6rem 0.75rem !important;
		&:hover {
			transform: none;
		}
	}
	.wp-paytable .wp-row.special {
		grid-column: 1 / -1;
		grid-template-columns: 5rem minmax(0, 1fr);
	}
	.wp-paytable .wp-symbol {
		min-width: 0;
		flex-direction: column;
		gap: 0.3rem;
		text-align: center;
	}
	.wp-paytable .wp-symbol-name {
		font-size: 0.72rem !important;
		line-height: 1.15 !important;
	}
	.wp-paytable .wp-pays {
		display: grid !important;
		grid-template-columns: auto auto 1fr;
		column-gap: 0.7rem;
		row-gap: 0.15rem;
		align-items: baseline;
		justify-content: stretch;
		font-size: 0.9rem;
	}
	.wp-paytable .wp-pay-chip {
		display: contents !important;
		b {
			font-size: 0.78rem;
			opacity: 0.8;
		}
		em {
			text-align: right;
			font-weight: 800;
			font-size: 0.95rem;
		}
		i {
			text-align: right;
			font-style: normal;
			font-size: 0.78rem;
			opacity: 0.88;
			color: var(--info-text, #fff);
		}
	}
	.wp-paytable .wp-legend {
		margin: 0 0 0.7rem;
		padding: 0.5rem 0.8rem;
		border-left: 3px solid var(--frame, #d6ae55);
		border-radius: 0 0.4rem 0.4rem 0;
		background: rgba(0, 0, 0, 0.25);
		font-size: 0.8rem;
		line-height: 1.45;
	}
	.wp-paytable .wp-row.special .wp-pays {
		display: block !important;
	}
</style>
