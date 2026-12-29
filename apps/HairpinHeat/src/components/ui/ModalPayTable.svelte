<script lang="ts">
	import { Popup } from 'components-shared';
	import '../../game/htmlKit'; // the painted kit's --hh-* urls on :root (12-06)
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import config from '../../game/config';
	import { popupGhost } from './popupGhost';
	import { getSocialTerms } from '../../game/socialTerms';
	import assets from '../../game/assets';
	import { commonText, numberIn, rulesLang } from '../../game/rulesCommon';
	import { gameRulesText } from '../../game/rulesText';
	import { FEATURE_RULES } from '../../game/featureRules';
	import { SYMBOL_CARD } from '../../game/constants';

	type PayRow = { name: string; img: string; card: string; label: string; pays: { count: number; value: number }[] };
	/** review 2026-11-18: the paytable shows each symbol on its board card */
	const cardSrc = (name: string) => {
		const key = SYMBOL_CARD[name] as keyof typeof assets | undefined;
		const asset = key ? (assets[key] as { src?: string } | undefined) : undefined;
		return asset?.src ?? '';
	};

	const SYMBOL_ASSET: Record<string, keyof typeof assets> = {
		H1: 'bbH1', H2: 'bbH2', H3: 'bbH3', H4: 'bbH4', H5: 'bbH5',
		L1: 'bbL1', L2: 'bbL2', L3: 'bbL3', L4: 'bbL4',
		W: 'bbW', CAR: 'hhCarRest', VS: 'bbVS', KILL: 'bbKILL', S: 'bbS',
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
	const ORDER = ['W', 'CAR', 'VS', 'KILL', 'S', 'H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4'];
	// rows that carry a sentence instead of pay chips. 1123E: their names grew to two or three words
	// (Racing Car, WHEEL TO WHEEL, EXTRA LAP, Trophy — Scatter) and were squeezed into a column a word
	// wide ("Trophy / — / Scatter"): the name now stays on one line, and on a narrow screen the
	// sentence goes under the symbol at full width.
	const SPECIAL_ROWS = new Set(['CAR', 'VS', 'KILL', 'S']);

	// the maths cap, from config (never typed: brief 1123E)
	const maxWin = config.betModes.base.max_win;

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

	// FREE GAME's spin count, from the one module that states the feature's rules.
	const FREE_SPINS = FEATURE_RULES.freeSpins;

	// Fixed paylines, each an array of row indices (0 = top row). Rendered below
	// as mini boards with the line's cells lit, so a player can see the actual
	// shapes instead of being told a number.
	//
	// Both dimensions come from config. They were hardcoded 5x5 for this 5x4
	// game, so every payline thumbnail drew a permanently dead bottom row.
	const REELS = config.numReels;
	const ROWS = config.numRows[0];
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
		return { name, img: imgSrc(name), card: cardSrc(name), label: G.symbols[name as keyof typeof G.symbols] ?? name, pays };
	});
</script>

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="wp-paytable" use:popupGhost dir={C.dir}>
			<h2>{C.payTableTitle}</h2>
			<p class="wp-note">{C.ptNote(Object.keys(config.paylines).length)}</p>

			<div class="wp-grid">
				{#each rows as row, i (row.name)}
					<div class="wp-row" class:special={SPECIAL_ROWS.has(row.name)} style="animation-delay: {i * 50}ms">
						<div class="wp-symbol">
							{#if row.img}
								<div class="wp-symbol-glow" style={row.card ? `background-image: url(${row.card})` : ''}>
									<img src={row.img} alt={row.label} />
								</div>
							{/if}
							<span class="wp-symbol-name">{row.label}</span>
						</div>
						<div class="wp-pays">
							{#if row.name === 'S'}
								<span class="wp-special">{G.scatter(FREE_SPINS)}</span>
							{:else if row.name === 'CAR' || row.name === 'VS' || row.name === 'KILL'}
								<span class="wp-special">{G.special[row.name]}</span>
							{:else if row.pays.length}
								{#each row.pays as pay (pay.count)}
									<span class="wp-pay-chip"><b>{pay.count}</b> &times; <em>{payValue(pay.value)}</em></span>
								{/each}
							{/if}
						</div>
					</div>
				{/each}
			</div>

			<h3 class="wp-lines-title">{C.ptLinesTitle(paylines.length)}</h3>
			<p class="wp-note">{C.ptLinesNote(paylines.length)}</p>

			<div class="wp-lines">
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

			<p class="wp-note">{G.ptFoot(num(maxWin))}</p>
		</div>
	</Popup>
{/if}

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
		/* 12-07 phone memory: no backdrop blur and no per-row entrance animation (one more layer per row) */
		border: 1px solid rgba(var(--capo-bone-rgb), 0.06);
		transition: all 0.3s cubic-bezier(0.22, 1, 0.36, 1);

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
		width: 4.6rem;
		height: 3.05rem;
		background-size: 100% 100%;
		background-repeat: no-repeat;
		flex-shrink: 0;
		display: flex;
		align-items: center;
		justify-content: center;

		img {
			width: 2.7rem;
			height: 2.7rem;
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
		text-align: start; /* a wrapped name sat centred, unlike every other row */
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

	/* 2026-11-24 (Claude, 1123E check): a two-word name on a narrow screen
	   (pt "Lata de combustível", 390 px) let the chips shrink first, so 5×3
	   dropped to a second line under 3×0,5 4×1,5. The three chips are one
	   unit now: when name and chips do not fit side by side, the whole group
	   moves under the name, aligned to the end. (Letting the name shrink
	   instead made fi "Polttoainekanisteri" / de "Benzinkanister" run into the
	   chips at 320 px — one word cannot wrap.) */
	.wp-row:not(.special) {
		flex-wrap: wrap;
		row-gap: 0.35rem;
		.wp-pays {
			flex-shrink: 0;
			flex-wrap: nowrap;
			margin-inline-start: auto;
		}
	}

	.wp-row.special {
		.wp-symbol-name {
			white-space: nowrap;
		}
		.wp-pays {
			flex: 1 1 0;
			min-width: 0;
		}
	}

	@media (max-width: 560px) {
		.wp-row.special {
			flex-wrap: wrap;
			.wp-pays {
				flex-basis: 100%;
				justify-content: flex-start;
				text-align: start;
			}
		}
	}

	/* ── 12-06 (third review: Low quality assets): the painted kit ────────────
	   The panel sits in the painted popup frame (hud_1206/popup_frame.png via game/htmlKit.ts), cream paper with ink
	   type and racing-blue accents; every gradient in this panel (title shimmer, lit payline cells, the pay figures,
	   the hover glow, the scrollbar) is a flat colour now. */
	.wp-paytable {
		/* 12-07: the frame's widths count inside the panel's width (content-box put 439 px on a 390 px phone) */
		box-sizing: border-box;
		/* the palette turned for cream paper inside this panel: cream type → ink, gold accents → racing blue */
		--capo-bone: #1c1c22;
		--capo-bone-rgb: 28, 28, 34;
		--capo-gold: #24457d;
		--capo-gold-rgb: 36, 69, 125;
		--capo-gold-light: #24457d;
		--capo-gold-light-rgb: 36, 69, 125;
		--capo-gold-dark: #172e55;
		--capo-gold-dark-rgb: 23, 46, 85;
		color: var(--capo-ink);
		border: solid transparent;
		border-width: var(--hh-frame-w);
		border-image: var(--hh-frame) var(--hh-frame-cut) fill / var(--hh-frame-w) stretch;
		/* 12-07 phone memory (house-rules G10): box-shadow, not filter, on the scrolling panel (a filter paints the whole
		   scroll area into one more layer; the Sumo Monkey rules crashed an iPhone 12) */
		box-shadow: 0 8px 0 rgba(var(--capo-ink-deep-rgb), 0.35);
		scrollbar-width: thin;
		scrollbar-color: var(--capo-wine) rgba(var(--capo-ink-rgb), 0.1);

		&::-webkit-scrollbar-thumb {
			background: var(--capo-wine);
		}

		h2 {
			background: none;
			-webkit-text-fill-color: currentColor;
			color: var(--capo-wine);
			animation: none;
			filter: none;
		}
		padding: 0.4rem 1rem 0.8rem;
	}

	.wp-cell.lit {
		background: var(--capo-wine);
	}

	.wp-symbol-glow::after {
		background: none;
	}

	.wp-row:hover .wp-symbol-glow img {
		filter: none;
	}

	.wp-pay-chip em {
		background: none;
		-webkit-text-fill-color: currentColor;
		color: #d8352a;
	}

	/* 12-07: phones and short windows: the thinner frame (htmlKit KIT_SCALE_S) and less padding */
	@media (max-width: 500px), (max-height: 500px) {
		.wp-paytable {
			border-width: var(--hh-frame-w-s);
			border-image-width: var(--hh-frame-w-s);
			padding: 0.3rem 0.55rem 0.6rem;
		}
	}
</style>
