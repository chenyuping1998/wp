<script lang="ts">
 import { Popup } from 'components-shared';
 import { zIndex } from 'constants-shared/zIndex';
 import { stateModal, LEGAL_NOTICE, stateUrlDerived } from 'state-shared';
 import { base } from '$app/paths';
 import config from '../../game/config';
 import { getSocialTerms, modeLabel } from '../../game/socialTerms';
 import { copy } from '../../game/copy';
 import { MODE_TEXT } from '../../game/betModeMeta';

 const T = getSocialTerms();
 const art = (key: string) => `${base}/assets/yacht/${key}.png`;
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
  // 12-10 (self-check A3): the host's own calling card (the art he throws and the reel-in hook carries), not the VIP card
  { title: copy('rule_cardTitle'), body: copy('rule_card'), icon: 'ypFlyHostCard' },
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
  // 12-10 (self-check A6): the buy tile's own art, ypS (crowned ticket over a love letter, MummyBar.svelte's buy tile), not S2
  { icon: 'ypS', name: T.buyBonusName, text: copy('controlBuy', { cost: T.cost }) },
  // 12-07 self-check [235] "any button left out FAILS": the tile showing ON turns EXTRA BET off, the BET plate opens the
  // full amount list, the menu's TURN ON / TURN OFF switches EXTRA BET, and the balloons before the FREE GAME are tapped
  { icon: 'ypS', name: `${T.buyBonusName} · ON`, text: copy('controlBuyOn', { extra: T.extraBet }) },
  { icon: 'ypIconMenu', name: copy('menu'), text: copy('controlMenu') },
  { icon: 'ypIconInfo', name: copy('info'), text: copy('controlInfo') },
  { icon: 'ypIconPayTable', name: T.payTableUpper, text: copy('controlTable') },
  { icon: 'ypIconSettings', name: copy('settings'), text: copy('controlSettings') },
  // 12-10 (self-check A6): the menu's two mute keys (MummyBar.svelte toggleMute: the speaker drops / restores the sound
  // effects' level, the note the music's; a drag on either bar sets it). Settings holds the master volume
  { icon: 'ypIconSoundOn', name: copy('sound'), text: copy('controlSound') },
  { icon: 'ypIconSpin', name: copy('spin'), text: copy('controlSpin', { bet: T.bet }) },
  { icon: 'ypIconAutoSpin', name: copy('autoSpin'), text: copy('controlAuto') },
  { icon: 'ypIconTurbo', name: copy('turbo'), text: copy('controlTurbo') },
  // 12-07: the stake keys are − and + either side of BET now (were stacked up / down keys)
  { icon: 'ypIconIncrease', name: '− / +', text: copy('controlStake', { bet: T.bet }) },
  { chip: T.bet.toUpperCase(), name: T.bet.toUpperCase(), text: copy('controlBetBox', { bet: T.bet }) },
  {
   chip: `${config.betModes.ante.cost}×`,
   name: T.extraBet,
   text: copy('controlAnte', { on: copy('turnOn'), off: copy('turnOff'), extra: T.extraBet, mult: config.betModes.ante.cost, bet: T.bet }),
  },
  { icon: 'ypBalloon1', name: copy('balloonTitle'), text: copy('controlBalloon') },
  // 12-10 (self-check A6): the big win's skip (BigWin.svelte: a tap anywhere, Space or Enter while the count runs); its
  // picture is the painted coin of the big win's coin fountain (Transition.svelte), round like the other badges: the
  // BIG WIN plate tried first is blank (its title is drawn by code) and read as an empty pill at 58 px
  { icon: 'ypCoinFace', name: copy('skipBigWin'), text: copy('controlSkip') },
 ];
 const modeRows = [[copy('baseGame'), 'base'], [modeLabel('ANTE'), 'ante'], [modeLabel('BUY_FG'), 'buy_fg'], [modeLabel('BUY_FG_DELUXE'), 'buy_fg_deluxe'], [modeLabel('BUY_BONUS'), 'buy_bonus']] as const;
</script>

{#if stateModal.modal?.name === 'gameRules'}
 <Popup zIndex={zIndex.modal} onclose={() => (stateModal.modal = null)}>
  <div class="rules" lang={stateUrlDerived.lang()} dir={stateUrlDerived.lang() === 'ar' ? 'rtl' : 'ltr'}>
   <header><h2>AHOY SWEETHEART — {copy('gameRules')}</h2></header>
   {#each sections as section (section.title)}
    <section><h3>{section.title}</h3><p class:with-art={!!section.icon}>
     {#if section.icon}<img src={art(section.icon)} alt="" />{/if}
     <span>{section.body}</span>
    </p></section>
   {/each}
   <section><h3>{T.buyBonusName}</h3>
    <p><b>{modeLabel('BUY_FG')}:</b> {MODE_TEXT.BUY_FG()}</p>
    <p><b>{modeLabel('BUY_FG_DELUXE')}:</b> {MODE_TEXT.BUY_FG_DELUXE()}</p>
    <p><b>{modeLabel('BUY_BONUS')}:</b> {MODE_TEXT.BUY_BONUS()}</p>
    <p><b>{modeLabel('ANTE')}:</b> {MODE_TEXT.ANTE()}</p>
   </section>
   <section><h3>{copy('rtpHeading')}</h3><p>{copy('rtpRule')}</p>
    <table class="rtp"><thead><tr><th>{copy('mode')}</th><th>RTP</th><th>{copy('maxWinHeading')}</th></tr></thead><tbody>
     {#each modeRows as [name, key] (key)}<tr><td>{name}</td><td data-label="RTP">{pct(config.betModes[key].rtp)}</td><td data-label={copy('maxWinHeading')}>{config.betModes[key].max_win.toLocaleString('en-US')}×</td></tr>{/each}
    </tbody></table>
   </section>
   <section><h3>{copy('maxWinHeading')}</h3><p>{copy('maximumRule', { cap, bet: T.bet })}</p></section>
   <section><h3>{copy('controls')}</h3><dl>{#each controls as c (c.name)}<div class="control"><dt>{#if c.chip}<span class="chip">{c.chip}</span>{:else}<img src={art(c.icon ?? '')} alt="" />{/if}{c.name}</dt><dd>{c.text}</dd></div>{/each}</dl></section>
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
		background: #fbf8f0;
		border: 5px solid #1d2f4f;
		border-radius: 14px;
		color: #1d2f4f;
		font: 500 14px/1.5 var(--gb-body-font, sans-serif);
	}
	/* .rules h2 beats the shared platform skin's pale heading colour (Modals.svelte) */
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h2) */
	:global(html[data-ui-skin] .pop-up-wrap .rules h2) { margin: 0 0 8px; color: #1d2f4f !important; font: 800 24px var(--gb-display-font, sans-serif) !important; letter-spacing: 1px; text-wrap: balance; }
	/* beats the shared platform skin's pale heading rule (Modals.svelte, html[data-ui-skin] .pop-up-wrap h3) */
	:global(html[data-ui-skin] .pop-up-wrap .rules h3) { margin: 14px 0 4px; color: #1f8a8c !important; font: 800 18px var(--gb-display-font, sans-serif) !important; }
	section { padding: 4px 0 8px; border-bottom: 2px solid #f2dcb0; }
	.with-art { display: flex; gap: 12px; align-items: flex-start; }
	.with-art img, li img { width: 48px; height: 48px; flex: none; margin-right: 8px; vertical-align: middle; }
	ul { margin: 4px 0; padding-left: 0; list-style: none; }
	li { display: flex; align-items: center; margin: 4px 0; }
	ul.plain li { display: list-item; margin-left: 18px; list-style: disc; }
	/* 12-08 (package QA, blocking): the ru table ran 336 px wide in a 306 / 236 px panel and the page scrolled sideways.
	   The table now takes its panel's width in every language: fixed columns, long words hyphenate (the page's lang)
	   or break, and under 480 px each mode is a block of its own with its figures labelled under it. */
	.rules { overflow-wrap: anywhere; }
	table { width: 100%; max-width: 100%; margin-top: 8px; border-collapse: collapse; table-layout: fixed; }
	th, td { padding: 4px 6px; border: 1px solid #d8bd86; text-align: start; overflow-wrap: anywhere; hyphens: auto; }
	.rtp th:first-child { width: 46%; }
	@media (max-width: 480px) {
		.rtp thead { display: none; }
		.rtp, .rtp tbody, .rtp tr, .rtp td { display: block; width: auto; }
		.rtp tr { margin-bottom: 6px; border: 1px solid #d8bd86; }
		.rtp td { border: none; padding: 3px 8px; }
		.rtp td:first-child { background: #f2dcb0; font-weight: 800; }
		/* the figure never breaks ("20,00 / 0×" at 320 px in Russian); the label beside it wraps instead */
		.rtp td[data-label] { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; white-space: nowrap; overflow-wrap: normal; }
		.rtp td[data-label]::before { content: attr(data-label); font-weight: 700; flex: 1 1 auto; min-width: 0; white-space: normal; overflow-wrap: anywhere; }
	}
	th { background: #f2dcb0; }
	dl { margin: 0; }
	.control { display: grid; grid-template-columns: 180px 1fr; gap: 8px; padding: 4px 0; }
	dt { display: flex; align-items: center; gap: 8px; font-weight: 800; }
	dt img { width: 34px; height: 34px; background: #c8423a; border-radius: 50%; }
	/* the BET plate and the EXTRA BET cost as the bar draws them: navy, mustard caption */
	.chip { flex: none; min-width: 34px; height: 30px; padding: 0 6px; box-sizing: border-box; display: inline-flex; align-items: center; justify-content: center; background: #1d2f4f; color: #f2b632; border-radius: 6px; font-size: 13px; letter-spacing: 0.5px; }
	dd { margin: 0; }
	.foot { margin-top: 10px; color: #1f8a8c; font-size: 12px; }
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
