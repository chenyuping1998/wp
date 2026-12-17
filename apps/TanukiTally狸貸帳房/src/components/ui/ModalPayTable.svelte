<script lang="ts">
	/**
	 * Pay table, grey interim: each paying symbol's 3 / 4 / 5 values (config, x
	 * bet and at the current amount), the specials, the BONUS values and the
	 * 50 lines. Names are the art's working names (the placeholders print them).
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
	const art = (key: string) => `${base}/assets/tunnel/${key}.png`;
	const NAMES: Partial<Record<SymbolName, string>> = {
		H1: copy('goldLamp'),
		H2: copy('pickaxe'),
		H3: copy('mineCart'),
		H4: copy('goldScales'),
		L1: copy('stone'),
		L2: copy('gear'),
		L3: copy('rope'),
	};
	const table = config.paytable as Record<string, Record<string, number>>;
	const rows = (['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3'] as SymbolName[]).map((name) => ({
		name,
		label: NAMES[name] ?? name,
		pays: [5, 4, 3].map((kind) => ({ kind, value: table[name]?.[String(kind)] ?? 0 })),
	}));
	const amount = (x: number) => numberToCurrencyString(stateBet.betAmount * x, WIN_MAX_FRACTION_DIGITS);
	const lines = Object.entries(config.paylines as Record<string, number[]>).map(([key, rows]) => ({ n: Number(key) + 1, rows }));
	const B = config.bonus;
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
				<div class="sym">
					<img src={art('ttW')} alt="" />
					<div>
						<div class="name">{copy('nuggetWild')}</div>
						<div class="line"><b>5</b> {table.W?.['5']}&times; <span>{amount(table.W?.['5'] ?? 0)}</span></div>
					</div>
				</div>
			</div>

			<h3>{copy('specials')}</h3>
			<div class="specials">
				<div class="sp"><img src={art('ttC')} alt="" /><p>{copy('oreRule', { min: config.coinMults.min, max: config.coinMults.max, bet: T.bet })}</p></div>
				<div class="sp"><img src={art('ttPOT')} alt="" /><p>{copy('sackRule', { reels: config.potReels.map((r) => r + 1).join(', ') })}</p></div>
				<div class="sp"><img src={art('ttS')} alt="" /><p>{copy('dynamiteRule', { count: config.bonusTrigger, near: config.bonusTrigger - 1 })}</p></div>
			</div>
			<h3>{copy('bonusGame')}</h3>
			<div class="specials">
				<div class="sp"><img src={art('ttUpCOINS')} alt="" /><p>{copy('copperRule', { values: B.coinsMults.join(' / ') })}</p></div>
				<div class="sp"><img src={art('ttUpGOLDS')} alt="" /><p>{copy('silverRule', { values: B.goldsMults.join(' / ') })}</p></div>
				<div class="sp"><img src={art('ttUpBULLION')} alt="" /><p>{copy('goldRule', { value: B.bullionMult })}</p></div>
				<div class="sp"><img src={art('ttUpPOT')} alt="" /><p>{copy('bonusSackRule')}</p></div>
				<div class="sp"><img src={art('ttUpKEY')} alt="" /><p>{copy('unlockRule', { min: B.unlockSizes[0], max: B.unlockSizes[B.unlockSizes.length - 1] })}</p></div>
				<div class="sp"><img src={art('ttUpTELLER')} alt="" /><p>{copy('tellerRule')}</p></div>
				<div class="sp"><img src={art('ttVaultOpen')} alt="" /><p>{copy('vaultRule')}</p></div>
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
		/* above the Popup's full-screen click-to-close layer (positioned, z-index 2): without this the wheel and taps land on that layer, so the page never scrolls (12-05) */
		position: relative;
		z-index: 100;
		width: min(860px, calc(100vw - 24px));
		max-height: calc(100vh - 24px);
		overflow: auto;
		box-sizing: border-box;
		padding: 16px 20px;
		background: #1b2a47;
		border: 5px solid #0f1a30;
		border-radius: 14px;
		color: #f4ead2;
		font: 500 14px/1.4 var(--gb-body-font, sans-serif);
	}
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h2) */
	:global(html[data-ui-skin] .pop-up-wrap .pay h2) { margin: 0 0 8px; color: #f4ead2 !important; font: 800 24px var(--gb-display-font, sans-serif) !important; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .pay h3) { margin: 14px 0 6px; color: #e8b64a !important; font: 800 18px var(--gb-display-font, sans-serif) !important; }
	.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 10px; }
	.sym { display: flex; gap: 10px; align-items: center; padding: 6px; background: #24365a; border: 2px solid #3a4f7a; border-radius: 10px; }
	.sym img { width: 64px; height: 64px; }
	.name { font-weight: 800; }
	.line b { display: inline-block; width: 16px; }
	.line span { color: #e8b64a; font-size: 12px; }
	.specials { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 8px; }
	.sp { display: flex; gap: 10px; align-items: center; }
	.sp img { width: 52px; height: 52px; flex: none; }
	.sp p { margin: 0; }
	.lines { display: grid; grid-template-columns: repeat(auto-fill, minmax(64px, 1fr)); gap: 6px; }
	.ln { display: flex; flex-direction: column; align-items: center; font-size: 11px; }
	.ln svg { width: 56px; height: 34px; }

	/* Edo kit (12-05): the bar's own palette (MummyBar) — indigo panel, ochre rim, cream text, vermilion pill buttons, deep-indigo option chips that turn ochre when picked; flat CSS, no Tunnel nine-slice art */
	.pay {
		border: 26px solid #1b2a47 !important;
		border-image: none !important;
		outline: 2px solid rgba(232, 182, 74, 0.45);
		outline-offset: -14px;
		background: #1b2a47 !important;
		border-radius: 18px !important;
		box-shadow: 0 0 0 4px #e8b64a, 0 12px 30px rgba(8, 14, 28, 0.5) !important;
		filter: none;
	}
</style>
