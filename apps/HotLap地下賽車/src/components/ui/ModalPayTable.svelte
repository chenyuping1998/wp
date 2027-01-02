<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal } from 'state-shared';

	import config from '../../game/config';
	import assets from '../../game/assets';
	import { getSocialTerms } from '../../game/socialTerms';
	import FangInfoShell from './FangInfoShell.svelte';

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
	};

	const SYMBOL_LABEL: Record<string, string> = {
		H1: 'Street Car',
		H2: 'Turbocharger',
		H3: 'Helmet',
		H4: 'Alloy Wheel',
		L1: 'A',
		L2: 'K',
		L3: 'Q',
		L4: 'J',
		L5: '10',
		W: 'The Driver — Wild',
		S: 'Start Lights — Scatter',
	};

	// keep high -> low ordering for readability
	const ORDER = ['W', 'H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'L5', 'S'];

	const maxWin = 10000;

	const imgSrc = (name: string) => {
		const key = SYMBOL_ASSET[name];
		const asset = key ? (assets[key] as { src?: string } | undefined) : undefined;
		return asset?.src ?? '';
	};

	// 30 fixed paylines, drawn as mini boards with one lit cell per reel.
	const REELS = config.numReels ?? 5;
	const ROWS = config.numRows?.[0] ?? 5;
	const paylines = Object.entries(
		(config as unknown as { paylines?: Record<string, number[]> }).paylines ?? {},
	).map(([id, rowsOnLine]) => ({ id: Number(id), rowsOnLine }));
	const scatterSpins = Object.values(config.scatterSpins ?? { 3: 10, 4: 12, 5: 15 }).join(', ');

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
		{ id: 'lines', label: T.paylines },
	];
</script>

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<FangInfoShell title={T.payTableUpper} kicker="HOT LAP · PIT BOARD" {chapters}>
			<section class="fi-card" data-chapter="symbols">
				<h3>Symbols</h3>
				<p class="fi-note">
					{T.paysStart} shown as a multiple of {T.totalBet}, per winning {T.payline}. Wins
					{T.winsDirection} on adjacent reels along a {T.payline}, starting from reel 1.
				</p>

				<div class="grid">
					{#each rows as row (row.name)}
						<div class="row" class:wide={row.name === 'W' || row.name === 'S'} class:moon={row.name === 'S'}>
							{#if row.img}
								<img src={row.img} alt={row.label} />
							{/if}
							<div class="info">
								<span class="name">{row.label}</span>
								<div class="pays">
									{#if row.name === 'S'}
										<span class="special"
											>{T.doesNotPay} &mdash; 3, 4 or 5 Scatters award {scatterSpins} Free Spins</span
										>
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

			<section class="fi-card" data-chapter="lines">
				<h3>{paylines.length} {T.paylinesUpper}</h3>
				<div class="lines">
					{#each paylines as line (line.id)}
						<figure class="line">
							<div class="line-grid" style="grid-template-columns: repeat({REELS}, 1fr)">
								{#each Array(ROWS) as _, row (row)}
									{#each Array(REELS) as _, reel (reel)}
										<span class="cell" class:lit={line.rowsOnLine[reel] === row}></span>
									{/each}
								{/each}
							</div>
							<figcaption>{line.id}</figcaption>
						</figure>
					{/each}
				</div>
			</section>

			<p class="fi-foot">
				Wild substitutes for all symbols except Scatter; five Wilds on a {T.payline} {T.pay} the
				same as five of the top symbol. Only the highest win per {T.payline} is {T.paid}. Roxy's burn
				trails turn cells Wild, and a reel of 5 Wilds multiplies the {T.payline} wins through it by {(config.burnValues as number[]).join('× or ')}×; Jade's Nitro Bottles
				multiply a {T.payline} win by the total of the Bottles on its winning symbols. Max win is capped at {maxWin.toLocaleString()}&times; {T.totalBet} in every mode.
			</p>
		</FangInfoShell>
	</Popup>
{/if}

<style lang="scss">
	/* The frame, the cards and the shared pieces (.fi-*) are FangInfoShell's.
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
		background: #2a2e35;
		border: 1px solid #3c424b;

		img {
			width: 3.2rem;
			height: 3.2rem;
			object-fit: contain;
		}

		/* the Count and the amulet open and close the list on a full row each */
		&.wide {
			grid-column: 1 / -1;
			grid-template-columns: 4.4rem 1fr;
			border-color: #ff7a1a;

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
		color: #fff4e6;
	}

	/* the moon's gold is spent on the moon only */
	.row.moon .name {
		color: #ffcf4a;
	}

	.pays {
		display: flex;
		flex-wrap: wrap;
		gap: 0.25rem;
	}

	/* count on a wine tab, what it awards beside it */
	.pay {
		display: inline-flex;
		align-items: stretch;
		border-radius: 6px;
		overflow: hidden;
		border: 1px solid #3c424b;
		font: 800 0.76rem/1 'Nunito', 'Segoe UI', Arial, sans-serif;

		b {
			display: flex;
			align-items: center;
			padding: 0.26rem 0.34rem;
			background: #d9480f;
			color: #fff;
			font-weight: 800;
		}

		em {
			display: flex;
			align-items: center;
			padding: 0.26rem 0.38rem;
			background: #3c424b;
			color: #fff;
			font-style: normal;
			white-space: nowrap;
		}
	}

	.special {
		font-size: 0.84rem;
		line-height: 1.4;
		color: #dfe3e7;
	}

	/* ─── line diagrams: one mini board per line, its cells lit in moon silver ─── */
	.lines {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(4.3rem, 1fr));
		gap: 0.45rem;
	}

	.line {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.3rem;
		margin: 0;
		padding: 0.45rem 0.35rem 0.35rem;
		border-radius: 8px;
		background: #2a2e35;
		border: 1px solid #3c424b;

		figcaption {
			font: 800 0.72rem/1 'Nunito', 'Segoe UI', Arial, sans-serif;
			color: #a4abb4;
		}
	}

	.line-grid {
		display: grid;
		gap: 2px;
		width: 100%;
		max-width: 4.2rem;
	}

	.cell {
		aspect-ratio: 1;
		border-radius: 2px;
		background: #3c424b;

		&.lit {
			background: #ff8a26;
			box-shadow: 0 0 5px #ff7a1aaa;
		}
	}
</style>
