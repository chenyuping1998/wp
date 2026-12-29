<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import assets from '../../game/assets';
	import { symbolName } from '../../game/betModeMeta';
	import config from '../../game/config';
	import { featureTextVars, formatNumberIn } from '../../game/featureRules';
	import { commonText, rulesLang } from '../../game/rulesCommon';
	import { say } from '../../game/say';
	import { getSocialTerms } from '../../game/socialTerms';
	import { cardKey } from '../../game/symbolCards';

	/**
	 * One row a symbol, dearest first, and one column a cluster size. The sizes and every figure are the maths'
	 * (config.symbols[..].paytable); all symbols share the same seven bands, checked below.
	 */
	const lang = rulesLang();
	const C = commonText(lang, getSocialTerms(), stateUrlDerived.social());
	const V = featureTextVars(lang);

	const srcOf = (key: string | null) => (key && (assets as Record<string, { src?: string }>)[key]?.src) || '';
	type Band = { from: number; to: number | null; pays: number };
	const ORDER = ['H1', 'H2', 'M1', 'M2', 'L1', 'L2'] as const;
	const bandsOf = (name: (typeof ORDER)[number]) => config.symbols[name].paytable as readonly Band[];
	const sizeOf = ({ from, to }: Band) => (to === null ? `${from}+` : from === to ? `${from}` : `${from}\u2013${to}`);
	const sizes = bandsOf('H1').map(sizeOf);
	const art = (name: string) => ({ img: srcOf(`ma${name}`), card: srcOf(cardKey(name)), label: symbolName(name) });
	const rows = ORDER.map((name) => {
		const bands = bandsOf(name);
		if (bands.map(sizeOf).join() !== sizes.join()) throw new Error(`pay table: ${name} has bands of its own`);
		return { name, ...art(name), pays: bands.map((band) => formatNumberIn(lang, band.pays)) };
	});
	const wild = art('W');
</script>

{#snippet picture(item: { img: string; card: string })}
	<span class="cell" style:background-image={item.card ? `url("${item.card}")` : undefined}><img src={item.img} alt="" /></span>
{/snippet}

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="ui-popup-standard-content-wrap marg-book" dir={C.dir}>
			<h2 class="ui-modal-title-wrap">{C.payTableTitle}</h2>
			<div class="marg-pays marg-book-scroll">

			<div role="table" aria-label={C.payTableTitle}>
				<div role="row" class="row head">
					<span role="columnheader" class="corner" aria-label={C.payTableTitle}></span>
					{#each sizes as size (size)}
						<span role="columnheader" class="size" dir="ltr">{size}</span>
					{/each}
				</div>
				{#each rows as row (row.name)}
					<div role="row" class="row">
						{@render picture(row)}
						<span role="rowheader" class="name">{row.label}</span>
						{#each row.pays as pays, i (i)}
							<span role="cell" class="pays">{pays}</span>
						{/each}
					</div>
				{/each}
			</div>
			<p class="note">{say('paytable.note')}</p>

			<div class="wild">
				{@render picture(wild)}
				<div>
					<h3>{wild.label}</h3>
					{#each say('rules.wild.body', V).split('\n') as line (line)}
						<p>{line}</p>
					{/each}
				</div>
			</div>
			{#each [...say('rules.clusters.body', V).split('\n').slice(1), ...say('rules.max.body', V).split('\n')] as line (line)}
				<p class="note">{line}</p>
			{/each}
			</div>
		</div>
	</Popup>
{/if}

<style lang="scss">
	/* on the painted paper card (Modals.svelte .marg-book): ink words, red headings, the band of sizes on the kit's leather tile */
	.marg-pays {
		display: flex;
		flex-direction: column;
		gap: 0.7rem;
		color: var(--marg-kit-panel-text);
	}

	/* picture, name, seven sizes; on a narrow screen the name stands over the figures */
	.row {
		display: grid;
		grid-template-columns: 3.2rem minmax(7.2rem, 1.6fr) repeat(7, minmax(0, 1fr));
		align-items: center;
		column-gap: 0.35rem;
		padding: 0.3rem 0.5rem;
		border-radius: 0.5rem;

		&:nth-child(even) {
			background: rgba(var(--marg-ink-rgb), 0.08);
		}

		@media (max-width: 40rem) {
			grid-template-columns: 2.9rem repeat(7, minmax(0, 1fr));
			column-gap: 0.15rem;
			padding: 0.35rem 0.3rem;

			.cell {
				grid-row: 1 / 3;
			}
			.name {
				grid-column: 2 / -1;
				padding-inline-start: 0.45rem;
			}
		}
	}
	/* the smallest phones: 10-11 and 12-13 stood 1 px apart */
	@media (max-width: 22rem) {
		.row {
			grid-template-columns: 2.5rem repeat(7, minmax(0, 1fr));
			padding-inline: 0;
		}
		.row .cell {
			width: 2.5rem;
			height: 2.5rem;
		}
	}
	.head {
		/* the figures' column heads stay in sight while the rows pass under them */
		position: sticky;
		top: 0;
		z-index: 1;
		padding-block: 0;
		border-style: solid;
		border-color: transparent;
		border-width: 0.5rem 0;
		border-image: var(--marg-kit-tile) 33 fill / 10px stretch;
		border-radius: 0;

		.corner {
			grid-column: 1 / 3;
		}
		@media (max-width: 40rem) {
			.corner {
				grid-column: 1;
			}
		}
	}

	/* the ground a symbol has on the board */
	.cell {
		width: 3.2rem;
		height: 3.2rem;
		background: center / contain no-repeat;

		img {
			display: block;
			width: 100%;
			height: 100%;
			object-fit: contain;
		}
		@media (max-width: 40rem) {
			width: 2.9rem;
			height: 2.9rem;
		}
	}

	.name {
		font-size: max(0.95rem, var(--marg-least));
		font-weight: 700;
		line-height: 1.2;
		text-align: start;
	}

	/* a column of figures to be compared down the page */
	.size,
	.pays {
		text-align: center;
		white-space: nowrap;
		font-family: var(--hm-number-font);
		font-variant-numeric: tabular-nums;
		font-weight: 700;
		font-size: max(1rem, var(--marg-least));
	}
	.size {
		color: var(--marg-kit-tile-text);
		font-size: max(0.95rem, var(--marg-least));
	}

	.wild {
		display: grid;
		grid-template-columns: 3.2rem 1fr;
		gap: 0.35rem 0.75rem;
		padding: 0.6rem 0.5rem;
		border-block: 1px solid rgba(var(--marg-vermilion-rgb), 0.55);

		h3 {
			margin: 0 0 0.2rem;
			font-size: 1rem;
			color: var(--marg-vermilion-deep);
		}
	}

	p {
		margin: 0 0 0.25rem;
		text-align: start;
		font-size: max(0.88rem, var(--marg-least));
		line-height: 1.45;
	}
	.note {
		margin: 0;
		color: var(--marg-kit-panel-sub);
	}
</style>
