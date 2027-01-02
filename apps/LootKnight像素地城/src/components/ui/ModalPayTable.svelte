<script lang="ts">
	import Panel from './Panel.svelte';
	import { stateModal, stateUrlDerived } from 'state-shared';

	import config from '../../game/config';
	import { getSocialTerms } from '../../game/socialTerms';
	import assets from '../../game/assets';
	import { commonText, numberIn, rulesLang } from '../../game/rulesCommon';
	import { gameRulesText } from '../../game/rulesText';
	import { FEATURE_RULES } from '../../game/featureRules';
	import { SYMBOL_CARD } from '../../game/constants';
	import PixelAnim from './PixelAnim.svelte';
	import { symbolAct } from '../../game/htmlActs';
	import { onMount } from 'svelte';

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

	// (the names are game/rulesText.ts's, after the drawn art)

	// keep high -> low ordering for readability
	const ORDER = ['W', 'CAR', 'VS', 'KILL', 'S', 'H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4'];
	// rows that carry a sentence instead of pays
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

	/* 12-12 polish: special symbols as feature cards (accent rule + drawn act in a lit well), the pay symbols as a
	   card grid, highest pay first. One symbol plays its drawn act at a time (restraint: an act, then rest). */
	type Anim = Record<string, unknown>;
	const SPECIAL_ANIM: Record<string, Anim> = {
		CAR: { atlas: assets.hhCarDrive.src, fps: 14, flip: true, pauseMs: 900 },
		VS: { ...symbolAct('VS'), pauseMs: 2600, delayMs: 300 },
		KILL: { ...symbolAct('KILL'), pauseMs: 2600, delayMs: 1500 },
		S: { ...symbolAct('S'), pauseMs: 2600, delayMs: 900 },
	};
	const specials = rows.filter((r) => r.name === 'W' || SPECIAL_ROWS.has(r.name));
	const high = rows.filter((r) => r.name.startsWith('H'));
	const low = rows.filter((r) => r.name.startsWith('L'));
	const byPay = (pays: PayRow['pays']) => [...pays].sort((a, b) => b.count - a.count);
	const PLAY_ORDER = [...high, ...low].map((r) => r.name);
	let spot = $state('');
	let hover = $state('');
	onMount(() => {
		let i = 0;
		const id = setInterval(() => {
			spot = PLAY_ORDER[i % PLAY_ORDER.length];
			i += 1;
		}, 1900);
		return () => clearInterval(id);
	});
</script>

{#snippet payCard(row: PayRow)}
	<div class="sym" role="group" aria-label={row.label} onpointerenter={() => (hover = row.name)} onpointerleave={() => (hover = '')}>
		<div class="cell" style:background-image={`url("${row.card}")`}>
			<PixelAnim {...symbolAct(row.name)} active={hover === row.name || (!hover && spot === row.name)} label={row.label} />
		</div>
		<strong>{row.label}</strong>
		<ol>{#each byPay(row.pays) as pay (pay.count)}<li><b>{pay.count}</b><em>{payValue(pay.value)}</em></li>{/each}</ol>
	</div>
{/snippet}

{#if stateModal.modal?.name === 'payTable'}
	<Panel book title={C.payTableTitle} dir={C.dir} onclose={() => (stateModal.modal = null)}>
		<div class="chapter">
			{#each specials as row (row.name)}
				<div class="special">
					<div class="cell" style:background-image={row.card ? `url("${row.card}")` : undefined} class:car={row.name === 'CAR'}>
						{#if row.name === 'CAR'}
							<PixelAnim {...SPECIAL_ANIM.CAR} label={row.label} />
						{:else if SPECIAL_ANIM[row.name]}
							<PixelAnim {...SPECIAL_ANIM[row.name]} label={row.label} />
						{:else}
							<img src={row.img} alt={row.label} />
						{/if}
					</div>
					<div>
						<strong>{row.label}</strong>
						{#if row.name === 'S'}
							<p>{G.scatter(FREE_SPINS)}</p>
						{:else if row.name === 'CAR' || row.name === 'VS' || row.name === 'KILL'}
							<p>{G.special[row.name]}</p>
						{:else if row.pays.length}
							<p>{#each byPay(row.pays) as pay (pay.count)}<b>{pay.count} × {payValue(pay.value)}</b>{/each}</p>
						{/if}
					</div>
				</div>
			{/each}
		</div>
		<div class="chapter syms">
			{#each [...high, ...low] as row (row.name)}{@render payCard(row)}{/each}
		</div>
		<div class="chapter">
			<h3>{C.ptLinesTitle(paylines.length)}</h3>
			<p>{C.ptNote(paylines.length)}</p>
			<p>{C.ptLinesNote(paylines.length)}</p>
			<div class="lines">
				{#each paylines as line (line.id)}
					<div>
						<span class="grid" style:--reels={REELS}>
							{#each Array(ROWS) as _, row (row)}{#each Array(REELS) as _, reel (reel)}<i class:lit={isLit(line.cells, reel, row)}></i>{/each}{/each}
						</span>
						<!-- numbered from 1 for the player; the config counts from 0 -->
						<b>{line.id + 1}</b>
					</div>
				{/each}
			</div>
			<p>{G.ptFoot(num(maxWin))}</p>
		</div>
	</Panel>
{/if}

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	/* ink on the handbook's pages (Panel.svelte): a page for the special symbols, one for the others, one for the lines */
	.chapter { margin-bottom: dots(8); & + .chapter { break-before: column; } }
	p { margin: 0 0 dots(4); }
	strong { display: block; font: 700 max(10px, dots(5)) / 1.25 var(--hm-title-font); color: #9c263d; }
	.cell {
		position: relative;
		flex: none;
		width: dots(64);
		height: dots(42);
		background: center / 100% 100% no-repeat;
		box-shadow: 0 0 0 var(--d) var(--capo-ink-deep);
		image-rendering: pixelated;
		:global(canvas), img { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); width: dots(72); height: auto; image-rendering: pixelated; }
		img { width: dots(42); }
	}
	/* the knight at the size he runs in, his head and shoulders in the window */
	.car { background: var(--lk-cell-high) center / 100% 100%; overflow: hidden; :global(canvas) { width: dots(280); left: dots(-106); top: dots(-46); transform: scaleX(-1) !important; } }
	.special { break-inside: avoid; display: flex; align-items: center; gap: dots(7); padding: dots(2.5) var(--d); & + .special { border-top: var(--d) dotted var(--capo-gold-dark); }
		strong { font-size: max(10px, dots(6.667)); }
		p { margin: 0; }
		b { display: inline-block; margin-inline-end: dots(6); }
	}
	.syms { display: grid; grid-template-columns: repeat(3, dots(64)); justify-content: space-between; gap: dots(3) 0; }
	.sym { break-inside: avoid; text-align: center; strong { margin: dots(2) dots(-3) var(--d); } }
	ol { margin: 0; padding: 0; list-style: none; li { display: flex; justify-content: space-between; padding: dots(1) dots(8); border-top: var(--d) dotted var(--capo-gold-dark); line-height: 1.1; } b::after { content: '×'; } em { font-style: normal; font-weight: 700; } }
	h3 { margin: 0 0 dots(3); padding-bottom: dots(2); border-bottom: var(--d) solid var(--capo-gold-dark); font: 700 max(10px, dots(6.667)) / 1.3 var(--hm-title-font); text-transform: uppercase; color: #9c263d; }
	.lines { display: grid; grid-template-columns: repeat(5, 1fr); gap: dots(5); margin: dots(6) 0; > div { display: flex; flex-direction: column; align-items: center; gap: dots(2); } }
	.grid { display: grid; grid-template-columns: repeat(var(--reels), dots(5)); gap: var(--d); padding: dots(2); background: var(--capo-ink-deep); i { height: dots(4); background: var(--lk-stone); } .lit { background: var(--capo-gold-light); } }
</style>
