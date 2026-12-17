<script lang="ts">
 import { Popup } from 'components-shared';
 import { zIndex } from 'constants-shared/zIndex';
 import { stateModal, LEGAL_NOTICE, stateUrlDerived } from 'state-shared';
 import { base } from '$app/paths';
 import config from '../../game/config';
 import { getSocialTerms, MODE_NAMES } from '../../game/socialTerms';
 import { copy } from '../../game/copy';
 import { MODE_TEXT } from '../../game/betModeMeta';

 const T = getSocialTerms();
 const art = (key: string) => `${base}/assets/tunnel/${key}.png`;
 const B = config.bonus;
 const pct = (v: number) => `${(v * 100).toFixed(2)}%`;
 const cap = config.maxWin.toLocaleString('en-US');
 const sections = [
  { title: copy('howToPlay'), body: copy('intro', { reels: config.numReels, rows: config.numRows[0], lines: Object.keys(config.paylines).length, rtp: pct(config.betModes.base.rtp) }), icon: '' },
  { title: copy('ores'), body: copy('oreRule', { min: config.coinMults.min, max: config.coinMults.max, bet: T.bet }), icon: 'ttC' },
  { title: copy('sackWild'), body: copy('sackRule', { reels: config.potReels.map((r) => r + 1).join(', ') }), icon: 'ttPOT' },
  { title: 'WILD', body: copy('wildRule', { value: config.paytable.W['5'], bet: T.bet }), icon: 'ttW' },
  { title: copy('dynamiteBonus'), body: copy('dynamiteRule', { count: config.bonusTrigger, near: config.bonusTrigger - 1 }), icon: 'ttS' },
 ];
 const bonusRows = [
  ['ttUpCOINS', copy('copperRule', { values: B.coinsMults.join(', ') })],
  ['ttUpGOLDS', copy('silverRule', { values: B.goldsMults.join(', ') })],
  ['ttUpBULLION', copy('goldRule', { value: B.bullionMult })],
  ['ttUpPOT', copy('bonusSackRule')],
  ['ttUpKEY', copy('unlockRule', { min: B.unlockSizes[0], max: B.unlockSizes[B.unlockSizes.length - 1] })],
  ['ttUpTELLER', copy('tellerRule')],
 ];
 const controls = [
  { icon: 'ttS', name: T.buyBonusName, text: copy('controlBuy', { cost: T.cost }) },
  { icon: 'ttIconMenu', name: copy('menu'), text: copy('controlMenu') },
  { icon: 'ttIconInfo', name: copy('info'), text: copy('controlInfo') },
  { icon: 'ttIconPayTable', name: T.payTableUpper, text: copy('controlTable') },
  { icon: 'ttIconSettings', name: copy('settings'), text: copy('controlSettings') },
  { icon: 'ttIconSpin', name: copy('spin'), text: copy('controlSpin', { bet: T.bet }) },
  { icon: 'ttIconAutoSpin', name: copy('autoSpin'), text: copy('controlAuto') },
  { icon: 'ttIconTurbo', name: copy('turbo'), text: copy('controlTurbo') },
  { icon: 'ttIconIncrease', name: copy('upDown'), text: copy('controlStake', { bet: T.bet }) },
 ];
 const modeRows = [[copy('baseGame'), 'base'], [MODE_NAMES.BUY_COIN, 'buy_coin'], [MODE_NAMES.BONUS, 'bonus'], [MODE_NAMES.BONUS_PLUS, 'bonus_plus']] as const;
</script>

{#if stateModal.modal?.name === 'gameRules'}
 <Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
  <div class="rules" dir={stateUrlDerived.lang() === 'ar' ? 'rtl' : 'ltr'}>
   <header><h2>TANUKI TALLY — {copy('gameRules')}</h2></header>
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
    <table><thead><tr><th>{copy('mode')}</th><th>RTP</th><th>{copy('maxWinHeading')}</th></tr></thead><tbody>
     {#each modeRows as [name, key] (key)}<tr><td>{name}</td><td>{pct(config.betModes[key].rtp)}</td><td>{config.betModes[key].max_win.toLocaleString('en-US')}×</td></tr>{/each}
    </tbody></table>
   </section>
   <section><h3>{copy('maxWinHeading')}</h3><p>{copy('maximumRule', { cap, bet: T.bet })}</p></section>
   <section><h3>{copy('controls')}</h3><dl>{#each controls as c (c.name)}<div class="control"><dt><img src={art(c.icon)} alt="" />{c.name}</dt><dd>{c.text}</dd></div>{/each}</dl></section>
   <p class="foot">{LEGAL_NOTICE}</p>
  </div>
 </Popup>
{/if}

<style>
	.rules {
		/* above the Popup's full-screen click-to-close layer (positioned, z-index 2): without this the wheel and taps land on that layer, so the page never scrolls (12-05) */
		position: relative;
		z-index: 100;
		width: min(860px, calc(100vw - 24px));
		max-height: calc(100vh - 24px);
		overflow: auto;
		box-sizing: border-box;
		padding: 18px 22px;
		background: #1b2a47;
		border: 5px solid #0f1a30;
		border-radius: 14px;
		color: #f4ead2;
		font: 500 14px/1.5 var(--gb-body-font, sans-serif);
	}
	/* .rules h2 beats the shared platform skin's pale heading colour (Modals.svelte) */
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h2) */
	:global(html[data-ui-skin] .pop-up-wrap .rules h2) { margin: 0 0 8px; color: #f4ead2 !important; font: 800 24px var(--gb-display-font, sans-serif) !important; letter-spacing: 1px; text-wrap: balance; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .rules h3) { margin: 14px 0 4px; color: #e8b64a !important; font: 800 18px var(--gb-display-font, sans-serif) !important; }
	section { padding: 4px 0 8px; border-bottom: 2px solid #3a4f7a; }
	.with-art { display: flex; gap: 12px; align-items: flex-start; }
	.with-art img, li img { width: 48px; height: 48px; flex: none; margin-right: 8px; vertical-align: middle; }
	ul { margin: 4px 0; padding-left: 0; list-style: none; }
	li { display: flex; align-items: center; margin: 4px 0; }
	ul.plain li { display: list-item; margin-left: 18px; list-style: disc; }
	table { width: 100%; margin-top: 8px; border-collapse: collapse; }
	th, td { padding: 4px 6px; border: 1px solid #3a4f7a; text-align: left; }
	th { background: #0f1a30; }
	dl { margin: 0; }
	.control { display: grid; grid-template-columns: 180px 1fr; gap: 8px; padding: 4px 0; }
	dt { display: flex; align-items: center; gap: 8px; font-weight: 800; }
	dt img { width: 34px; height: 34px; background: #c9472c; border-radius: 50%; }
	dd { margin: 0; }
	.foot { margin-top: 10px; color: #e8b64a; font-size: 12px; }
	@media (max-width: 560px) { .control { grid-template-columns: 1fr; } .with-art img, li img { width: 36px; height: 36px; } }

	/* Edo kit (12-05): the bar's own palette (MummyBar) — indigo panel, ochre rim, cream text, vermilion pill buttons, deep-indigo option chips that turn ochre when picked; flat CSS, no Tunnel nine-slice art */
	.rules {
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
