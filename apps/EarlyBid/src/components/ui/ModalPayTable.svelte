<script lang="ts">
	import { cardKey } from '../../game/symbolCards';
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import config from '../../game/config';
	import { popupGhost } from './popupGhost';
	import { getSocialTerms } from '../../game/socialTerms';
	import assets from '../../game/assets';
	import { commonText, numberIn, rulesLang } from '../../game/rulesCommon';
	import { symbolName } from '../../game/betModeMeta';
	import { say } from '../../game/say';
	import { featureTextVars, saleTextVars } from '../../game/featureRules';

	type PayRow = { name: string; img: string; card: string; label: string; pays: { count: number; value: number }[] };


	// The symbols' names are in game/rulesText.ts, in every language, and say what the picture shows.

	// keep high -> low ordering for readability
	const ORDER = ['W', 'H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'P', 'S'];

	const maxWin = config.betModes.base.max_win;

	const imgSrc = (name: string) => (assets as Record<string, { src?: string }>)[`sw${name}`]?.src ?? '';

	// Social play forbids betting terminology in player-facing copy. The words are
	// shared with ModalGameRules through one module rather than re-declared here —
	// this panel and that one describe the same game, and when each kept its own
	// copy the two drifted, which is precisely what certification flagged.
	const T = getSocialTerms();
	// Same tables as ModalGameRules (game/rulesCommon.ts + game/rulesText.ts):
	// the player's language, English built from T for English and social play.
	const lang = rulesLang();
	const C = commonText(lang, T, stateUrlDerived.social());
	const V = featureTextVars(lang);
	// English keeps exactly the formatting it had (0.4, 25,000).
	const num = (value: number) => (lang === 'en' ? value.toLocaleString() : numberIn(lang, value));
	const payValue = (value: number) => (lang === 'en' ? String(value) : numberIn(lang, value));

	// FREE GAME's spin count, from the one module that states the feature's rules.

	// Fixed paylines, each an array of row indices (0 = top row). Rendered below
	// as mini boards with the line's cells lit, so a player can see the actual
	// shapes instead of being told a number.
	//
	// Both dimensions come from config. They were hardcoded 5x5 for this 5x4
	// game, so every payline thumbnail drew a permanently dead bottom row.
	const REELS = config.numReels;
	const ROWS = config.numRows?.[0] ?? 4;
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
		// 12-17 (C7): a bare letter or the Scatter on its painted board card, as on the board (game/symbolCards.ts)
		const key = cardKey(name);
		const card = key ? ((assets as Record<string, { src?: string }>)[key]?.src ?? '') : '';
		return { name, img: imgSrc(name), card, label: symbolName(name), pays };
	});
</script>

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="ui-popup-standard-content-wrap swan-book" use:popupGhost dir={C.dir}>
			<h2 class="ui-modal-title-wrap">{C.payTableTitle}</h2>
			<div class="wp-paytable swan-book-scroll">
			<p class="wp-note">{C.ptNote(Object.keys(config.paylines).length)}</p>

			<div class="wp-grid">
				{#each rows as row (row.name)}
					<div class="wp-row" class:told={row.name === 'S' || row.name === 'P'}>
						<div class="wp-symbol">
							{#if row.img}
								<div class="wp-symbol-glow" class:carded={!!row.card} style:background-image={row.card ? `url(${row.card})` : undefined}>
									<img src={row.img} alt={row.label} />
								</div>
							{/if}
							<span class="wp-symbol-name">{row.label}</span>
						</div>
						<div class="wp-pays">
							{#if row.name === 'S'}
								<span class="wp-special">{say('rules.reserve.body', V)}</span>
								<span class="wp-special">{say('rules.glove.body', saleTextVars(lang))}</span>
							{:else if row.name === 'P'}
								<span class="wp-special">{say('rules.paddle.body')}</span>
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

			<p class="wp-note">{say('rules.max.body', { max: num(maxWin) })}</p>
			</div>
		</div>
	</Popup>
{/if}

<style lang="scss">
	/* on the painted paper card (Modals.svelte .swan-book): ink words, red headings, the figures on small green plates */
	.wp-paytable {
		display: flex;
		flex-direction: column;
		gap: 0.7rem;
		color: var(--swan-kit-panel-text);
		text-align: center;
	}

	.wp-note {
		margin: 0;
		font-size: max(0.85rem, var(--swan-least));
		line-height: 1.5;
		color: var(--swan-kit-panel-sub);
	}

	.wp-grid {
		display: flex;
		flex-direction: column;
	}

	.wp-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		padding: 0.4rem 0.5rem;
		border-radius: 0.5rem;

		&:nth-child(odd) {
			background: rgba(var(--swan-ink-rgb), 0.07);
		}
	}

	.wp-symbol {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		min-width: 9.5rem;
	}

	.wp-symbol-glow {
		flex: none;
		width: 3.2rem;
		height: 3.2rem;
		display: flex;
		align-items: center;
		justify-content: center;

		img {
			width: 3rem;
			height: 3rem;
			object-fit: contain;
		}
	}
	/* 12-17: the board card behind a letter / the Scatter, at the board's share (0.94 of the cell) */
	.wp-symbol-glow.carded {
		background-size: 94% 94%;
		background-position: center;
		background-repeat: no-repeat;
	}

	.wp-symbol-name {
		font-size: max(0.95rem, var(--swan-least));
		font-weight: 700;
		line-height: 1.2;
		text-align: start;
	}

	.wp-pays {
		display: flex;
		gap: 0.5rem;
		flex-wrap: wrap;
		justify-content: flex-end;
		font-size: max(0.92rem, var(--swan-least));
	}

	.wp-pay-chip {
		display: inline-flex;
		align-items: center;
		gap: 0.2rem;
		padding: 0.2rem 0.55rem;
		border-radius: 0.5rem;
		background: var(--swan-kit-tile-face);
		color: var(--swan-kit-tile-text);
		white-space: nowrap;
		/* tabular figures, so the columns line up */
		font-family: var(--hm-number-font);
		font-variant-numeric: tabular-nums;

		b {
			font-weight: 700;
		}
		em {
			font-style: normal;
			font-weight: 700;
			color: var(--swan-gold-light);
		}
	}

	/* what it does, in sentences: running text, not a figure */
	.wp-special {
		font-weight: 600;
		line-height: 1.45;
		text-align: start;
	}

	/* on a phone the sentences take the whole width under the symbol, not a sliver beside it */
	@media (max-width: 40rem) {
		.wp-row.told {
			flex-direction: column;
			align-items: stretch;
			gap: 0.4rem;

			.wp-pays {
				justify-content: flex-start;
			}
		}
	}

	/* payline diagrams: one mini board per payline, its cells lit; count and size come from the config */
	.wp-lines-title {
		margin: 0.5rem 0 0;
		font-size: 1.05rem;
		font-weight: 700;
		color: var(--swan-wine-deep);
	}

	.wp-lines {
		display: grid;
		/* auto-fit keeps the sheet readable from phone to desktop without hard-coding a column count */
		grid-template-columns: repeat(auto-fit, minmax(4.6rem, 1fr));
		gap: 0.55rem;
	}

	.wp-line {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.28rem;
		padding: 0.45rem 0.3rem 0.35rem;
		border-radius: 0.5rem;
		background: rgba(var(--swan-ink-rgb), 0.07);
	}

	.wp-line-grid {
		display: grid;
		grid-template-columns: repeat(var(--reels), 1fr);
		gap: 2px;
		width: 100%;
		max-width: 4.2rem;
	}

	.wp-cell {
		aspect-ratio: 1;
		border-radius: 2px;
		background: rgba(var(--swan-ink-rgb), 0.16);

		&.lit {
			background: var(--swan-wine);
		}
	}

	.wp-line-id {
		font-size: max(0.72rem, var(--swan-least));
		font-weight: 700;
	}
</style>
