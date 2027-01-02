<script lang="ts">
	import { stateModal, stateUi, stateUrlDerived } from 'state-shared';

	import config from '../../game/config';
	import GlassSheet from './GlassSheet.svelte';
	import { getSocialTerms } from '../../game/socialTerms';
	import assets from '../../game/assets';
	import { commonText, numberIn, rulesLang } from '../../game/rulesCommon';
	import { gameRulesText } from '../../game/rulesText';
	import { SYMBOL_CARD, artNameOf } from '../../game/constants';

	type PayRow = { name: string; img: string; card: string; label: string; pays: { count: number; value: number }[] };
	/** review 2026-11-18: the paytable shows each symbol on its board card */
	const cardSrc = (name: string) => {
		const key = SYMBOL_CARD[name] as keyof typeof assets | undefined;
		const asset = key ? (assets[key] as { src?: string } | undefined) : undefined;
		return asset?.src ?? '';
	};

	// the names live in game/rulesText.ts, in every language, and follow the drawn art

	// keep high -> low ordering for readability
	const ORDER = ['W', 'SV', 'Z', 'S', 'H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4'];
	// rows that carry a sentence instead of pay chips: the name on one line, on a narrow screen the sentence under it
	const SPECIAL_ROWS = new Set(['SV', 'Z', 'S']);

	// the maths cap, from config (never typed: brief 1123E)
	const maxWin = config.betModes.base.max_win;

	/** the art a row shows: the picked survivor, one of the zombies, else the symbol itself */
	const artOf = (name: string) => artNameOf({ name } as Parameters<typeof artNameOf>[0]);
	const imgSrc = (name: string) => (assets as unknown as Record<string, { src?: string }>)[`zs${artOf(name)}`]?.src ?? '';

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

	// derived: the picked survivor can change between rounds
	const rows: PayRow[] = $derived(ORDER.filter((name) => name in config.symbols).map((name) => {
		const symbol = (config.symbols as Record<string, { paytable?: readonly { readonly [k: string]: number }[] | null }>)[
			name
		];
		const pays = (symbol.paytable ?? []).map((entry) => {
			const [count, value] = Object.entries(entry)[0];
			return { count: Number(count), value: Number(value) };
		});
		return { name, img: imgSrc(name), card: name === 'W' ? '' : cardSrc(artOf(name)), label: G.symbols[name as keyof typeof G.symbols] ?? name, pays };
	}));
	/** the menu opened this page: back to it */
	const close = () => (stateModal.modal = null);
	const back = () => {
		close();
		stateUi.menuOpen = true;
	};
</script>

{#if stateModal.modal?.name === 'payTable'}
	<GlassSheet title={C.payTableTitle} place="centre" onclose={close} onback={back}>
		<div class="wp-paytable" dir={C.dir}>
			<p class="wp-note">{C.ptNote(Object.keys(config.paylines).length)}</p>

			<div class="wp-grid">
				{#each rows as row (row.name)}
					<div class="wp-row" class:special={row.name === 'W' || SPECIAL_ROWS.has(row.name)}>
						{#if row.img}
							<div class="wp-symbol" style={row.card ? `background-image: url(${row.card})` : ''}>
								<img src={row.img} alt={row.label} />
							</div>
						{/if}
						<span class="wp-symbol-name">{row.label}</span>
						<div class="wp-pays">
							{#if G.special[row.name]}
								<span class="wp-special">{G.special[row.name]}</span>
							{:else if row.pays.length}
								{#each row.pays as pay (pay.count)}
									<span class="wp-pay-chip"><b>{pay.count}</b><em>{payValue(pay.value)}&times;</em></span>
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
	</GlassSheet>
{/if}

<style lang="scss">
	/* the page inside ui/GlassSheet.svelte: its colours are the bar's (--gs-accent, white on glass) */
	.wp-paytable {
		display: flex;
		flex-direction: column;
		gap: 10px;
		font-weight: 600;
	}

	.wp-note {
		margin: 0;
		font-size: 13px;
		line-height: 1.5;
		color: #ffffffb8;
	}

	/* the paying symbols two to a row, the ones with a sentence across both */
	.wp-grid {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 8px;
	}

	.wp-row {
		display: grid;
		grid-template-columns: 96px minmax(0, 1fr);
		grid-template-rows: auto auto;
		column-gap: 14px;
		row-gap: 6px;
		align-content: center;
		padding: 10px 14px 10px 10px;
		border: 1px solid #ffffff2e;
		border-radius: 14px;
		background: #ffffff0a;

		&.special {
			grid-column: 1 / -1;
		}
	}

	.wp-symbol {
		grid-row: 1 / 3;
		align-self: center;
		width: 96px;
		height: 68px;
		display: grid;
		place-items: center;
		background-size: 100% 100%;
		image-rendering: pixelated;
		overflow: hidden;

		img {
			width: 64px;
			height: 64px;
			object-fit: contain;
			image-rendering: pixelated;
		}
	}

	.wp-symbol-name {
		align-self: end;
		font: 800 15px/1.2 var(--gs-font);
	}

	.wp-pays {
		display: flex;
		flex-wrap: wrap;
		gap: 2px 16px;
	}

	/* how many, then what it pays */
	.wp-pay-chip {
		display: inline-flex;
		align-items: baseline;
		gap: 6px;
		font-variant-numeric: tabular-nums;

		b {
			font-size: 13px;
			font-weight: 800;
			color: #ffffff99;
		}

		em {
			font-style: normal;
			font-size: 17px;
			font-weight: 900;
			color: var(--gs-accent);
		}
	}

	.wp-special {
		font-size: 13.5px;
		line-height: 1.4;
		color: #ffffffd9;
	}

	/* one mini board per payline, its cells lit; counts and sizes come from config (REELS / ROWS) */
	.wp-lines-title {
		margin: 8px 0 -4px;
		font: 800 15px/1.25 var(--gs-font);
		letter-spacing: 0.03em;
		color: var(--gs-accent);
	}

	.wp-lines {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(84px, 1fr));
		gap: 8px;
	}

	.wp-line {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 6px;
		padding: 10px 8px 6px;
		border: 1px solid #ffffff2e;
		border-radius: 12px;
		background: #ffffff0a;
	}

	.wp-line-grid {
		display: grid;
		grid-template-columns: repeat(var(--reels), 1fr);
		gap: 2px;
		width: 100%;
		max-width: 76px;
	}

	.wp-cell {
		aspect-ratio: 1;
		border-radius: 2px;
		background: #ffffff24;

		&.lit {
			background: var(--gs-accent);
		}
	}

	.wp-line-id {
		font-size: 12px;
		font-weight: 800;
		color: #ffffffc7;
	}

	@media (max-width: 620px) {
		.wp-grid {
			grid-template-columns: minmax(0, 1fr);
		}
		.wp-lines {
			grid-template-columns: repeat(4, minmax(0, 1fr));
		}
	}
</style>
