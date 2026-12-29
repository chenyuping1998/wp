<script lang="ts">
 import { fitTitle } from './fitTitle';
 import { Popup } from 'components-shared';
 import { zIndex } from 'constants-shared/zIndex';
 import { stateModal, LEGAL_NOTICE, stateUrlDerived } from 'state-shared';
 import { base } from '$app/paths';
 import config from '../../game/config';
 import { getSocialTerms, MODE_NAMES } from '../../game/socialTerms';
 import { copy } from '../../game/copy';
 import { MODE_TEXT } from '../../game/betModeMeta';

 const T = getSocialTerms();
 const art = (key: string) => `${base}/assets/tunnel/${key}.webp`;
 const B = config.bonus;
 const pct = (v: number) => `${(v * 100).toFixed(2)}%`;
 const cap = config.maxWin.toLocaleString('en-US');
 const sections = [
  { title: copy('howToPlay'), body: copy('intro', { reels: config.numReels, rows: config.numRows[0], lines: Object.keys(config.paylines).length, rtp: pct(config.betModes.base.rtp) }), icon: '' },
  { title: copy('ores'), body: copy('oreRule', { min: config.coinMults.min, max: config.coinMults.max, bet: T.bet }), icon: 'ico/ttC' },
  { title: copy('sackWild'), body: copy('sackRule', { reels: config.potReels.map((r) => r + 1).join(', ') }), icon: 'ico/ttPOT' },
  { title: 'WILD', body: copy('wildRule', { value: config.paytable.W['5'], bet: T.bet }), icon: 'ico/ttW' },
  { title: copy('dynamiteBonus'), body: copy('dynamiteRule', { count: config.bonusTrigger, near: config.bonusTrigger - 1 }), icon: 'ico/ttS' },
 ];
 const bonusRows = [
  ['ttUpCOINS', copy('copperRule', { values: B.coinsMults.join(', ') })],
  ['ttUpGOLDS', copy('silverRule', { values: B.goldsMults.join(', ') })],
  ['ttUpBULLION', copy('goldRule', { value: B.bullionMult })],
  ['ttUpPOT', copy('bonusSackRule')],
  ['ttUpKEY', copy('unlockRule', { min: B.unlockSizes[0], max: B.unlockSizes[B.unlockSizes.length - 1] })],
  ['ttUpTELLER', copy('tellerRule')],
 ];
 const controls: { icon: string; name: string; text: string; chip?: string }[] = [
  { icon: 'ico/ttS', name: T.buyBonusName, text: copy('controlBuy', { cost: T.cost }) },
  { icon: 'ttIconMenu', name: copy('menu'), text: copy('controlMenu') },
  { icon: 'ttIconInfo', name: copy('info'), text: copy('controlInfo') },
  { icon: 'ttIconPayTable', name: T.payTableUpper, text: copy('controlTable') },
  { icon: 'ttIconSettings', name: copy('settings'), text: copy('controlSettings') },
  { icon: 'ttIconSpin', name: copy('spin'), text: copy('controlSpin', { bet: T.bet }) },
  { icon: 'ttIconAutoSpin', name: copy('autoSpin'), text: copy('controlAuto') },
  { icon: 'ttIconTurbo', name: copy('turbo'), text: copy('controlTurbo') },
  { icon: 'ttIconIncrease', name: copy('upDown'), text: copy('controlStake', { bet: T.bet }) },
  // 12-07 self-check [235] ("every control the player can press is explained"): the BET plate opens the amount list
  { icon: '', chip: T.bet.toUpperCase(), name: T.bet.toUpperCase(), text: copy('controlBetBox', { bet: T.bet }) },
 ];
 const modeRows = [[copy('baseGame'), 'base'], [MODE_NAMES.BUY_COIN, 'buy_coin'], [MODE_NAMES.BONUS, 'bonus'], [MODE_NAMES.BONUS_PLUS, 'bonus_plus']] as const;
</script>

{#if stateModal.modal?.name === 'gameRules'}
 <Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
  <div class="rules" dir={stateUrlDerived.lang() === 'ar' ? 'rtl' : 'ltr'}>
   <header><h2 use:fitTitle={copy('gameRules')}>TUNNEL TELLER — {copy('gameRules')}</h2></header>
   {#each sections as section (section.title)}
    <section><h3>{section.title}</h3><p class:with-art={!!section.icon}>
     {#if section.icon}<img src={art(section.icon)} alt="" />{/if}
     <span>{section.body}</span>
    </p></section>
   {/each}
   <section>
    <h3>{copy('bonusGame')}</h3>
    <p>{copy('bonusOverview', { cols: B.reels, rows: B.rows, open: B.openRows, respins: B.respins })}</p>
    <p>{copy('upperRow')}</p>
    <ul>{#each bonusRows as row (row[0])}<li><img src={art(row[0])} alt="" /><span>{row[1]}</span></li>{/each}</ul>
    <p>{copy('vaultRule')}</p><p>{copy('bonusTotalRule', { bet: T.bet })}</p>
   </section>
   <section><h3>{T.buyBonusName}</h3>
    <p><b>{MODE_NAMES.BUY_COIN}:</b> {MODE_TEXT.BUY_COIN()}</p>
    <p><b>{MODE_NAMES.BONUS}:</b> {MODE_TEXT.BONUS()}</p>
    <p><b>{MODE_NAMES.BONUS_PLUS}:</b> {MODE_TEXT.BONUS_PLUS()}</p>
   </section>
   <section><h3>{copy('rtpHeading')}</h3><p>{copy('rtpRule')}</p>
    <table class="rtp"><thead><tr><th>{copy('mode')}</th><th>RTP</th><th>{copy('maxWinHeading')}</th></tr></thead><tbody>
     {#each modeRows as [name, key] (key)}<tr><td>{name}</td><td data-label="RTP">{pct(config.betModes[key].rtp)}</td><td data-label={copy('maxWinHeading')}>{config.betModes[key].max_win.toLocaleString('en-US')}×</td></tr>{/each}
    </tbody></table>
   </section>
   <section><h3>{copy('maxWinHeading')}</h3><p>{copy('maximumRule', { cap, bet: T.bet })}</p></section>
   <section><h3>{copy('controls')}</h3><dl>{#each controls as c (c.name)}<div class="control"><dt>{#if c.chip}<span class="chip">{c.chip}</span>{:else}<img src={art(c.icon)} alt="" />{/if}{c.name}</dt><dd>{c.text}</dd></div>{/each}</dl></section>
   <p class="foot">{LEGAL_NOTICE}</p>
  </div>
 </Popup>
{/if}

<style>
	.rules {
		width: min(860px, calc(100vw - 24px));
		max-height: calc(100vh - 24px);
		overflow: auto;
		box-sizing: border-box;
		padding: 18px 22px;
		background: #f2e6c8;
		border: 5px solid #1c1a18;
		border-radius: 14px;
		color: #1c1a18;
		font: 500 14px/1.5 var(--gb-body-font, sans-serif);
	}
	/* .rules h2 beats the shared platform skin's pale heading colour (Modals.svelte) */
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h2) */
	:global(html[data-ui-skin] .pop-up-wrap .rules h2) { margin: 0 0 8px; color: #1c1a18 !important; font: 800 24px var(--gb-title-font, var(--gb-display-font, sans-serif)) !important; letter-spacing: 1px; text-wrap: balance; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .rules h3) { margin: 14px 0 4px; color: #623722 !important; font: 800 18px var(--gb-display-font, sans-serif) !important; }
	section { padding: 4px 0 8px; border-bottom: 2px solid #d9c5a0; }
	.with-art { display: flex; gap: 12px; align-items: flex-start; }
	.with-art img, li img { width: 48px; height: 48px; flex: none; margin-right: 8px; vertical-align: middle; }
	ul { margin: 4px 0; padding-left: 0; list-style: none; }
	li { display: flex; align-items: center; margin: 4px 0; }
	ul.plain li { display: list-item; margin-left: 18px; list-style: disc; }
	/* 12-08 (ported from Starboard Sweetheart's package-QA fix): at 320 px the panel's text column is 192 px and the
	   table ran 193-254 px wide in 10 of 16 languages (de / fi / id / pl / ru scrolled the panel sideways 5-40 px).
	   The table now keeps to its panel: fixed columns, long words break, and under 480 px each mode is a block of its
	   own with its figures labelled beside them. A figure never breaks; its label wraps instead. */
	table { width: 100%; max-width: 100%; margin-top: 8px; border-collapse: collapse; table-layout: fixed; }
	th, td { padding: 4px 6px; border: 1px solid #c4a775; text-align: start; overflow-wrap: anywhere; hyphens: auto; }
	.rtp th:first-child { width: 46%; }
	.rtp td[data-label] { white-space: nowrap; overflow-wrap: normal; }
	@media (max-width: 480px) {
		.rtp thead { display: none; }
		.rtp, .rtp tbody, .rtp tr, .rtp td { display: block; width: auto; }
		.rtp tr { margin-bottom: 6px; border: 1px solid #c4a775; }
		.rtp td { border: none; padding: 3px 8px; }
		.rtp td:first-child { background: #d9c5a0; font-weight: 800; }
		.rtp td[data-label] { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
		.rtp td[data-label]::before { content: attr(data-label); font-weight: 700; flex: 1 1 auto; min-width: 0; white-space: normal; overflow-wrap: anywhere; }
	}
	th { background: #d9c5a0; }
	dl { margin: 0; }
	.control { display: grid; grid-template-columns: 180px 1fr; gap: 8px; padding: 4px 0; }
	dt { display: flex; align-items: center; gap: 8px; font-weight: 800; }
	dt img { width: 34px; height: 34px; background: #b3402d; border-radius: 50%; }
	/* the BET plate as the bar draws it: dark plate, mustard caption */
	.chip { display: inline-flex; align-items: center; justify-content: center; min-width: 34px; height: 26px; padding: 0 6px; border-radius: 4px; background: #3b2a1e; color: #d9a23a; font-size: 12px; font-weight: 800; letter-spacing: 0.04em; }
	dd { margin: 0; }
	.foot { margin-top: 10px; color: #623722; font-size: 12px; }
	@media (max-width: 560px) { .control { grid-template-columns: 1fr; } .with-art img, li img { width: 36px; height: 36px; } }

	/* painted kit (12-03): the timber frame, cream ticket, red pill and option plates (Modals.svelte sets the --tt-* urls) */
	.rules {
		border: 30px solid transparent !important;
		border-image: var(--tt-frame) 99 fill / 30px stretch !important;
		background: none !important;
		border-radius: 0 !important;
		box-shadow: none !important;
		filter: drop-shadow(6px 8px 0 rgba(28, 26, 24, 0.35));
	}
	/* 12-11: on a phone the close button sits inside the panel's top-right corner (Modals.svelte) - keep the heading
	   clear of it (the rules title's dash touched the × plate on iPhone) */
	@media (orientation: portrait) and (max-width: 700px) { h2 { padding-right: 40px; box-sizing: border-box; } }
	/* 12-11: a 320-wide phone keeps a long one-word title (GEWINNTABELLE) clear of the close button */
	@media (orientation: portrait) and (max-width: 360px) { :global(html[data-ui-skin] .pop-up-wrap .rules h2) { font-size: 19px !important; } }
</style>
