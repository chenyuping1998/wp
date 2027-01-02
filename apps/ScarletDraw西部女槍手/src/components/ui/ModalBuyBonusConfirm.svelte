<script lang="ts">
 import {tick} from 'svelte';
 import {zIndex} from 'constants-shared/zIndex';
 import {stateBet,stateBetDerived,stateModal,stateUi,stateUrlDerived,INFINITY_MARK} from 'state-shared';
 import {getContextEventEmitter} from 'utils-event-emitter';
 import {stateBonus,stateBonusDerived} from 'components-ui-html/src/stateBonus.svelte';
 import {i18nDerived} from 'components-ui-html/src/i18n/i18nDerived';
 import type { EmitterEvent } from '../../game/eventEmitter';
 import {numberToCurrencyString} from 'utils-shared/amount';
 import {getContext} from '../../game/context';
 import {logicalKey} from '../../game/hostessPlay.svelte';
 import BuyEmblem,{type BuyArt} from './BuyEmblem.svelte';
 // the confirmation card follows the Buy menu it opens from: the same dark glass, the offer's own art and accent
 const LOOK:Record<string,{art:BuyArt;accent:string}>={BOOST:{art:'sunboost',accent:'#e7ba72'},DUEL5:{art:'scarab5',accent:'#ff9d7d'},
  DUEL10:{art:'scarab10',accent:'#f06a5f'},BONUS:{art:'bonus',accent:'#ff9d7d'},
  BONUS300:{art:'outlaw',accent:'#ff8a72'},BONUS500:{art:'legend',accent:'#f1c879'}};
 const context=getContext();
 const look=$derived.by(()=>{
  const key=logicalKey(stateBonus.selectedBetModeKey);
  const l=LOOK[key]??LOOK.BONUS;
  return key==='BONUS'&&context.stateGame.hostess==='delilah'?{art:l.art,accent:'#9cc8f2'}:l;
 });
 const {eventEmitter}=getContextEventEmitter<EmitterEvent>();
 const open=$derived(stateModal.modal?.name==='buyBonusConfirm');
 const mode=$derived(stateBonusDerived.selectedBetModeData());
 const cost=$derived(stateBet.betAmount*mode.costMultiplier);
 const priceLabel=$derived(mode.type==='activate'?'PRICE PER SPIN':'FEATURE PRICE');
 const baseLabel=$derived(stateUrlDerived.social()?'PLAY AMOUNT':'BASE BET');
 let panel=$state<HTMLDivElement>();
 const back=()=>stateModal.modal={name:'buyBonus'};
 // Keep the shared confirmation's mode switch, affordability guard and events.
 const confirm=()=>{
  const previousMode=stateBet.activeBetModeKey;
  stateBet.activeBetModeKey=stateBonus.selectedBetModeKey;
  if(!stateBetDerived.isBetCostAvailable()){
   stateBet.activeBetModeKey=previousMode;
   stateModal.modal={name:'message',message:'insufficientFunds'};
   eventEmitter.broadcast({type:'soundPressGeneral'});
  }else{
   if(mode.type==='buy')eventEmitter.broadcast({type:'bet'});
   eventEmitter.broadcast({type:'soundBuyConfirm'});
   if(mode.type==='activate'){
    stateUi.autoSpinsLossLimitText=INFINITY_MARK;
    stateUi.autoSpinsSingleWinLimitText=INFINITY_MARK;
   }
   stateModal.modal=null;
  }
 };
 $effect(()=>{if(open){void tick().then(()=>panel?.querySelector<HTMLButtonElement>('.confirm-back')?.focus());}});
 const keys=(e:KeyboardEvent)=>{
  if(!open)return;
  if(e.key==='Escape'){e.preventDefault();back();}
  if(e.key==='Tab' && panel){
   const buttons=[...panel.querySelectorAll<HTMLButtonElement>('button')],first=buttons[0],last=buttons.at(-1);
   if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus();}
   else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus();}
  }
 };
</script>
<svelte:window onkeydown={keys}/>
{#if open}
 <div class="bloom-confirm-layer" style:z-index={zIndex.dialog}>
  <button class="confirm-shade" aria-label="Back" onclick={back}></button>
  <div class="bloom-confirm" style:--accent={look.accent} bind:this={panel} role="dialog" aria-modal="true" aria-labelledby="bloom-confirm-title">
   <div class="window">
    <BuyEmblem kind={look.art} accent={look.accent} />
   </div>
   <button class="confirm-back" aria-label="Back" onclick={back}>×</button>
   <h2 id="bloom-confirm-title">{mode.text.title}</h2>
   <p class="confirm-description">{mode.text.dialog}</p>
   <div class="confirm-price"><span>{priceLabel}</span><strong>{numberToCurrencyString(cost)}</strong></div>
   <div class="confirm-base"><span>{baseLabel}</span><span>{numberToCurrencyString(stateBet.betAmount)} <small>× {mode.costMultiplier}</small></span></div>
   <button class="confirm-submit" data-test="confirm-button" onclick={confirm}>{i18nDerived.confirm()}</button>
  </div>
 </div>
{/if}
<style>
 .bloom-confirm-layer{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;font-family:var(--gb-body-font,'Nunito','Segoe UI',Arial,sans-serif);color:#fff}
 .confirm-shade{position:absolute;inset:0;border:0;background:radial-gradient(ellipse at center,#1b0e0ba8,#070302e0)}
 /* the card: the bar's dark glass */
 .bloom-confirm{position:relative;box-sizing:border-box;width:min(440px,calc(100vw - 24px));max-height:calc(100dvh - 24px);overflow-y:auto;
  padding:0 24px 22px;border:1.8px solid #ffffffa8;border-radius:20px;
  background:linear-gradient(#ffffff14,#ffffff00 26%),#1b0e0b;
  box-shadow:0 18px 56px #000b,0 0 0 2.4px #0004;text-align:center}
 .window{position:relative;isolation:isolate;height:clamp(118px,30vw,168px);margin:12px -12px 0;border:1px solid #ffffff4d;
  border-radius:12px;overflow:hidden;background:#3a2118}
 .window::after{content:'';position:absolute;inset:50% 0 0;background:linear-gradient(transparent,#1b0e0b)}
 .bloom-confirm h2{margin:12px 0 0;color:var(--accent)!important;font:400 clamp(24px,6vw,32px)/1.15 var(--gb-display-font,serif)!important;
  letter-spacing:.02em;text-transform:none;text-shadow:0 2px 0 #0007!important;overflow-wrap:anywhere}
 .confirm-back{position:absolute;z-index:2;right:12px;top:calc(clamp(118px,30vw,168px) - 26px);min-width:36px;min-height:36px;border:1.6px solid #ffffffb8;
  border-radius:50%;background:#1b0e0be6;color:#fff;font:400 24px/1 Arial;cursor:pointer}
 .confirm-description{margin:10px 0 16px;color:#ffffffd9;font-size:15px;line-height:1.45}
 /* the price on a gold-framed plaque tinted by the offer */
 .confirm-price{display:flex;flex-direction:column;gap:6px;padding:16px;border:1px solid color-mix(in srgb,var(--accent) 60%,#4a342a);border-radius:12px;
  background:#04070b5c}
 .confirm-price>span{font-size:11px;font-weight:800;letter-spacing:.12em;color:#ffb35c}
 .confirm-price strong{color:#fff;font:900 clamp(28px,7vw,40px)/1.15 var(--gb-body-font,'Nunito','Segoe UI',Arial,sans-serif);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
 .confirm-base{display:flex;justify-content:space-between;gap:12px;margin:12px 2px 18px;color:#ffffffb0;font-size:13px;text-align:left}
 .confirm-base small{margin-left:6px;color:var(--accent);font-size:13px;font-weight:800}
 .confirm-submit{width:100%;min-height:52px;padding:12px;border:0;border-radius:14px;background:#ffb35c;
  color:#1b0e0b;font:900 18px/1.3 var(--gb-body-font,'Nunito','Segoe UI',Arial,sans-serif);letter-spacing:.06em;cursor:pointer}
 .confirm-submit:hover{background:#fff}.confirm-submit:active{background:#c98a42}
 .bloom-confirm button:focus-visible{outline:2px solid #fff;outline-offset:2px}
 @media(max-height:520px){.window{height:92px}.confirm-back{top:66px}
  .confirm-description{margin:6px 0 10px;font-size:14px}.confirm-price{padding:10px}.confirm-base{margin:8px 2px 12px}}
</style>
