<script lang="ts">
 import {tick} from 'svelte';
 import {zIndex} from 'constants-shared/zIndex';
 import {stateBet,stateBetDerived,stateModal,stateUi,stateUrlDerived,INFINITY_MARK} from 'state-shared';
 import {getContextEventEmitter} from 'utils-event-emitter';
 import {stateBonus,stateBonusDerived} from 'components-ui-html/src/stateBonus.svelte';
 import {i18nDerived} from 'components-ui-html/src/i18n/i18nDerived';
 import type { EmitterEvent } from '../../game/eventEmitter';
 import {numberToCurrencyString} from 'utils-shared/amount';
 import {base} from '$app/paths';
 import {liteUrl} from '../../game/liteTextures';
 import {getContext} from '../../game/context';
 import {logicalKey} from '../../game/hostessPlay.svelte';
 import BuyEmblem from './BuyEmblem.svelte';
 // 12-20: the confirmation card follows the Buy menu it opens from (plum glass, gold leaf, the offer's own art
 // under a greenhouse arch and its accent colour) instead of the flat grey card the Fang build carried
 type Art='coins'|'arch'|'scarab'|'sure'|'sun';
 const LOOK:Record<string,{art:Art;accent:string}>={BOOST:{art:'sun',accent:'#e7ba72'},HOSTESS5:{art:'scarab',accent:'#d6a2eb'},
  HOSTESS10:{art:'sure',accent:'#ed9fae'},BONUS:{art:'arch',accent:'#e7b2f5'},
  BONUS300:{art:'arch',accent:'#df9dce'},BONUS500:{art:'arch',accent:'#f1c879'}};
 const context=getContext();
 const look=$derived.by(()=>{
  const key=logicalKey(stateBonus.selectedBetModeKey);
  const l=LOOK[key]??LOOK.BONUS;
  return key==='BONUS'&&context.stateGame.hostess==='isolde'?{art:l.art,accent:'#d4eea1'}:l;
 });
 const flower=liteUrl(`${base}/assets/sprites/bloomBackground/day_flower.webp`);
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
    <img class="crest" src={flower} alt="" draggable="false" />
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
 .bloom-confirm-layer{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;font-family:var(--gb-body-font,'Nunito','Segoe UI',Arial,sans-serif);color:#f6ecf3}
 .confirm-shade{position:absolute;inset:0;border:0;background:radial-gradient(ellipse at center,#2a1a31b8,#120b16e6)}
 /* the card: plum glass with a gold-leaf edge and a fine inner hairline, like the Buy menu's offers */
 .bloom-confirm{position:relative;box-sizing:border-box;width:min(440px,calc(100vw - 24px));max-height:calc(100dvh - 24px);overflow-y:auto;
  padding:0 24px 22px;border:1px solid #b8905a;border-radius:150px 150px 18px 18px;
  background:radial-gradient(ellipse at 50% 0%,#4a2d57,#2b1d33 46%,#1c1321);
  box-shadow:0 18px 56px #000b,inset 0 0 0 4px #1c1321,inset 0 0 0 5px #deb56c55;text-align:center}
 /* the offer's art under a greenhouse arch, a bloom at the apex */
 .window{position:relative;isolation:isolate;height:clamp(118px,30vw,168px);margin:12px -12px 0;border:1px solid #deb56c99;
  border-radius:140px 140px 10px 10px;overflow:hidden;background:#382544}
 .window::after{content:'';position:absolute;inset:50% 0 0;background:linear-gradient(transparent,#1c1321)}
 .crest{position:absolute;z-index:1;left:50%;top:-2px;width:54px;height:auto;transform:translateX(-50%);filter:drop-shadow(0 2px 4px #0008);pointer-events:none}
 .bloom-confirm h2{margin:12px 0 0;color:var(--accent)!important;font:400 clamp(24px,6vw,32px)/1.15 var(--gb-display-font,serif)!important;
  letter-spacing:.02em;text-transform:none;text-shadow:0 2px 0 #0007!important;overflow-wrap:anywhere}
 .confirm-back{position:absolute;z-index:2;right:12px;top:calc(clamp(118px,30vw,168px) - 26px);min-width:36px;min-height:36px;border:1px solid #deb56c88;
  border-radius:50%;background:#22162de6;color:#ffe6b8;font:400 24px/1 Arial;cursor:pointer}
 .confirm-description{margin:10px 0 16px;color:#e8d6e6;font-size:15px;line-height:1.45}
 /* the price on a gold-framed plaque tinted by the offer */
 .confirm-price{display:flex;flex-direction:column;gap:6px;padding:16px;border:1px solid color-mix(in srgb,var(--accent) 60%,#b8905a);border-radius:12px;
  background:linear-gradient(#22162d,#2c1c34);box-shadow:inset 0 0 0 3px #1c1321,inset 0 0 22px color-mix(in srgb,var(--accent) 18%,transparent)}
 .confirm-price>span{font-size:11px;font-weight:800;letter-spacing:.12em;color:#eecb8d}
 .confirm-price strong{color:#fff0ca;font:900 clamp(28px,7vw,40px)/1.15 var(--gb-body-font,'Nunito','Segoe UI',Arial,sans-serif);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
 .confirm-base{display:flex;justify-content:space-between;gap:12px;margin:12px 2px 18px;color:#dfcadf;font-size:13px;text-align:left}
 .confirm-base small{margin-left:6px;color:var(--accent);font-size:13px;font-weight:800}
 .confirm-submit{width:100%;min-height:52px;padding:12px;border:1px solid #f3d79a;border-radius:999px;background:linear-gradient(#f1d28f,#c9a35a);
  color:#2b1830;font:900 18px/1.3 var(--gb-body-font,'Nunito','Segoe UI',Arial,sans-serif);letter-spacing:.06em;cursor:pointer;box-shadow:0 3px 0 #7d5e2c,0 6px 16px #0007}
 .confirm-submit:hover{filter:brightness(1.08)}.confirm-submit:active{transform:translateY(2px);box-shadow:0 1px 0 #7d5e2c}
 .bloom-confirm button:focus-visible{outline:2px solid #fbdf9c;outline-offset:2px}
 @media(max-height:520px){.window{height:92px}.confirm-back{top:66px}.bloom-confirm{border-radius:90px 90px 16px 16px}.window{border-radius:80px 80px 8px 8px}
  .confirm-description{margin:6px 0 10px;font-size:14px}.confirm-price{padding:10px}.confirm-base{margin:8px 2px 12px}}
</style>
