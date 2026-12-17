<script lang="ts">
 import { Popup } from 'components-shared';
 import { zIndex } from 'constants-shared/zIndex';
 import { stateBet, stateBetDerived, stateModal, stateMetaDerived, stateUi, INFINITY_MARK, type BetModeData } from 'state-shared';
 import { numberToCurrencyString } from 'utils-shared/amount';
 import { stateBonus } from 'components-ui-html/src/stateBonus.svelte';
 import { getContext } from '../../game/context';
 import BuyMenuBetPill from './BuyMenuBetPill.svelte';
 import { socialTerms } from '../../game/socialTerms';
 import './pulse-panel.css';

 const purchases=$derived(stateMetaDerived.betModeMetaList().filter(mode=>mode.type==='buy'));
 const activations=$derived(stateMetaDerived.betModeMetaList().filter(mode=>mode.type==='activate'));
 const {eventEmitter}=getContext();
 // "bet" is a restricted word in social play; the price line uses the game's social vocabulary.
 const stakeWord=$derived(socialTerms().bet.toUpperCase());
 const confirming=$derived(stateModal.modal?.name==='buyBonusConfirm');
 const selection=$derived(stateMetaDerived.betModeMetaList().find(mode=>mode.mode===stateBonus.selectedBetModeKey));
 function selectMode(mode:BetModeData){
  stateBonus.selectedBetModeKey=mode.mode;
  eventEmitter.broadcast({type:'buyBonusConfirm'});
  eventEmitter.broadcast({type:'soundPressGeneral'});
 }
 function close(){stateModal.modal=confirming?{name:'buyBonus'}:null;}
 function confirm(mode:BetModeData){
  const previous=stateBet.activeBetModeKey;
  stateBet.activeBetModeKey=mode.mode;
  if(!stateBetDerived.isBetCostAvailable()){
   stateBet.activeBetModeKey=previous;
   stateModal.modal={name:'message',message:'insufficientFunds'};
   return;
  }
  stateModal.modal=null;
  eventEmitter.broadcast({type:'soundPressGeneral'});
  if(mode.type==='buy')eventEmitter.broadcast({type:'bet'});
  if(mode.type==='activate'){
   stateUi.autoSpinsLossLimitText=INFINITY_MARK;
   stateUi.autoSpinsSingleWinLimitText=INFINITY_MARK;
  }
 }
</script>
{#snippet modeCard(mode:BetModeData)}
 {@const price=stateBet.betAmount*mode.costMultiplier}
 {@const unaffordable=price<=0 || price>stateBet.balanceAmount}
 <article class="mode-card" class:activation={mode.type==='activate'} class:unaffordable>
  <span class="medal"><img src={mode.assets.icon} alt="" /></span>
  <h4>{mode.text.title}</h4>
  <p>{mode.text.description}</p>
  <div class="price"><strong>{numberToCurrencyString(price)}</strong><small>{mode.costMultiplier}× {stakeWord}</small></div>
  <button type="button" class="p-primary mode-action" disabled={unaffordable}
   onclick={()=>selectMode(mode)}>{mode.text.button}</button>
 </article>
{/snippet}
{#if stateModal.modal?.name==='buyBonus'||confirming}
 <Popup zIndex={confirming?zIndex.dialog:zIndex.modal} onclose={close}>
  <section class="feature pulse-panel" class:confirming aria-label={confirming?'Confirm game mode':'Game modes'}>
   <header class="panel-header"><h2>{confirming?selection?.text.title:'GAME MODES'}</h2><button class="panel-close" aria-label={confirming?'Back':'Close'} onclick={close}>×</button></header>
   {#if confirming&&selection}
    <div class="confirm-body">
     <span class="medal large"><img src={selection.assets.icon} alt="" /></span>
     <p>{selection.text.dialog}</p>
     <div class="price large"><small>{selection.type==='activate'?'COST PER SPIN':'COST'}</small><strong>{numberToCurrencyString(stateBet.betAmount*selection.costMultiplier)}</strong></div>
     <div class="confirm-actions">
      <button class="p-secondary" onclick={close}>BACK</button>
      <button class="p-primary" onclick={()=>confirm(selection)}>CONFIRM</button>
     </div>
    </div>
   {:else if !confirming}
    {#if purchases.length}
     <div class="group">
      <h3><span>FREE SPINS</span></h3>
      <div class="cards purchases">{#each purchases as mode (mode.mode)}{@render modeCard(mode)}{/each}</div>
     </div>
    {/if}
    {#if activations.length}
     <div class="group">
      <h3><span>ACTIVATIONS</span></h3>
      <div class="cards">{#each activations as mode (mode.mode)}{@render modeCard(mode)}{/each}</div>
     </div>
    {/if}
    <BuyMenuBetPill/>
   {/if}
  </section>
 </Popup>
{/if}
<style>
 .feature{display:none;gap:14px;width:min(680px,calc(100vw - 24px));max-height:92dvh;overflow:auto;padding:16px 18px 14px;scrollbar-width:thin;scrollbar-color:var(--p-rail) transparent}
 :global(.top-layer)>.feature{display:grid}
 :global(.pop-up-wrap:has(.feature) .close-button-wrap){display:none}
 /* Section label with a rule either side. */
 h3{display:flex;align-items:center;gap:10px;margin:0 0 9px;color:var(--p-second);font-size:11.5px;font-weight:900;letter-spacing:.16em}
 h3::before,h3::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,transparent,var(--p-rail))}
 h3::after{background:linear-gradient(90deg,var(--p-rail),transparent)}
 .cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}
 .purchases{grid-template-columns:repeat(3,minmax(0,1fr))}
 .mode-card{min-width:0;display:grid;grid-template-rows:auto auto 1fr auto auto;justify-items:center;gap:6px;padding:12px 10px 10px;
  background:linear-gradient(180deg,var(--p-card-hi),var(--p-card) 55%);border:1px solid var(--p-rail);border-radius:10px;text-align:center;
  box-shadow:0 4px 0 #00000040;transition:transform .15s,border-color .15s,box-shadow .15s}
 .mode-card:hover:not(.unaffordable){transform:translateY(-2px);border-color:var(--p-accent);box-shadow:0 6px 0 #00000040,0 0 0 1px var(--p-accent)}
 .mode-card.unaffordable{opacity:.62}
 .medal{display:grid;place-items:center;width:58px;height:58px;border-radius:50%;
  background:radial-gradient(circle at 50% 35%,var(--p-card-hi),#00000080 75%);box-shadow:inset 0 0 0 2px var(--p-rail),0 0 0 3px #00000040}
 .medal img{width:46px;height:46px;object-fit:contain;filter:drop-shadow(0 3px 2px #000a)}
 .activation .medal{box-shadow:inset 0 0 0 2px var(--p-second),0 0 0 3px #00000040}
 .mode-card h4{margin:2px 0 0;font-size:14.5px;font-weight:900;line-height:1.15;color:var(--p-text)}
 .mode-card p{margin:0;font-size:11.5px;line-height:1.3;color:var(--p-muted)}
 /* The price is the biggest thing on the card. */
 .price{display:grid;justify-items:center;width:100%;padding:6px 4px 5px;border-radius:7px;background:#00000059;box-shadow:inset 0 0 0 1px #ffffff12}
 .price strong{font-size:clamp(18px,3.4vw,22px);font-weight:900;line-height:1.05;color:var(--p-accent);font-variant-numeric:tabular-nums;white-space:nowrap}
 .price small{font-size:10px;font-weight:800;letter-spacing:.1em;color:var(--p-muted)}
 .activation .mode-action{background:transparent;color:var(--p-second);box-shadow:inset 0 0 0 2px var(--p-second)}
 .confirming{width:min(440px,calc(100vw - 24px))}
 .confirm-body{display:grid;gap:12px;justify-items:center;text-align:center;padding-top:4px}
 .medal.large{width:92px;height:92px}
 .medal.large img{width:74px;height:74px}
 .confirm-body p{margin:0;color:var(--p-muted);font-size:14px;line-height:1.45}
 .price.large{padding:9px 12px 10px}
 .price.large strong{font-size:clamp(26px,6vw,34px)}
 .confirm-actions{display:grid;grid-template-columns:auto 1fr;gap:9px;width:100%}
 .feature :global(.pill){position:static;transform:none;margin:2px auto 0}
 @media(max-width:560px){
  .feature{padding:12px}
  .purchases{grid-template-columns:repeat(2,minmax(0,1fr))}
  .purchases .mode-card:last-child:nth-child(odd){grid-column:1/-1}
  .medal{width:48px;height:48px}.medal img{width:38px;height:38px}
 }
 @media(prefers-reduced-motion:reduce){.mode-card{transition:none}}
</style>
