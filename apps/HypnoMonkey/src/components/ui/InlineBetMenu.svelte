<script lang="ts">
 import {tick} from 'svelte';
 import {stateBet,stateBetDerived,stateConfig,stateModal,stateUrlDerived} from 'state-shared';
 import {numberToCurrencyString} from 'utils-shared/amount';
 import {getContextEventEmitter} from 'utils-event-emitter';
 import type {EmitterEventModal} from 'components-ui-html/src/types';
 import {i18nDerived,markBetChanged} from 'components-ui-pixi';
 import {zIndex} from 'constants-shared/zIndex';
 import {inlineBetAnchor} from '../../game/inlineBetAnchor.svelte';
 import {inlineBetLayout} from '../../game/inlineBetLayout';
 const {eventEmitter}=getContextEventEmitter<EmitterEventModal>();
 const open=$derived(stateModal.modal?.name==='betAmountMenu');
 const amounts=$derived([...new Set(stateConfig.betAmountOptions.length?stateConfig.betAmountOptions:stateConfig.betMenuOptions)].filter(v=>v>0).sort((a,b)=>a-b));
 let panel:HTMLDivElement,grid:HTMLDivElement;
 let box=$state({left:12,top:12,width:360,height:420});
 // the footer hint only while there really is more below (Dragon Tide self-check 11-12: it showed with 5 levels and at the end)
 let more=$state(false);
 const checkMore=()=>{more=!!grid&&grid.scrollHeight-grid.scrollTop-grid.clientHeight>4;};
 const close=()=>stateModal.modal=null;
 // self-check 2026-11-14 [194] (from Static Shift): the list opens on the bar's pointerup; on touch the same tap's
 // compatibility click lands ~80 ms later on the backdrop and closed it at once — a backdrop click that soon is ignored
 let openedAt=0;
 const closeFromBackdrop=()=>{if(performance.now()-openedAt<450)return;close();};
 const measure=()=>{if(typeof window==='undefined')return;const a=inlineBetAnchor.measure?.()??{left:window.innerWidth*.5,top:window.innerHeight-90,width:80,height:60};box=inlineBetLayout(a,{width:window.innerWidth,height:window.innerHeight});};
 const choose=(value:number)=>{markBetChanged();stateBetDerived.setBetAmount(value);eventEmitter.broadcast({type:'soundPressGeneral'});};
 $effect(()=>{if(open){openedAt=performance.now();measure();void tick().then(()=>{const selected=grid?.querySelector<HTMLButtonElement>('[aria-pressed="true"]');if(selected){grid.scrollTop=selected.offsetTop-grid.clientHeight*.5+selected.clientHeight*.5;selected.focus({preventScroll:true});}else panel?.focus();checkMore();});}});
 const keys=(e:KeyboardEvent)=>{if(!open)return;if(e.key==='Escape'){e.preventDefault();close();return;}if(e.key==='Tab'){
  const buttons=[...panel.querySelectorAll<HTMLButtonElement>('button:not(:disabled)')],first=buttons[0],last=buttons.at(-1);
  if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus();}
 }};
</script>
<svelte:window onresize={()=>requestAnimationFrame(measure)} onkeydown={keys}/>
{#if open}
 <div class="bet-layer" style:z-index={zIndex.modal}>
  <button class="bet-backdrop" aria-label="Close amount menu" onclick={closeFromBackdrop}></button>
  <div class="bet-panel" bind:this={panel} role="dialog" aria-modal="true" aria-labelledby="inline-bet-title" tabindex="-1" style:left={`${box.left}px`} style:top={`${box.top}px`} style:width={`${box.width}px`} style:max-height={`${box.height}px`}>
   <header><h2 id="inline-bet-title">{i18nDerived.betAmount()}</h2><button class="bet-close" aria-label="Close" onclick={close}>×</button></header>
   <div class="bet-current">{stateUrlDerived.social()?'PLAY AMOUNT':'BASE BET'} <strong>{numberToCurrencyString(stateBet.betAmount)}</strong></div>
   {#if (stateBetDerived.activeBetMode()?.costMultiplier??1)>1}<div class="bet-total">{stateUrlDerived.social()?'TOTAL PLAY AMOUNT':'TOTAL PER SPIN'}: {numberToCurrencyString(stateBetDerived.betCost())}</div>{/if}
   <div class="bet-amount-grid" bind:this={grid} onscroll={checkMore}>
    {#each amounts as amount (amount)}<button type="button" class:selected={stateBet.betAmount===amount} aria-pressed={stateBet.betAmount===amount} onclick={()=>choose(amount)}>{numberToCurrencyString(amount)}</button>{/each}
   </div>
   <footer><span>{more?'SCROLL FOR MORE':''}</span><button type="button" class="bet-done" onclick={close}>DONE</button></footer>
  </div>
 </div>
{/if}
<style>
 /* 12-09 painted panel kit (game/panelKit.ts, house-rules D8): the circus popup frame, cream option tiles, the
    selected tile and DONE on the red faces. Dark words on cream, cream words on red. Every hover lights the part's
    own drawing, never a grey or white box. */
 .bet-layer{position:fixed;inset:0;pointer-events:none;font-family:'Nunito','Segoe UI',Arial,sans-serif;color:#2a1410}
 .bet-backdrop{position:absolute;inset:0;width:100%;height:100%;border:0;background:transparent;pointer-events:auto}
 .bet-panel{position:fixed;display:flex;flex-direction:column;box-sizing:border-box;pointer-events:auto;padding:6px 8px;border-style:solid;border-color:transparent;border-width:var(--hm-popup-w);border-image:var(--hm-popup);background:transparent;filter:drop-shadow(0 10px 22px #0008);overflow:hidden}
 header{display:flex;align-items:center;justify-content:space-between;gap:12px}h2{margin:0;font:400 21px/1.2 var(--gb-title-font,'Nunito'),'Segoe UI',Arial,sans-serif;color:#8a1c1c}.bet-close{border:0;color:#8a1c1c;background:transparent;font:700 28px/1 'Nunito','Segoe UI',Arial,sans-serif;cursor:pointer;min-width:36px;min-height:36px}
 .bet-close:hover{color:#d8262c}
 .bet-current{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:8px 0 12px;font-size:12px;font-weight:700;color:#6b3a2c}.bet-current strong{font-size:21px;color:#8a1c1c;font-variant-numeric:tabular-nums}.bet-total{font-size:12px;font-weight:700;color:#6b3a2c;margin:-4px 0 10px}
 .bet-amount-grid{position:relative;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;overflow-y:auto;min-height:90px;max-height:312px;overscroll-behavior:contain;touch-action:pan-y;scrollbar-width:thin;scrollbar-color:#c8242a #ead9b8;padding:2px 6px 2px 2px}
 .bet-amount-grid button{border-style:solid;border-color:transparent;border-width:var(--hm-tile-w);border-image:var(--hm-tile);background:transparent;color:#2a1410;min-height:52px;padding:3px 4px 1px;font:800 18px/1.2 'Nunito','Segoe UI',Arial,sans-serif;font-variant-numeric:tabular-nums;overflow-wrap:anywhere;cursor:pointer}
 .bet-amount-grid button.selected{border-image:var(--hm-tileSel);color:#fff4dc}.bet-amount-grid button:focus-visible,.bet-done:focus-visible{outline:2px solid #2a1410;outline-offset:2px}
 @media(hover:hover){.bet-amount-grid button:hover{filter:brightness(1.07) saturate(1.15);color:#8a1c1c}.bet-amount-grid button.selected:hover{color:#fff4dc}.bet-done:hover{border-image:var(--hm-ctaLit)}}
 footer{display:flex;justify-content:space-between;align-items:center;gap:16px;padding-top:12px;flex-shrink:0}footer span{font-size:10px;font-weight:700;letter-spacing:.5px;color:#6b3a2c}.bet-done{border-style:solid;border-color:transparent;border-width:var(--hm-cta-w);border-image:var(--hm-cta);background:transparent;padding:0 18px;color:#fff4dc;font:900 16px 'Nunito','Segoe UI',Arial,sans-serif;min-height:44px;cursor:pointer}
</style>
