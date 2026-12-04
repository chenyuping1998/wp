<script lang="ts">
	/**
	 * Pay table (greybox): each paying symbol's 2 / 3 / 4 / 5 values (config, x bet
	 * and at the current amount; a count that pays nothing is left out), the
	 * scatters, the hosts and guests, and the lines. Names are the art's working
	 * names (the placeholder tiles print them).
	 */
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateBet } from 'state-shared';
	import { numberToCurrencyString, WIN_MAX_FRACTION_DIGITS } from 'utils-shared/amount';
	import { base } from '$app/paths';

	import config from '../../game/config';
	import { copy } from '../../game/copy';
	import { SYMBOL_KEY } from '../../game/constants';
	import { getSocialTerms } from '../../game/socialTerms';
	import type { SymbolName } from '../../game/types';

	const T = getSocialTerms();
	const art = (key: string) => `${base}/assets/yacht/${key}.png`;
	const NAMES: Partial<Record<SymbolName, string>> = {
		H1: copy('symH1'),
		H2: copy('symH2'),
		H3: copy('symH3'),
		H4: copy('symH4'),
		F: copy('symF'),
	};
	const table = config.paytable as Record<string, Record<string, number>>;
	const rows = (['H1', 'H2', 'H3', 'H4', 'F', 'L1', 'L2', 'L3', 'L4', 'L5'] as SymbolName[]).map((name) => ({
		name,
		label: NAMES[name] ?? '',
		pays: [5, 4, 3, 2].map((kind) => ({ kind, value: table[name]?.[String(kind)] ?? 0 })).filter((p) => p.value > 0),
	}));
	const amount = (x: number) => numberToCurrencyString(stateBet.betAmount * x, WIN_MAX_FRACTION_DIGITS);
	const lines = Object.entries(config.paylines as Record<string, number[]>).map(([key, rows]) => ({ n: Number(key) + 1, rows }));
</script>

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<div class="pay">
			<h2>{T.payTableUpper}</h2>
			<div class="grid">
				{#each rows as row (row.name)}
					<div class="sym">
						<img src={art(SYMBOL_KEY[row.name])} alt="" />
						<div>
							<div class="name">{row.label}</div>
							{#each row.pays as p (p.kind)}
								<div class="line"><b>{p.kind}</b> {p.value}&times; <span>{amount(p.value)}</span></div>
							{/each}
						</div>
					</div>
				{/each}
			</div>

			<h3>{copy('specials')}</h3>
			<div class="specials">
				<div class="sp"><img src={art('ypS1')} alt="" /><p>{copy('rule_scatters')}</p></div>
				<div class="sp"><img src={art('ypW')} alt="" /><p>{copy('wildRule')}</p></div>
				<div class="sp"><img src={art('ypF4')} alt="" /><p>{copy('rule_hosts', { min: Math.min(...config.fgMults), max: Math.max(...config.fgMults), bet: T.bet })}</p></div>
				<div class="sp"><img src={art('ypBOOTH')} alt="" /><p>{copy('rule_boothShort', { min: Math.min(...config.bonus.mults), max: Math.max(...config.bonus.mults), bet: T.bet })}</p></div>
			</div>

			<h3>{lines.length} {T.lines}</h3>
			<div class="lines">
				{#each lines as line (line.n)}
					<div class="ln">
						<svg viewBox="0 0 50 30" aria-hidden="true">
							{#each [0, 1, 2] as r (r)}
								{#each [0, 1, 2, 3, 4] as c (c)}
									<rect x={c * 10 + 1} y={r * 10 + 1} width="8" height="8" fill={line.rows[c] === r ? '#1c1a18' : '#d9c5a0'} />
								{/each}
							{/each}
						</svg>
						<span>{line.n}</span>
					</div>
				{/each}
			</div>
		</div>
	</Popup>
{/if}

<style>
	.pay {
		width: min(860px, calc(100vw - 24px));
		max-height: calc(100vh - 24px);
		overflow: auto;
		box-sizing: border-box;
		padding: 16px 20px;
		background: #f2e6c8;
		border: 5px solid #1c1a18;
		border-radius: 14px;
		color: #1c1a18;
		font: 500 14px/1.4 var(--gb-body-font, sans-serif);
	}
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h2) */
	:global(html[data-ui-skin] .pop-up-wrap .pay h2) { margin: 0 0 8px; color: #1c1a18 !important; font: 800 24px var(--gb-display-font, sans-serif) !important; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .pay h3) { margin: 14px 0 6px; color: #623722 !important; font: 800 18px var(--gb-display-font, sans-serif) !important; }
	.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 10px; }
	.sym { display: flex; gap: 10px; align-items: center; padding: 6px; background: #fff; border: 2px solid #c4a775; border-radius: 10px; }
	.sym img { width: 64px; height: 64px; }
	.name { font-weight: 800; }
	.line b { display: inline-block; width: 16px; }
	.line span { color: #623722; font-size: 12px; }
	.specials { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 8px; }
	.sp { display: flex; gap: 10px; align-items: center; }
	.sp img { width: 52px; height: 52px; flex: none; }
	.sp p { margin: 0; }
	.lines { display: grid; grid-template-columns: repeat(auto-fill, minmax(64px, 1fr)); gap: 6px; }
	.ln { display: flex; flex-direction: column; align-items: center; font-size: 11px; }
	.ln svg { width: 56px; height: 34px; }

	/* painted kit (12-03): the timber frame, cream ticket, red pill and option plates (Modals.svelte sets the --tt-* urls) */
	.pay {
		border: 30px solid transparent !important;
		border-image: var(--tt-frame) 99 fill / 30px stretch !important;
		background: none !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		filter: drop-shadow(6px 8px 0 rgba(28, 26, 24, 0.35));
	}
</style>
