<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal } from 'state-shared';

	import config from '../../game/config';
	import assets from '../../game/assets';
	import { getSocialTerms } from '../../game/socialTerms';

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
		P: 'gbP',
	};

	const SYMBOL_LABEL: Record<string, string> = {
		H1: 'Pickle Stack Burger',
		H2: 'Pickle Dog',
		H3: 'Fried Pickles',
		H4: 'Dill Spears',
		L1: 'A',
		L2: 'K',
		L3: 'Q',
		L4: 'J',
		L5: '10',
		W: 'Cook — Wild',
		S: 'Order Bell — Scatter',
		P: 'Pickle Jar',
	};

	// keep high -> low ordering for readability
	const ORDER = ['W', 'P', 'H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'L5', 'S'];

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

	// One worked example, drawn as a mini board with the matching cells lit, so
	// the multiplication is something the player can count.
	type Example = { title: string; lit: [number, number][]; split: number[]; sum: string; ways: number };
	const examples: Example[] = [
		{
			title: 'Three reels',
			lit: [
				[0, 1],
				[0, 3],
				[1, 0],
				[1, 2],
				[2, 1],
				[2, 3],
			],
			split: [],
			sum: '2 × 2 × 2',
			ways: 8,
		},
	];
	const scatterSpins = Object.values(config.scatterSpins ?? {}).join(', ');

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
	// REVIEW 2026-11-18 ("The Game Info could be more polished"): the table was a
	// narrow cream list with 40 px icons, the royals overprinted with a second
	// black letter, and every row the same weight. It is now laid out like the
	// board: specials as feature cards, premiums and royals on the game's own
	// paper symbol cards at a size the art can be seen, pays as big figures.
	const paper = (assets.gbSymbolPaper as { src?: string } | undefined)?.src ?? '';
	const specials = rows.filter((r) => ['W', 'P', 'S'].includes(r.name));
	const premiums = rows.filter((r) => /^H\d$/.test(r.name));
	const royals = rows.filter((r) => /^L\d$/.test(r.name));
	const specialText = (name: string) =>
		name === 'S'
			? `${T.doesNotPay}. 3, 4 or 5 Scatters award ${scatterSpins} Free Spins.`
			: name === 'P'
				? 'Carries a value. Every Cook on the board collects every Jar.'
				: 'Stands in for every symbol except Scatter and Pickle Jar, and collects every Jar. Reels 2 to 5.';
	const specialTag = (name: string) => (name === 'W' ? 'WILD' : name === 'S' ? 'SCATTER' : 'COLLECT');
</script>

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="pt" style:--paper={`url('${paper}')`}>
			<header class="pt-head"><h2>{T.payTableUpper}</h2></header>
			<p class="pt-lede">
				{T.paysStart} shown as a multiple of {T.totalBet}, per winning way. Wins {T.winsDirection} on adjacent reels,
				in any position &mdash; there are no fixed lines.
			</p>

			<div class="pt-sec" role="heading" aria-level="3">Special symbols</div>
			<div class="pt-specials">
				{#each specials as row, i (row.name)}
					<article class="pt-card pt-special" style="animation-delay: {i * 60}ms">
						<div class="pt-art big"><img src={row.img} alt={row.label} /></div>
						<div class="pt-special-body">
							<span class="pt-tag" class:red={row.name !== 'P'}>{specialTag(row.name)}</span>
							<!-- inline like the rules' h3s: the platform skin's popup-heading colour (Modals.svelte, from the dark
							     panels before 12-09) is !important and out-specifies the class rule, which left these names
							     cream on cream paper (found in the 12-21 package shots) -->
							<h4 style="color: #20231d !important">{row.label.replace(/ — .*/, '')}</h4>
							<p>{specialText(row.name)}</p>
						</div>
					</article>
				{/each}
			</div>

			<div class="pt-sec" role="heading" aria-level="3">Premium symbols</div>
			<div class="pt-grid premium">
				{#each premiums as row, i (row.name)}
					<article class="pt-card" style="animation-delay: {180 + i * 50}ms">
						<div class="pt-art"><img src={row.img} alt={row.label} /></div>
						<h4 style="color: #20231d !important">{row.label}</h4>
						<ul class="pt-pays">
							{#each row.pays as pay (pay.count)}
								<li><span class="n">{pay.count}</span><span class="x">&times;</span><span class="v">{pay.value}</span></li>
							{/each}
						</ul>
					</article>
				{/each}
			</div>

			<div class="pt-sec" role="heading" aria-level="3">Royals</div>
			<div class="pt-grid royal">
				{#each royals as row, i (row.name)}
					<article class="pt-card small" style="animation-delay: {380 + i * 40}ms">
						<div class="pt-art"><img src={row.img} alt={row.label} /></div>
						<ul class="pt-pays">
							{#each row.pays as pay (pay.count)}
								<li><span class="n">{pay.count}</span><span class="x">&times;</span><span class="v">{pay.value}</span></li>
							{/each}
						</ul>
					</article>
				{/each}
			</div>

			<div class="pt-sec" role="heading" aria-level="3">{waysCount.toLocaleString()} {T.waysUpper}</div>
			<div class="pt-ways">
				{#each examples as ex (ex.title)}
					<figure class="pt-ways-board">
						<div class="pt-mini">
							{#each Array(ROWS) as _, row (row)}
								{#each Array(REELS) as _, reel (reel)}
									<span class="pt-cell" class:lit={isLit(ex.lit, reel, row)}></span>
								{/each}
							{/each}
						</div>
						<figcaption>{ex.sum} = <b>{ex.ways}</b> {T.ways}</figcaption>
					</figure>
				{/each}
				<p class="pt-note">
					<!-- "beginning on reel 1", not "from reel 1": in social play winsDirection
					     already starts with "start from", and the two collided. -->
					A symbol counts wherever it lands. Wins {T.winsDirection}, beginning on reel 1, and the number of
					{T.ways} is the count on each reel <strong>multiplied together</strong>.
				</p>
			</div>

			<div class="pt-foot">
				<p class="pt-note">
					When a <strong>Cook</strong> and a <strong>Pickle Jar</strong> are on the board together, every Cook
					collects the value of every Jar. In Free Spins the Cook meter adds spins and replaces all 10, then J, then Q
					symbols with Pickle Jars on later spins. Collections stay at ×1.
				</p>
				<p class="pt-note">
					The Cook Wild substitutes for all symbols except Scatter and Pickle Jar, and does not {T.pay} as a symbol
					of its own. Only the highest win per symbol is {T.paid}. Max win is capped at
					{maxWin.toLocaleString()}&times; {T.totalBet}.
				</p>
			</div>
		</div>
	</Popup>
{/if}

<style lang="scss">
	$ink: #20231d;
	$paper: #fff0cf;
	$paper2: #f3e5c6;
	$green: #31572c;
	$pickle: #6a9f35;
	$mustard: #e9b83e;
	$red: #c84a36;
	@keyframes ptIn {
		from { opacity: 0; transform: translateY(14px) scale(0.97); }
		to { opacity: 1; transform: none; }
	}
	@keyframes ptBob {
		0%, 100% { transform: translateY(0) rotate(0deg); }
		50% { transform: translateY(-4px) rotate(-1.5deg); }
	}
	.pt {
		position: relative;
		z-index: 100;
		width: min(66rem, 94vw);
		max-height: 86vh;
		overflow-y: auto;
		overscroll-behavior: contain;
		-webkit-overflow-scrolling: touch;
		box-sizing: border-box;
		padding: 0 clamp(0.8rem, 2.4vw, 2rem) 1.6rem;
		background: $paper;
		border: 4px solid $ink;
		border-radius: 14px;
		box-shadow: 9px 10px 0 rgba(32, 35, 29, 0.85);
		color: $ink;
		text-align: left;
		animation: ptIn 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;
		&::-webkit-scrollbar { width: 8px; }
		&::-webkit-scrollbar-thumb { background: $ink; border-radius: 4px; }
	}
	.pt-head {
		position: sticky;
		top: 0;
		z-index: 3;
		margin: 0 calc(-1 * clamp(0.8rem, 2.4vw, 2rem)) 0.9rem;
		padding: 0.75rem 1rem 0.65rem;
		background: $green;
		border-bottom: 4px solid $ink;
		text-align: center;
		h2 {
			margin: 0;
			color: $paper !important;
			font-size: clamp(1.4rem, 3.2vw, 2.2rem);
			letter-spacing: 0.08em !important;
			text-shadow: 3px 3px 0 $ink, -1px -1px 0 $ink, 1px -1px 0 $ink, -1px 1px 0 $ink;
		}
	}
	.pt-lede, .pt-note {
		margin: 0 0 0.4rem;
		font-size: clamp(0.85rem, 1.5vw, 0.98rem);
		line-height: 1.5;
		color: #3b3a33;
		strong { color: $ink; }
	}
	.pt-lede { text-align: center; }
	.pt-sec {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		margin: 1.3rem 0 0.7rem;
		color: $red;
		font-family: var(--gb-display-font);
		font-size: clamp(1rem, 2vw, 1.3rem);
		letter-spacing: 0.04em;
		&::after { content: ''; flex: 1; height: 3px; background: $ink; border-radius: 2px; opacity: 0.85; }
	}
	.pt-card {
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.45rem;
		padding: 0.8rem 0.7rem 0.75rem;
		background: $paper2;
		border: 3px solid $ink;
		border-radius: 12px;
		box-shadow: 5px 5px 0 rgba(32, 35, 29, 0.8);
		animation: ptIn 0.4s cubic-bezier(0.22, 1, 0.36, 1) both;
		transition: transform 0.18s ease;
		&:hover { transform: translate(-2px, -2px); }
		&:hover .pt-art img { animation: ptBob 0.9s ease-in-out infinite; }
		h4 {
			margin: 0;
			font-size: clamp(0.82rem, 1.5vw, 1rem);
			text-align: center;
			color: $ink !important;
		}
	}
	.pt-art {
		width: clamp(5.5rem, 11vw, 8rem);
		aspect-ratio: 1;
		display: grid;
		place-items: center;
		background: var(--paper) center / 100% 100% no-repeat;
		img { width: 86%; height: 86%; object-fit: contain; filter: drop-shadow(3px 3px 0 rgba(32, 35, 29, 0.35)); }
		&.big { width: clamp(5.5rem, 10vw, 7.5rem); flex: none; }
	}
	.pt-specials {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(min(19rem, 100%), 1fr));
		gap: 0.9rem;
	}
	.pt-special {
		flex-direction: row;
		align-items: center;
		gap: 0.9rem;
		padding: 0.8rem 1rem;
		background: $paper2;
	}
	/* three cards on two columns: the last one takes the whole row instead of leaving a hole beside it */
	.pt-special:last-child:nth-child(odd) { grid-column: 1 / -1; }
	.pt-special-body {
		display: flex;
		flex-direction: column;
		gap: 0.3rem;
		h4 { text-align: left; font-size: clamp(0.95rem, 1.8vw, 1.15rem); }
		p { margin: 0; font-size: clamp(0.82rem, 1.4vw, 0.94rem); line-height: 1.45; color: #3b3a33; }
	}
	.pt-tag {
		align-self: flex-start;
		padding: 0.12rem 0.55rem;
		font-family: var(--gb-display-font);
		font-size: 0.78rem;
		letter-spacing: 0.08em;
		color: $paper;
		background: $green;
		border: 2px solid $ink;
		border-radius: 6px;
		&.red { background: $red; }
	}
	.pt-grid {
		display: grid;
		gap: 0.9rem;
		&.premium { grid-template-columns: repeat(auto-fit, minmax(min(12rem, 100%), 1fr)); }
		&.royal { grid-template-columns: repeat(auto-fit, minmax(min(9.5rem, 100%), 1fr)); }
	}
	.pt-card.small .pt-art { width: clamp(4.6rem, 8.5vw, 6.2rem); }
	.pt-pays {
		list-style: none;
		margin: 0.15rem 0 0;
		padding: 0;
		width: 100%;
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
		li {
			display: flex;
			align-items: baseline;
			justify-content: space-between;
			padding: 0.18rem 0.6rem;
			background: $paper;
			border: 2px solid $ink;
			border-radius: 7px;
			font-family: var(--gb-display-font) !important;
		}
		.n { font-size: 0.95rem; color: $ink; }
		.x { font-size: 0.8rem; color: #6b6656; margin: 0 0.3rem; }
		.v { margin-left: auto; font-family: 'Anton', var(--gb-display-font); font-size: 1.25rem; letter-spacing: 0.02em; color: $red; }
	}
	.pt-ways {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 1rem 1.4rem;
		.pt-note { flex: 1 1 16rem; margin: 0; }
	}
	.pt-ways-board {
		margin: 0;
		padding: 0.7rem;
		background: $paper2;
		border: 3px solid $ink;
		border-radius: 12px;
		box-shadow: 5px 5px 0 rgba(32, 35, 29, 0.8);
		figcaption { margin-top: 0.45rem; text-align: center; font-family: var(--gb-display-font); font-size: 0.9rem; b { color: $red; } }
	}
	.pt-mini {
		display: grid;
		grid-template-columns: repeat(5, 1.9rem);
		gap: 4px;
	}
	.pt-cell {
		aspect-ratio: 1;
		background: #ddd3b8;
		border: 2px solid $ink;
		border-radius: 4px;
		&.lit { background: $mustard; }
	}
	.pt-foot {
		margin-top: 1.2rem;
		padding-top: 0.9rem;
		border-top: 3px dashed rgba(32, 35, 29, 0.55);
	}
</style>
