<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import config from '../../game/config';
	import { popupGhost } from './popupGhost';
	import { getSocialTerms } from '../../game/socialTerms';
	import assets from '../../game/assets';
	import { commonText, numberIn, rulesLang } from '../../game/rulesCommon';
	import { gameRulesText } from '../../game/rulesText';
	import { SYMBOL_CARD } from '../../game/constants';

	type PayRow = { name: string; img: string; card: string; label: string; pays: { count: number; value: number }[] };
	/** review 2026-11-18: the paytable shows each symbol on its board card */
	const cardSrc = (name: string) => {
		const key = SYMBOL_CARD[name] as keyof typeof assets | undefined;
		const asset = key ? (assets[key] as { src?: string } | undefined) : undefined;
		return asset?.src ?? '';
	};

	// The names live in game/rulesText.ts, in every language the UI ships (2026-10-13).

	// keep high -> low ordering for readability
	const ORDER = ['W', 'V', 'H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4'];
	const SPECIAL_ROWS = new Set(['V']);

	const maxWin = config.betModes.base.max_win;

	const imgSrc = (name: string) => {
		const key = `ph${name === 'V' ? 'V1' : name}` as keyof typeof assets;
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

	const rows: PayRow[] = ORDER.filter((name) => name in config.symbols).map((name) => {
		const symbol = (config.symbols as Record<string, { paytable?: readonly { readonly [k: string]: number }[] | null }>)[
			name
		];
		const pays = (symbol.paytable ?? []).map((entry) => {
			const [count, value] = Object.entries(entry)[0];
			return { count: Number(count), value: Number(value) };
		});
		return { name, img: imgSrc(name), card: /^[HL]/.test(name) ? cardSrc(name) : '', label: G.symbols[name as keyof typeof G.symbols] ?? name, pays };
	});
</script>

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="wp-paytable" use:popupGhost dir={C.dir}>
			<h2>{C.payTableTitle}</h2>
			<p class="wp-note">{G.ptNote}</p>

			<div class="wp-grid">
				{#each rows as row, i (row.name)}
					<div class="wp-row" class:special={SPECIAL_ROWS.has(row.name)} style="animation-delay: {i * 50}ms">
						<div class="wp-symbol">
							{#if row.img}
								<div class="wp-symbol-glow" class:tile={!row.card} style={row.card ? `background-image: url(${row.card})` : ''}>
									<img src={row.img} alt={row.label} />
								</div>
							{/if}
							<span class="wp-symbol-name">{row.label}</span>
						</div>
						<div class="wp-pays">
							{#if G.special[row.name]}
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
		padding: 0.6rem 0.9rem;
		box-sizing: border-box;
		border: 24px solid transparent;
		border-image: var(--ph-px-frame-panel) 32 fill / 24px stretch;
		image-rendering: pixelated;
		color: var(--ph-ui-bone);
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
		/* square gold scrollbar on an ink track (pixel UI) */
		&::-webkit-scrollbar {
			width: 6px;
		}


		&::-webkit-scrollbar-track {
			background: rgba(var(--ph-ui-bone-rgb), 0.04);
			border-radius: 4px;
		}
		&::-webkit-scrollbar-thumb {
			background: linear-gradient(180deg, var(--ph-ui-gold) 0%, var(--ph-ui-gold-light) 100%);
			border-radius: 4px;
		}

		h2 {
			margin: 0 0 0.25rem;
			text-align: center;
			font-size: 1.75rem;
			font-weight: 700;
			letter-spacing: 0.1em;
			font-family: var(--ph-type-title-font);
			color: var(--ph-ui-gold-light);
			text-shadow: 3px 3px 0 var(--ph-ui-ink-deep);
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

	.wp-lines-title {
		margin: 0.5rem 0 0;
		font-size: 1.05rem;
		font-family: var(--ph-type-title-font);
		font-weight: 700;
		letter-spacing: 0.14em;
		color: var(--ph-ui-gold);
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
		padding: 0.5rem 0.35rem 0.4rem;
		background: var(--ph-ui-ink-deep);
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--ph-px-steel);

		&:hover {
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--ph-ui-gold-dark);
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
		background: var(--ph-px-slate);

		&.lit {
			background: var(--ph-ui-gold);
			box-shadow: inset -2px -2px 0 var(--ph-ui-gold-dark);
		}
	}

	.wp-line-id {
		font-size: 0.7rem;
		font-weight: 700;
		font-family: var(--ph-type-number-font);
		letter-spacing: 0.06em;
		color: var(--ph-ui-gold);
	}

	.wp-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		padding: 0.55rem 0.8rem;
		background: var(--ph-ui-ink-deep);
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--ph-px-steel);
		animation: rowSlideIn 0.3s steps(3) both;

		&:hover {
		box-shadow:
			inset 3px 3px 0 #000,
			inset -3px -3px 0 var(--ph-ui-gold-dark);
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
		height: 3.37rem;
		image-rendering: pixelated;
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
			image-rendering: pixelated;
			transition: transform 0.12s steps(2);
			position: relative;
			z-index: 1;
		}

		/* glow ring on hover */
		&::after {
			content: '';
			position: absolute;
			inset: -3px;
			background: none;
			opacity: 0;
			transition: opacity 0.3s ease;
		}
	}

	/* the special cells are whole 60x44 tiles */
	.wp-symbol-glow.tile img {
		width: 100%;
		height: 100%;
	}

	.wp-row:hover .wp-symbol-glow {
		img {
			transform: translateY(-3px);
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
		font-family: var(--ph-type-title-font);
		letter-spacing: 0.06em;
		color: var(--ph-ui-steel);
	}

	.wp-pays {
		display: flex;
		gap: 0.5rem;
		flex-wrap: wrap;
		justify-content: flex-end;
		font-size: 0.92rem;
	}

	/* each pay is a small stepped stone chip; numbers in the pixel face, tabular */
	.wp-pay-chip {
		display: inline-flex;
		align-items: center;
		gap: 0.25rem;
		padding: 0 0.15rem;
		border: 9px solid transparent;
		border-image: var(--ph-px-btn-steel) 32 fill / 9px stretch;
		image-rendering: pixelated;
		font-family: var(--ph-type-number-font);
		font-variant-numeric: tabular-nums;
		color: var(--ph-ui-steel);

		b {
			color: var(--ph-ui-gold-light);
			font-weight: 700;
		}

		em {
			font-style: normal;
			font-weight: 700;
			color: var(--ph-ui-gold-light);
		}
	}



	.wp-special {
		color: var(--ph-ui-gold);
		font-weight: 700;
		text-shadow: 2px 2px 0 var(--ph-ui-ink-deep);
	}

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
</style>
