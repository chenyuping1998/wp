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
 import BuyEmblem from './BuyEmblem.svelte';
 // the confirmation is a pit board: same emblem, accent and tier as the card it opens from
 type Art='burn'|'nitro'|'driver'|'sure'|'green';
 const context=getContext();
 const look=$derived.by(():{art:Art;accent:string;level:number}=>{
  const key=logicalKey(stateBonus.selectedBetModeKey),jade=context.stateGame.hostess==='jade';
  if(key==='BOOST')return{art:'green',accent:'#63dd8c',level:1};
  if(key==='NITRO5')return{art:'driver',accent:'#ffb066',level:1};
  if(key==='NITRO10')return{art:'sure',accent:'#ffcf4a',level:1};
  return{art:jade?'nitro':'burn',accent:jade?'#7fd4f5':'#ff8a4a',level:key==='BONUS500'?3:key==='BONUS300'?2:1};
 });
 const {eventEmitter}=getContextEventEmitter<EmitterEvent>();
 const open=$derived(stateModal.modal?.name==='buyBonusConfirm');
 const mode=$derived(stateBonusDerived.selectedBetModeData());
 const cost=$derived(stateBet.betAmount*mode.costMultiplier);
 const priceLabel=$derived(stateUrlDerived.social()?'TOTAL PLAY AMOUNT':mode.type==='activate'?'PRICE PER SPIN':'FEATURE PRICE');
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
    <BuyEmblem kind={look.art} level={look.level} />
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
 .bloom-confirm-layer{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;font-family:var(--gb-body-font,'Nunito','Segoe UI',Arial,sans-serif);color:#eef1f4}
 .confirm-shade{position:absolute;inset:0;border:0;background:radial-gradient(ellipse at center,#15171bb8,#08090be6)}
 /* the card: asphalt plate, aluminium edge */
 .bloom-confirm{position:relative;box-sizing:border-box;width:min(440px,calc(100vw - 24px));max-height:calc(100dvh - 24px);overflow-y:auto;
  padding:0 24px 22px;border:1px solid #8b949c;border-radius:5px;
  background:radial-gradient(ellipse at 50% 0%,#343a42,#1f2329 46%,#101215);
  box-shadow:0 18px 56px #000b,inset 0 0 0 4px #101215,inset 0 0 0 5px #ff7a1a55;text-align:center}
 /* the offer's emblem */
 .window{position:relative;isolation:isolate;height:clamp(118px,30vw,168px);margin:12px -12px 0;border:1px solid #8b949c;
  border-radius:2px;overflow:hidden;background:#15171b}
 .window::after{content:'';position:absolute;inset:50% 0 0;background:linear-gradient(transparent,#101215)}
 .bloom-confirm h2{margin:12px 0 0;color:var(--accent)!important;font:400 clamp(24px,6vw,32px)/1.15 var(--gb-display-font,serif)!important;
  letter-spacing:.02em;text-transform:none;text-shadow:0 2px 0 #0007!important;overflow-wrap:anywhere}
 .confirm-back{position:absolute;z-index:2;right:12px;top:calc(clamp(118px,30vw,168px) - 26px);min-width:36px;min-height:36px;border:1px solid #8b949c;
  border-radius:3px;background:#101215e6;color:#ffffff;font:400 24px/1 Arial;cursor:pointer}
 .confirm-description{margin:10px 0 16px;color:#d7dce1;font-size:15px;line-height:1.45}
 /* the price plate, tinted by the offer */
 .confirm-price{display:flex;flex-direction:column;gap:6px;padding:16px;border:1px solid color-mix(in srgb,var(--accent) 60%,#8b949c);border-radius:3px;
  background:linear-gradient(#22262c,#17191d);box-shadow:inset 0 0 0 3px #101215,inset 0 0 22px color-mix(in srgb,var(--accent) 18%,transparent)}
 .confirm-price>span{font-size:11px;font-weight:800;letter-spacing:.12em;color:#ffb066}
 .confirm-price strong{color:#ffffff;font:900 clamp(28px,7vw,40px)/1.15 var(--gb-body-font,'Nunito','Segoe UI',Arial,sans-serif);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
 .confirm-base{display:flex;justify-content:space-between;gap:12px;margin:12px 2px 18px;color:#a4abb4;font-size:13px;text-align:left}
 .confirm-base small{margin-left:6px;color:var(--accent);font-size:13px;font-weight:800}
 .confirm-submit{width:100%;min-height:52px;padding:12px;border:1px solid #ffc48a;border-radius:4px;background:linear-gradient(#ff9a3d,#e8590c);
  color:#140d06;font:900 18px/1.3 var(--gb-body-font,'Nunito','Segoe UI',Arial,sans-serif);letter-spacing:.06em;cursor:pointer;box-shadow:0 3px 0 #7a2e06,0 6px 16px #0007}
 .confirm-submit:hover{filter:brightness(1.08)}.confirm-submit:active{transform:translateY(2px);box-shadow:0 1px 0 #7a2e06}
 .bloom-confirm button:focus-visible{outline:2px solid #ffcf4a;outline-offset:2px}
 @media(max-height:520px){.window{height:92px}.confirm-back{top:66px}.bloom-confirm{border-radius:5px}.window{border-radius:2px}
  .confirm-description{margin:6px 0 10px;font-size:14px}.confirm-price{padding:10px}.confirm-base{margin:8px 2px 12px}}
</style>
