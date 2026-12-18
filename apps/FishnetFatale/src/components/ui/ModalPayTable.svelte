<script lang="ts">
	import { pearlRules } from '../../game/pearlRules';
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal } from 'state-shared';

	import config from '../../game/config';
	import assets from '../../game/assets';
	import { socialTerms } from '../../game/socialTerms';
	import { cardKey } from '../../game/symbolCards';

	// Social play forbids gambling terminology; the shared map lives in
	// game/socialTerms so this page and the rules page cannot drift apart.
	const T = socialTerms();

	type PayTier = { label: string; value: number };
	type PayRow = { name: string; img: string; card: string; label: string; tiers: PayTier[] };

	const SYMBOL_ASSET: Record<string, keyof typeof assets> = {
		H1: 'mgH1',
		H2: 'mgH2',
		H3: 'mgH3',
		H4: 'mgH4',
		L1: 'mgL1',
		L2: 'mgL2',
		L3: 'mgL3',
		L4: 'mgL4',
		L5: 'mgL5',
		S: 'mgS',
	};

	// Names follow the Fishnet Fatale symbol art (SPEC 5.2, 2026-12-13). If the art changes, these names move with it.
	const SYMBOL_LABEL: Record<string, string> = {
		H1: 'Rhinestone Stiletto',
		H2: 'Diamond Choker',
		H3: 'Crystal Atomizer',
		H4: 'Stage Light',
		L1: 'Spade',
		L2: 'Heart',
		L3: 'Diamond',
		L4: 'Club',
		L5: 'Lucky Horseshoe',
		S: 'Neon Star — Scatter',
	};

	// No W: a wild in a pay-anywhere game joins every symbol's count at once.
	const ORDER = ['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'L5', 'S'];

	const maxWin = config.betModes?.base?.max_win ?? 15000;
	const fs = config.freeSpins;
	const scatterPays = Object.entries(config.scatterPays)
		.map(([count, value]) => ({ count: Number(count), value: Number(value) }))
		.sort((a, b) => a.count - b.count);
	const topScatter = scatterPays[scatterPays.length - 1]?.count ?? 6;

	const imgSrc = (name: string) => {
		const key = SYMBOL_ASSET[name];
		const asset = key ? (assets[key] as { src?: string } | undefined) : undefined;
		return asset?.src ?? '';
	};

	// The math expands the paytable to one entry per exact count, 8 through 36,
	// with long runs of the same value. Consecutive equal values are collapsed
	// back into the bands the paytable was written as, and the last band is shown
	// open-ended.
	const collapseTiers = (pays: { count: number; value: number }[]): PayTier[] => {
		const sorted = [...pays].sort((a, b) => a.count - b.count);
		const tiers: { from: number; to: number; value: number }[] = [];
		for (const pay of sorted) {
			const last = tiers[tiers.length - 1];
			if (last && last.value === pay.value && pay.count === last.to + 1) last.to = pay.count;
			else tiers.push({ from: pay.count, to: pay.count, value: pay.value });
		}
		const top = sorted[sorted.length - 1]?.count ?? 0;
		return tiers.map((tier) => ({
			label:
				tier.from === tier.to
					? `${tier.from}`
					: tier.to >= top
						? `${tier.from}+`
						: `${tier.from}-${tier.to}`,
			value: tier.value,
		}));
	};

	const rows: PayRow[] = ORDER.filter((name) => name in config.symbols).map((name) => {
		const symbol = (config.symbols as unknown as Record<string, { paytable?: { [k: string]: number }[] | null }>)[
			name
		];
		const pays = (symbol.paytable ?? []).map((entry) => {
			const [count, value] = Object.entries(entry)[0];
			return { count: Number(count), value: Number(value) };
		});
		// 12-15 (C7): each symbol on its own painted board card, as on the board (the silver horseshoe and the champagne
		// diamond, bare, all but vanished on the cream row)
		const key = cardKey(name);
		const card = key ? ((assets as Record<string, { src?: string }>)[key]?.src ?? '') : '';
		return { name, img: imgSrc(name), card, label: SYMBOL_LABEL[name] ?? name, tiers: collapseTiers(pays) };
	});

	// Illustrative counts, NOT shapes: each example is a deliberately scattered
	// set at the count that opens a band, because touching makes no difference.
	// the board's own size (12-13 self-check [26]: these were typed 6×6 on the 6×5 board); cells are [reel, row]
	const EXAMPLE_COLS = config.numReels;
	const EXAMPLE_ROWS = config.numRows[0];
	const EXAMPLES: { title: string; cells: [number, number][] }[] = [
		{
			title: '8 anywhere',
			cells: [[0, 1], [1, 4], [2, 0], [2, 3], [3, 2], [4, 1], [5, 3], [5, 0]],
		},
		{
			title: '10 anywhere',
			cells: [[0, 0], [0, 3], [1, 1], [1, 4], [2, 2], [3, 0], [3, 4], [4, 1], [4, 3], [5, 2]],
		},
		{
			title: '12 anywhere',
			cells: [
				[0, 0], [0, 2], [0, 4], [1, 1], [1, 3], [2, 0], [2, 4], [3, 2], [3, 4], [4, 1], [4, 3], [5, 0],
			],
		},
	];
	const inShape = (cells: [number, number][], reel: number, row: number) =>
		cells.some(([r, c]) => r === reel && c === row);
</script>

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="wp-paytable">
			<h2>{T.payTableTitle}</h2>
			<p class="wp-note">
				Values shown as a multiple of the {T.baseBet}. 8 or more of the same symbol anywhere on the
				{config.numReels}-reel, {config.numRows[0]}-row board {T.pay} &mdash; they do not have to touch, and position does not matter.
			</p>

			<div class="wp-grid">
				{#each rows as row, i (row.name)}
					<div class="wp-row" style="animation-delay: {i * 40}ms">
						<div class="wp-symbol">
							{#if row.img}
								<!-- 12-15 (C7): on its board card; the suits a little larger than on the board (55 % of the cell) -->
								<span class="wp-icon" class:carded={!!row.card} style:background-image={row.card ? `url(${row.card})` : undefined}>
									<img src={row.img} alt={row.label} class:low={row.name.startsWith('L')} />
								</span>
							{/if}
							<span class="wp-symbol-name">{row.label}</span>
						</div>
						<div class="wp-pays">
							{#if row.name === 'S'}
								{#each scatterPays as pay (pay.count)}
									<span class="wp-pay-chip"
										><b>{pay.count === topScatter ? `${pay.count}+` : pay.count}</b><i>:</i><em
											>{pay.value}</em
										></span
									>
								{/each}
								<span class="wp-special">
									{fs.trigger}+ anywhere award {fs.spins} Free Spins
								</span>
							{:else if row.tiers.length}
								{#each row.tiers as tier (tier.label)}
									<span class="wp-pay-chip"><b>{tier.label}</b><i>:</i><em>{tier.value}</em></span>
								{/each}
							{:else}
								<!-- design/sync_math_config.mjs rejects unknown symbols; last resort only -->
								<span class="wp-special">Special symbol</span>
							{/if}
						</div>
					</div>
				{/each}
			</div>

			<h3 class="wp-section-title">{T.howSymbolsPay}</h3>
			<p class="wp-note">
				Count the symbol, not its shape. 8 or more of the same symbol anywhere on the board {T.pay};
				the more there are, the higher the band it {T.pays} from.
			</p>

			<div class="wp-examples">
				{#each EXAMPLES as example (example.title)}
					<div class="wp-example">
						<div class="wp-example-grid" style="grid-template-columns:repeat({EXAMPLE_COLS},1fr)">
							{#each Array(EXAMPLE_ROWS) as _unusedRow, row (row)}
								{#each Array(EXAMPLE_COLS) as _unusedReel, reel (reel)}
									<span class="wp-cell" class:lit={inShape(example.cells, reel, row)}></span>
								{/each}
							{/each}
						</div>
						<span class="wp-example-id">{example.title}</span>
					</div>
				{/each}
			</div>

			<h3 class="wp-section-title">HIGH-ROLLER CHIPS</h3>
			<p class="wp-note">
				Winning symbols shatter and are removed, and the symbols above fall to replace them; the chain
				continues until nothing more {T.pays}. High-Roller Chips ({pearlRules.min}&times; to
				{pearlRules.max}&times;) can land anywhere and stay put; any number can be on the board and
				their values add up. When the chain ends, a spin that won is multiplied by the sum of its
				chips. In Free Spins the chips are added to a TOTAL MULTIPLIER that multiplies each winning
				spin that has chips. Neon Star {T.payout}s are never multiplied. Max win is capped at
				{maxWin.toLocaleString('en-US')}&times; the {T.baseBet}.
			</p>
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

	@keyframes rowIn {
		from {
			opacity: 0;
			transform: translateX(-10px);
		}
		to {
			opacity: 1;
			transform: translateX(0);
		}
	}

	/* The show's panel (12-18): painted chrome frame round a navy field, champagne headings. */
	.wp-paytable {
		/* above the Popup's full-screen click-to-close layer (z-index 2), or the
		   overlay swallows wheel and touch events and blocks scrolling */
		position: relative;
		z-index: 100;
		display: flex;
		flex-direction: column;
		gap: 0.85rem;
		/* the painted frame's band takes 52 px of the width: 36rem of text column as before */
		width: min(calc(36rem + 52px), 94vw);
		max-width: calc(36rem + 52px);
		max-height: 84vh;
		overflow-y: auto;
		-webkit-overflow-scrolling: touch;
		overscroll-behavior: contain;
		/* 12-18 (Stone 「info頁風格不太對」): the show's own panel, as Buy Bonus and Settings wear it — the pop-ups' painted
		   window frame (game/htmlKit.ts --fn-panel: chrome band, turquoise sequins, chrome starbursts, a navy field),
		   nine-sliced exactly as Modals.svelte frames the shared cards; cream words, champagne-gold headings, navy
		   cards with a silver edge (the Buy Bonus tickets). It was the template's cream paper with a dark ink outline. */
		box-sizing: border-box;
		padding: 0.9rem 1.25rem 1.1rem;
		background: none;
		border-style: solid;
		border-color: transparent;
		border-width: 28px 26px 29px;
		border-radius: 0;
		border-image: var(--fn-panel) 92 fill / 54px stretch;
		filter: drop-shadow(0 6px 0 rgba(11, 16, 32, 0.45));
		color: #f8f6f2;
		text-align: center;
		animation: slideUp 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;

		&::-webkit-scrollbar {
			width: 6px;
		}
		&::-webkit-scrollbar-thumb {
			background: #8a98b0;
			border-radius: 4px;
		}

		h2 {
			margin: 0 0 0.25rem;
			font-size: 1.75rem;
			letter-spacing: 0.08em;
			color: #e6cf9a;
		}
	}

	.wp-note {
		margin: 0;
		font-size: 0.84rem;
		line-height: 1.5;
		opacity: 0.85;
	}

	.wp-grid {
		display: flex;
		flex-direction: column;
		gap: 0.4rem;
	}

	.wp-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		padding: 0.5rem 0.8rem;
		border-radius: 0.75rem;
		background: #24305e;
		border: 2px solid #8a98b0;
		box-shadow: 0 3px 0 #0b1020;
		animation: rowIn 0.3s cubic-bezier(0.22, 1, 0.36, 1) both;
	}

	.wp-symbol {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		min-width: 10rem;
		text-align: left;

		img {
			width: 3rem;
			height: 3rem;
			object-fit: contain;
		}
		img.low {
			transform: scale(1.2);
		}
		.wp-icon {
			display: inline-flex;
			flex: none;
			border-radius: 0.4rem;
		}
		.wp-icon.carded {
			background-size: 100% 100%;
			box-shadow: 0 1px 2px rgba(14, 21, 48, 0.35);
		}
		/* the board tile's proportions (512 x 462), so neither the card nor the drawing is squeezed */
		.wp-icon.carded img {
			width: 3.32rem;
			height: 3rem;
		}
	}

	.wp-symbol-name {
		font-size: 0.92rem;
		font-weight: 700;
	}

	.wp-pays {
		display: flex;
		gap: 0.45rem;
		flex-wrap: wrap;
		justify-content: flex-end;
		font-size: 0.9rem;
	}

	.wp-pay-chip {
		white-space: nowrap;
		display: inline-flex;
		align-items: center;
		gap: 0.2rem;
		padding: 0.18rem 0.5rem;
		border-radius: 0.5rem;
		background: #1b2546;
		border: 2px solid #8a98b0;

		b {
			font-weight: 800;
			color: #7fd8d3;
		}

		/* count and value must not read as one number split in two */
		i {
			font-style: normal;
			font-weight: 700;
			opacity: 0.5;
			margin: 0 0.1rem;
		}

		em {
			font-style: normal;
			font-weight: 700;
		}
	}

	.wp-special {
		flex-basis: 100%;
		text-align: right;
		font-size: 0.82rem;
		font-weight: 700;
		color: #e6cf9a;
	}

	.wp-section-title {
		margin: 0.5rem 0 0;
		font-size: 1.05rem;
		letter-spacing: 0.1em;
		color: #e6cf9a;
	}

	.wp-examples {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(5rem, 1fr));
		gap: 0.6rem;
	}

	.wp-example {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.3rem;
		padding: 0.45rem 0.35rem 0.35rem;
		border-radius: 0.6rem;
		background: #24305e;
		border: 2px solid #8a98b0;
		box-shadow: 0 3px 0 #0b1020;
	}

	.wp-example-grid {
		display: grid;
		gap: 2px;
		width: 100%;
		max-width: 5rem;
	}

	.wp-cell {
		aspect-ratio: 1;
		border-radius: 2px;
		background: rgba(184, 196, 220, 0.16);

		&.lit {
			background: #1fb5b0;
		}
	}

	.wp-example-id {
		font-size: 0.72rem;
		font-weight: 700;
	}

	/* 12-18: phones — the painted frame's band leaves ~210 px of column at 320 wide: a thinner inner margin, and each
	   row puts its pay chips under the symbol's name instead of squeezing them beside it */
	@media (max-width: 480px) {
		.wp-paytable {
			padding: 0.7rem 0.55rem 0.9rem;
		}
		.wp-row {
			flex-wrap: wrap;
			padding: 0.45rem 0.6rem;
		}
		.wp-symbol {
			min-width: 0;
		}
		.wp-pays {
			flex: 1 1 100%;
			justify-content: flex-start;
		}
		.wp-special {
			text-align: left;
		}
	}
</style>
