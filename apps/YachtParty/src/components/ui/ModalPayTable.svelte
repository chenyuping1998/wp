<script lang="ts">
	/**
	 * Pay table (greybox): each paying symbol's 2 / 3 / 4 / 5 values (config, x bet
	 * and at the current amount; a count that pays nothing is left out), the
	 * scatters, the hosts and guests, and the lines. Names are the art's working
	 * names (the placeholder tiles print them).
	 * 12-10 (self-check A5, Engine [24]): every reply-card value is listed, per tier, for the FREE GAME (config.fgTiers)
	 * and the BONUS (config.bonus.tiers), each tier with the art the reels draw for it (the guest tile, guestKey, and the
	 * reply card she holds, replyKey) and each value at the current amount; the note says where the value shows on the
	 * symbol (the plaque under the guest). Read from config, nothing typed.
	 */
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateBet, stateUrlDerived } from 'state-shared';
	import { numberToCurrencyString, WIN_MAX_FRACTION_DIGITS } from 'utils-shared/amount';
	import { base } from '$app/paths';

	import config from '../../game/config';
	import { copy } from '../../game/copy';
	import { SYMBOL_KEY, guestKey, replyKey } from '../../game/constants';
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
	/** the reply cards' values per tier: FREE GAME and BONUS (the same four looks, different values) */
	const tierSets = [
		{ key: 'fg', title: copy('freeGameTag'), bonus: false, tiers: config.fgTiers as number[][] },
		{ key: 'bonus', title: copy('bonusTag'), bonus: true, tiers: config.bonus.tiers as number[][] },
	];
</script>

{#if stateModal.modal?.name === 'payTable'}
	<Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
		<!-- 12-10: the page's language and direction, as the rules page (Arabic reads right to left) -->
		<div class="pay" lang={stateUrlDerived.lang()} dir={stateUrlDerived.lang() === 'ar' ? 'rtl' : 'ltr'}>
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

			<h3>{copy('pt_replyTitle')}</h3>
			<p class="note">{copy('pt_replyWhere', { bet: T.bet })}</p>
			<div class="tiersets">
				{#each tierSets as set (set.key)}
					<div class="tierset">
						<div class="settitle">{set.title}</div>
						{#each set.tiers as tier, i (i)}
							<div class="tier">
								<img class="guest" src={art(guestKey(tier[0], set.bonus))} alt="" />
								<img class="reply" src={art(replyKey(tier[0], set.bonus))} alt="" />
								<div class="vals">
									{#each tier as m (m)}<span class="val"><b>{m}&times;</b> <small>{amount(m)}</small></span>{/each}
								</div>
							</div>
						{/each}
						{#if set.bonus}<p class="note small">{copy('pt_towerNote')}</p>{/if}
					</div>
				{/each}
			</div>

			<h3>{lines.length} {T.lines}</h3>
			<div class="lines">
				{#each lines as line (line.n)}
					<div class="ln">
						<svg viewBox="0 0 50 30" aria-hidden="true">
							{#each [0, 1, 2] as r (r)}
								{#each [0, 1, 2, 3, 4] as c (c)}
									<rect x={c * 10 + 1} y={r * 10 + 1} width="8" height="8" fill={line.rows[c] === r ? '#1d2f4f' : '#f2dcb0'} />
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
		background: #fbf8f0;
		border: 5px solid #1d2f4f;
		border-radius: 14px;
		color: #1d2f4f;
		font: 500 14px/1.4 var(--gb-body-font, sans-serif);
	}
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h2) */
	:global(html[data-ui-skin] .pop-up-wrap .pay h2) { margin: 0 0 8px; color: #1d2f4f !important; font: 800 24px var(--gb-display-font, sans-serif) !important; }
	/* 12-10: a one-word title ran out of the panel at 320 px wide (de GEWINNTABELLE, 222 px in a 191 px column; v10 too):
	   a step smaller under 400 px, and a word that still cannot fit breaks rather than scroll the page sideways */
	:global(html[data-ui-skin] .pop-up-wrap .pay h2) { overflow-wrap: anywhere; }
	@media (max-width: 400px) { :global(html[data-ui-skin] .pop-up-wrap .pay h2) { font-size: 20px !important; } }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .pay h3) { margin: 14px 0 6px; color: #1f8a8c !important; font: 800 18px var(--gb-display-font, sans-serif) !important; }
	/* 12-10: every grid column is capped at the panel's own width (min(100%, ...)): at 320 px wide the text column is
	   about 191 px, and the 240 px specials column ran 29 px past it, so the panel scrolled sideways */
	.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 190px), 1fr)); gap: 10px; }
	/* 12-13 (v12 rejected, Low quality assets; Tunnel 12-11): the kit's painted ticket, nine-sliced (was a white CSS card) */
	.sym { display: flex; gap: 10px; align-items: center; padding: 2px 4px; background: none; border: 12px solid transparent; border-image: var(--tt-ticket) 72 73 fill / 12px stretch; border-radius: 0; }
	.sym img { width: 64px; height: 64px; }
	.name { font-weight: 800; }
	.line b { display: inline-block; width: 16px; }
	.line span { color: #1f8a8c; font-size: 12px; }
	.specials { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 240px), 1fr)); gap: 8px; }
	.sp { display: flex; gap: 10px; align-items: center; }
	.sp img { width: 52px; height: 52px; flex: none; }
	.sp p { margin: 0; }
	.note { margin: 0 0 8px; }
	.note.small { margin: 6px 0 0; font-size: 12px; color: #2b4268; }
	/* the two tier lists side by side, one under the other when narrow (column capped at the panel's width, as above) */
	.tiersets { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap: 10px; }
	.tierset { padding: 4px 6px; background: none; border: 14px solid transparent; border-image: var(--tt-ticket) 72 73 fill / 14px stretch; border-radius: 0; min-width: 0; }
	.settitle { margin-bottom: 4px; font: 800 15px var(--gb-display-font, sans-serif); letter-spacing: 1px; color: #1f8a8c; }
	.tier { display: flex; align-items: center; gap: 8px; padding: 4px 0; border-top: 1px solid #f2dcb0; }
	.settitle + .tier { border-top: none; }
	.tier .guest { width: 52px; height: 52px; flex: none; }
	/* the reply card's own art, unframed: the class is not `card`, which Modals.svelte skins as a ticket in every popup */
	.tier .reply { width: 40px; height: 40px; flex: none; object-fit: contain; }
	/* the values take the tier's free width (flex 1): left to their content size, the widest amount ($5,000.00) ran 5 px
	   past the panel at 320 px wide (de); under 400 px the tier art steps down so a multiple and its amount share a line */
	.vals { flex: 1 1 0; display: flex; flex-wrap: wrap; gap: 2px 12px; min-width: 0; }
	@media (max-width: 400px) { .tier { gap: 6px; } .tier .guest { width: 44px; height: 44px; } .tier .reply { width: 34px; height: 34px; } }
	/* a multiple and its amount stay whole; a long amount (a big stake, MX$) drops under its multiple instead of
	   running out of the panel */
	.val b, .val small { white-space: nowrap; }
	.val small { color: #1f8a8c; font-size: 12px; }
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
