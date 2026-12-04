<script lang="ts">
 import { Popup } from 'components-shared';
 import { zIndex } from 'constants-shared/zIndex';
 import { stateModal, LEGAL_NOTICE, stateUrlDerived } from 'state-shared';
 import { base } from '$app/paths';
 import config from '../../game/config';
 import { getSocialTerms, MODE_NAMES, modeName } from '../../game/socialTerms';
 import { copy } from '../../game/copy';
 import { MODE_TEXT } from '../../game/betModeMeta';

 const T = getSocialTerms();
 const art = (key: string) => `${base}/assets/${key.startsWith('yp') ? 'yacht' : 'tunnel'}/${key}.png`;
 const B = config.bonus;
 const pct = (v: number) => `${(v * 100).toFixed(2)}%`;
 const cap = config.maxWin.toLocaleString('en-US');
 const fg = Object.entries(config.fgSpins).map(([n, spins]) => ({ n: Number(n), spins }));
 const ladder = Object.entries(config.levels)
  .filter(([w]) => Number(w) > 0)
  .map(([w, m]) => `${w} → ×${m}`)
  .join(', ');
 const sections = [
  { title: copy('howToPlay'), body: copy('intro', { reels: config.numReels, rows: config.numRows[0], lines: Object.keys(config.paylines).length, rtp: pct(config.betModes.base.rtp) }), icon: '' },
  { title: copy('rule_scattersTitle'), body: copy('rule_scatters'), icon: 'ypS1' },
  { title: copy('rule_respinTitle'), body: copy('rule_respin', { n: config.scatterTrigger }), icon: 'ypS2' },
  { title: copy('rule_cardTitle'), body: copy('rule_card'), icon: '' },
  { title: copy('loadFreeGame'), body: copy('rule_fgTrigger', { counts: fg.map((f) => f.n).join(' / '), spins: fg.map((f) => f.spins).join(' / ') }), icon: 'ypS1' },
  { title: copy('balloonTitle'), body: copy('rule_balloons'), icon: '' },
  { title: copy('loadHosts'), body: copy('rule_hosts', { min: Math.min(...config.fgMults), max: Math.max(...config.fgMults), bet: T.bet }), icon: 'ypW' },
  { title: copy('rule_levelsTitle'), body: copy('rule_levels', { ladder }), icon: '' },
  {
   title: copy('rule_specialsTitle'),
   body: copy('rule_specials', { s1: config.specials.spotlight.min, s2: config.specials.spotlight.max, f1: config.specials.fireworks.min, f2: config.specials.fireworks.max }),
   icon: 'ypF4',
  },
  { title: copy('loadBonus'), body: copy('rule_bonus', { n: config.scatterTrigger, respins: B.respins, reels: B.reels, seats: B.seats, min: Math.min(...B.mults), max: Math.max(...B.mults), bet: T.bet }), icon: 'ypBOOTH' },
 ];
 const controls = [
  { icon: 'ypS2', name: T.buyBonusName, text: copy('controlBuy', { cost: T.cost }) },
  { icon: 'ttIconMenu', name: copy('menu'), text: copy('controlMenu') },
  { icon: 'ttIconInfo', name: copy('info'), text: copy('controlInfo') },
  { icon: 'ttIconPayTable', name: T.payTableUpper, text: copy('controlTable') },
  { icon: 'ttIconSettings', name: copy('settings'), text: copy('controlSettings') },
  { icon: 'ttIconSpin', name: copy('spin'), text: copy('controlSpin', { bet: T.bet }) },
  { icon: 'ttIconAutoSpin', name: copy('autoSpin'), text: copy('controlAuto') },
  { icon: 'ttIconTurbo', name: copy('turbo'), text: copy('controlTurbo') },
  { icon: 'ttIconIncrease', name: copy('upDown'), text: copy('controlStake', { bet: T.bet }) },
 ];
 const modeRows = [[copy('baseGame'), 'base'], [modeName('ANTE'), 'ante'], [MODE_NAMES.BUY_FG, 'buy_fg'], [MODE_NAMES.BUY_BONUS, 'buy_bonus']] as const;
</script>

{#if stateModal.modal?.name === 'gameRules'}
 <Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
  <div class="rules" dir={stateUrlDerived.lang() === 'ar' ? 'rtl' : 'ltr'}>
   <header><h2>STARBOARD SWEETHEART — {copy('gameRules')}</h2></header>
   {#each sections as section (section.title)}
    <section><h3>{section.title}</h3><p class:with-art={!!section.icon}>
     {#if section.icon}<img src={art(section.icon)} alt="" />{/if}
     <span>{section.body}</span>
    </p></section>
   {/each}
   <section><h3>{T.buyBonusName}</h3>
    <p><b>{MODE_NAMES.BUY_FG}:</b> {MODE_TEXT.BUY_FG()}</p>
    <p><b>{MODE_NAMES.BUY_BONUS}:</b> {MODE_TEXT.BUY_BONUS()}</p>
    <p><b>{modeName('ANTE')}:</b> {MODE_TEXT.ANTE()}</p>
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
	:global(html[data-ui-skin] .pop-up-wrap .rules h2) { margin: 0 0 8px; color: #1c1a18 !important; font: 800 24px var(--gb-display-font, sans-serif) !important; letter-spacing: 1px; text-wrap: balance; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .rules h3) { margin: 14px 0 4px; color: #623722 !important; font: 800 18px var(--gb-display-font, sans-serif) !important; }
	section { padding: 4px 0 8px; border-bottom: 2px solid #d9c5a0; }
	.with-art { display: flex; gap: 12px; align-items: flex-start; }
	.with-art img, li img { width: 48px; height: 48px; flex: none; margin-right: 8px; vertical-align: middle; }
	ul { margin: 4px 0; padding-left: 0; list-style: none; }
	li { display: flex; align-items: center; margin: 4px 0; }
	ul.plain li { display: list-item; margin-left: 18px; list-style: disc; }
	table { width: 100%; margin-top: 8px; border-collapse: collapse; }
	th, td { padding: 4px 6px; border: 1px solid #c4a775; text-align: left; }
	th { background: #d9c5a0; }
	dl { margin: 0; }
	.control { display: grid; grid-template-columns: 180px 1fr; gap: 8px; padding: 4px 0; }
	dt { display: flex; align-items: center; gap: 8px; font-weight: 800; }
	dt img { width: 34px; height: 34px; background: #b3402d; border-radius: 50%; }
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
</style>
