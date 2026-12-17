<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal } from 'state-shared';

	import config from '../../game/config';
	import assets from '../../game/assets';
	import { getSocialTerms } from '../../game/socialTerms';
	import NeonInfoShell from './NeonInfoShell.svelte';

	// Social play forbids betting terminology, and this panel is titled with it.
	// Shared with the game rules page so the two cannot describe the same rule in
	// different words. See socialTerms.ts.
	const T = getSocialTerms();

	type PayRow = { name: string; img: string; label: string; pays: { count: number; value: number }[] };

	const SYMBOL_ASSET: Record<string, keyof typeof assets> = {
		H1: 'gbH1',
		H2: 'gbH2',
		H3: 'gbH3',
		H4: 'gbH4',
		L1: 'gbL1',
		L2: 'gbL2',
		L3: 'gbL3',
		L4: 'gbL4',
		L5: 'gbL5',
		W: 'gbW',
		S: 'gbS',
		B: 'gbB',
	};

	const SYMBOL_LABEL: Record<string, string> = {
		H1: 'Neon Boombox',
		H2: 'Racing Helmet',
		H3: 'Neon Spray Can',
		H4: 'High Top Sneaker',
		L1: 'A',
		L2: 'K',
		L3: 'Q',
		L4: 'J',
		L5: '10',
		W: 'Wild',
		S: 'Golden Bananas — Scatter',
		B: 'Neon Bomb',
	};

	// keep high -> low ordering for readability
	const ORDER = ['W', 'H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'L5', 'S', 'B'];

	const maxWin = config.betModes?.base?.max_win ?? 10000;

	const imgSrc = (name: string) => {
		const key = SYMBOL_ASSET[name];
		const asset = key ? (assets[key] as { src?: string } | undefined) : undefined;
		return asset?.src ?? '';
	};

	// This is a WAYS game — config.paylines does not exist. Where gen-1 and gen-2
	// drew fifteen mini boards with one lit cell per reel, the thing worth showing
	// here is how the ways COUNT is arrived at, because that is the number a
	// player cannot work out by looking at the board.
	// Read from config, not typed: the worked examples below draw a mini board,
	// and a hard-coded 5 rows would keep drawing the old 5x5 shape after the
	// board changed — a diagram that quietly disagrees with the game.
	const REELS = config.numReels ?? 5;
	const ROWS = config.numRows?.[0] ?? 4;
	const waysCount = (config.numRows ?? []).reduce((a: number, b: number) => a * b, 1);

	// Two worked examples, drawn as mini boards with the matching cells lit. The
	// second is the same board with one reel blasted, so the two sit side by side
	// and the doubling is visible rather than described.
	//
	// Cells are [reel, row] pairs. Reel 2 in the second example is the blasted one:
	// its two matching symbols each count twice, taking the product from
	// 2x2x2 = 8 to 2x4x2 = 16.
	type Example = {
		title: string;
		lit: [number, number][];
		split: number[];
		sum: string;
		ways: number;
	};
	// Rows 0-3: this board has four. An earlier version of these examples lit
	// row 4, which existed on the 5x5 board they were written for and does not
	// exist here — the cell simply never rendered and the arithmetic in the
	// caption stopped matching the picture.
	const LIT: [number, number][] = [
		[0, 1],
		[0, 3],
		[1, 0],
		[1, 2],
		[2, 1],
		[2, 3],
	];
	// A blasted reel is entirely one symbol, so every row of it counts.
	const LIT_BLASTED: [number, number][] = [
		[0, 1],
		[0, 3],
		[1, 0],
		[1, 2],
		[2, 0],
		[2, 1],
		[2, 2],
		[2, 3],
	];
	// The two examples are the SAME board before and after a detonation, so the
	// blast's effect is a comparison the player can count rather than a claim.
	// Reel 3 filling means all four of its rows now match, which is why the third
	// factor goes from 2 to 4.
	const examples: Example[] = [
		{
			title: 'Three reels, no Neon Bomb',
			lit: LIT,
			split: [],
			sum: '2 × 2 × 2',
			ways: 8,
		},
		{
			title: 'The same board, reel 3 blasted',
			lit: LIT_BLASTED,
			split: [2],
			sum: '2 × 2 × 4',
			ways: 16,
		},
	];

	const isLit = (cells: [number, number][], reel: number, row: number) =>
		cells.some(([r, y]) => r === reel && y === row);

	const rows: PayRow[] = ORDER.filter((name) => name in config.symbols).map((name) => {
		const symbol = (config.symbols as Record<string, { paytable?: { [k: string]: number }[] | null }>)[
			name
		];
		const pays = (symbol.paytable ?? []).map((entry) => {
			const [count, value] = Object.entries(entry)[0];
			return { count: Number(count), value: Number(value) };
		});
		return { name, img: imgSrc(name), label: SYMBOL_LABEL[name] ?? name, pays };
	});

	const chapters = [
		{ id: 'symbols', label: 'Symbols' },
		{ id: 'ways', label: T.ways },
	];
</script>

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<NeonInfoShell title={T.payTableUpper} kicker="GO BANANEON · WHAT THE CLUB HANDS OUT" {chapters}>
			<section class="fi-card" data-chapter="symbols">
				<h3>Symbols</h3>
				<p class="fi-note">
					{T.paysStart} shown as a multiple of {T.totalBet}, per winning way. Wins
					{T.winsDirection} on adjacent reels, in any position &mdash; there are no fixed lines.
				</p>

				<div class="grid">
					{#each rows as row (row.name)}
						<div
							class="row"
							class:wide={row.name === 'W' || row.name === 'S' || row.name === 'B'}
							class:gold={row.name === 'S'}
						>
							{#if row.img}
								<img src={row.img} alt={row.label} />
							{/if}
							<div class="info">
								<span class="name">{row.label}</span>
								<div class="pays">
									{#if row.name === 'S'}
										<span class="special"
											>{T.doesNotPay} &mdash; 3, 4 or 5 Scatters award 8, 10 or 12 Free Spins</span
										>
									{:else if row.name === 'W'}
										<span class="special">Substitutes for every symbol except Scatter and Neon Bomb</span>
									{:else if row.name === 'B'}
										<span class="special">Fills its whole reel with the highest-value symbol on it</span>
									{:else if row.pays.length}
										{#each row.pays as pay (pay.count)}
											<span class="pay"><b>{pay.count}</b><em>{pay.value}&times;</em></span>
										{/each}
									{/if}
								</div>
							</div>
						</div>
					{/each}
				</div>
			</section>

			<section class="fi-card" data-chapter="ways">
				<h3>{waysCount.toLocaleString()} {T.waysUpper}</h3>
				<p>
					<!-- "beginning on reel 1", not "from reel 1": in social play winsDirection
					     already starts with "start from", and the two collided. -->
					A symbol counts wherever it lands. Wins {T.winsDirection}, beginning on reel 1, and the
					number of {T.ways} is the count on each reel <strong>multiplied together</strong>.
				</p>

				<div class="examples">
					{#each examples as ex (ex.title)}
						<figure class="example">
							<div class="board" style="grid-template-columns: repeat({REELS}, 1fr)">
								{#each Array(ROWS) as _, row (row)}
									{#each Array(REELS) as _, reel (reel)}
										<span
											class="cell"
											class:lit={isLit(ex.lit, reel, row)}
											class:split={ex.split.includes(reel)}
										></span>
									{/each}
								{/each}
							</div>
							<figcaption>
								<span class="example-title">{ex.title}</span>
								<span class="example-sum">{ex.sum} = <b>{ex.ways}</b> {T.ways}</span>
							</figcaption>
						</figure>
					{/each}
				</div>

				<p>
					Each <strong>Neon Bomb</strong> chooses the highest-value symbol already on its own reel
					and fills that reel with it, so every row counts. Because {T.ways} multiply across reels,
					a blasted reel can turn a board with no combination at all into a winning one. In Free
					Spins the blast widens, carrying its chosen symbol onto neighbouring reels. Where blasts
					overlap, the higher-value source symbol wins. A blast can cover all five reels.
				</p>
			</section>

			<p class="fi-foot">
				Wild substitutes for all symbols except Scatter and Neon Bomb, and does not {T.pay} as a
				symbol of its own. Only the highest win per symbol is {T.paid}. Max win is capped at
				{maxWin.toLocaleString()}&times;
				{T.totalBet}.
			</p>
		</NeonInfoShell>
	</Popup>
{/if}

<style lang="scss">
	/* The frame, the cards and the shared pieces (.fi-*) are NeonInfoShell's.
	   Only what this page alone draws is here. */

	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(15.5rem, 1fr));
		gap: 0.45rem;
		margin-top: 0.65rem;
	}

	.row {
		display: grid;
		grid-template-columns: 3.2rem 1fr;
		align-items: center;
		gap: 0.55rem;
		min-width: 0;
		padding: 0.5rem 0.55rem;
		border-radius: 8px;
		background: #06070a;
		border: 1px solid #474239;

		img {
			width: 3.2rem;
			height: 3.2rem;
			object-fit: contain;
		}

		/* the Wild opens the list and the two specials close it, on a full row each */
		&.wide {
			grid-column: 1 / -1;
			grid-template-columns: 4.4rem 1fr;
			border-color: #a48747;

			img {
				width: 4.4rem;
				height: 4.4rem;
			}
		}
	}

	.info {
		display: flex;
		flex-direction: column;
		gap: 0.3rem;
		min-width: 0;
	}

	.name {
		font: 400 0.98rem/1.2 var(--gb-display-font);
		letter-spacing: 0.03em;
		color: #f5efe0;
	}

	/* gold is the Scatter's alone in this game */
	.row.gold .name {
		color: #ecc254;
	}

	.pays {
		display: flex;
		flex-wrap: wrap;
		gap: 0.25rem;
	}

	/* count on a magenta tab, what it awards beside it */
	.pay {
		display: inline-flex;
		align-items: stretch;
		border-radius: 6px;
		overflow: hidden;
		border: 1px solid #474239;
		font: 800 0.76rem/1 'Segoe UI', Tahoma, Arial, sans-serif;

		b {
			display: flex;
			align-items: center;
			padding: 0.26rem 0.34rem;
			background: #e23fb8;
			color: #06070a;
			font-weight: 800;
		}

		em {
			display: flex;
			align-items: center;
			padding: 0.26rem 0.38rem;
			background: #2e2f32;
			color: #fff;
			font-style: normal;
			white-space: nowrap;
		}
	}

	.special {
		font-size: 0.84rem;
		line-height: 1.4;
		color: #ece8df;
	}

	/* Two worked ways examples, side by side so the blast's effect is a
	   comparison rather than a claim. */
	.examples {
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem;
		margin: 0.65rem 0;
	}

	.example {
		flex: 1 1 11rem;
		display: flex;
		align-items: center;
		gap: 0.8rem;
		margin: 0;
		padding: 0.6rem 0.7rem;
		border-radius: 8px;
		background: #06070a;
		border: 1px solid #474239;

		figcaption {
			display: flex;
			flex-direction: column;
			gap: 0.2rem;
			min-width: 0;
		}
	}

	/* The grid's columns are the REELS and stay correct at any row count. */
	.board {
		flex: none;
		display: grid;
		gap: 3px;
		width: 5.6rem;
	}

	.cell {
		aspect-ratio: 1;
		border-radius: 3px;
		background: #2e2f32;

		/* A blasted reel's cells: outlined, so the filled reel reads as a
		   property of the reel rather than as a second win. */
		&.split {
			box-shadow: inset 0 0 0 1px #e23fb8;
		}

		&.lit {
			background: #ecc254;
		}
	}

	.example-title {
		font-size: 0.76rem;
		line-height: 1.3;
		color: #b5b5b5;
	}

	.example-sum {
		font-size: 0.9rem;
		font-weight: 700;
		color: #fff;

		b {
			color: #ecc254;
		}
	}
</style>
