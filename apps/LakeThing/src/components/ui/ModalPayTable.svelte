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
	 * One row a symbol, dearest first, and one column a number of reels. Every figure is the maths'
	 * (config.symbols[..].paytable); all symbols share the same four columns, checked below.
	 */
	const lang = rulesLang();
	const C = commonText(lang, getSocialTerms(), stateUrlDerived.social());
	const V = featureTextVars(lang);

	const srcOf = (key: string | null) => (key && (assets as Record<string, { src?: string }>)[key]?.src) || '';
	type Band = { kind: number; pays: number };
	const ORDER = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'L5'] as const;
	const bandsOf = (name: (typeof ORDER)[number]) => config.symbols[name].paytable as readonly Band[];
	const sizeOf = ({ kind }: Band) => `${kind}`;
	const sizes = bandsOf('H1').map(sizeOf);
	const art = (name: string) => ({ img: srcOf(`lk${name}`), card: srcOf(cardKey(name)), label: symbolName(name) });
	const rows = ORDER.map((name) => {
		const bands = bandsOf(name);
		if (bands.map(sizeOf).join() !== sizes.join()) throw new Error(`pay table: ${name} has columns of its own`);
		return { name, ...art(name), pays: bands.map((band) => formatNumberIn(lang, band.pays)) };
	});
	/** what a rule says, line by line */
	const lines = (key: Parameters<typeof say>[0]) => say(key, V).split('\n').map((text) => ({ text, name: '' }));
	/** the scatter pays nothing of its own: which feature so many of them open, and where they land. These pay by rules of their own */
	const SPECIALS = [
		{ ...art('S'), lines: [{ ...lines('rules.hold.body')[0], name: say('rules.hold.title') }, { ...lines('rules.big.body')[0], name: say('rules.big.title') }, ...lines('rules.tumbles.body').slice(2)] },
		{ ...art('B'), lines: lines('rules.bread.body') },
		{ ...art('J'), lines: lines('rules.jam.body') },
	];
</script>

{#snippet picture(item: { img: string; card: string })}
	<span class="cell" style:background-image={item.card ? `url("${item.card}")` : undefined}><img src={item.img} alt="" /></span>
{/snippet}

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="ui-popup-standard-content-wrap lake-book" dir={C.dir}>
			<h2 class="ui-modal-title-wrap">{C.payTableTitle}</h2>
			<div class="lake-pays lake-book-scroll">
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

			{#each SPECIALS as special (special.label)}
				<div class="special">
					{@render picture(special)}
					<div>
						<h3>{special.label}</h3>
						{#each special.lines as line (line.text)}
							<p>{#if line.name}<b>{line.name}</b><br />{/if}{line.text}</p>
						{/each}
					</div>
				</div>
			{/each}
			{#each [...say('rules.ways.body', V).split('\n').slice(1), ...say('rules.max.body', V).split('\n')] as line (line)}
				<p class="note">{line}</p>
			{/each}
			</div>
		</div>
	</Popup>
{/if}

<style lang="scss">
	@use './nine';

	/* on the painted paper card (Modals.svelte .lake-book): ink words, red headings, the number of reels on the kit's dark tile */
	.lake-pays {
		display: flex;
		flex-direction: column;
		gap: 0.7rem;
		color: var(--lake-kit-panel-text);
	}

	/* picture, name, four columns; where the longest name (Sechskantschlüssel) would run into the first figure it stands over them */
	.row {
		display: grid;
		grid-template-columns: 3.2rem minmax(7.2rem, 1.6fr) repeat(4, minmax(0, 1fr));
		align-items: center;
		column-gap: 0.35rem;
		padding: 0.3rem 0.5rem;
		border-radius: 0.5rem;

		&:nth-child(even) {
			background: rgba(var(--lake-ink-rgb), 0.08);
		}

		@media (max-width: 49rem) {
			grid-template-columns: 2.9rem repeat(4, minmax(0, 1fr));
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
	.head {
		/* the figures' column heads stay in sight while the rows pass under them */
		position: sticky;
		top: 0;
		z-index: 1;
		padding-block: 0;
		border-style: solid;
		border-color: transparent;
		border-width: 0.5rem 0;
		@include nine.tile(10px);
		border-radius: 0;

		.corner {
			grid-column: 1 / 3;
		}
		@media (max-width: 49rem) {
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
		@media (max-width: 49rem) {
			width: 2.9rem;
			height: 2.9rem;
		}
	}

	.name {
		font-size: max(0.95rem, var(--lake-least));
		font-weight: 700;
		line-height: 1.2;
		text-align: start;
	}

	/* a column of figures to be compared down the page */
	.size,
	.pays {
		text-align: center;
		white-space: nowrap;
		font-family: var(--lake-number-font);
		font-variant-numeric: tabular-nums;
		font-weight: 700;
		font-size: max(1rem, var(--lake-least));
	}
	.size {
		color: var(--lake-kit-tile-text);
		font-size: max(0.95rem, var(--lake-least));
	}

	.special {
		display: grid;
		grid-template-columns: 3.2rem 1fr;
		gap: 0.35rem 0.75rem;
		padding: 0.6rem 0.5rem;
		border-block: 1px solid rgba(var(--lake-action-rgb), 0.55);

		h3 {
			margin: 0 0 0.2rem;
			font-size: 1rem;
			color: var(--lake-action-deep);
		}
	}

	/* one line between two of them */
	.special + .special {
		margin-top: -0.7rem;
		border-top: none;
	}

	p {
		margin: 0 0 0.25rem;
		text-align: start;
		font-size: max(0.88rem, var(--lake-least));
		line-height: 1.45;
	}
	.note {
		margin: 0;
		color: var(--lake-kit-panel-sub);
	}
</style>
