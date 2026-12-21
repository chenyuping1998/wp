import {onMount} from 'svelte';import {getContextApp} from 'pixi-svelte';
export const dimensions=$state({width:1422,height:800});export const stateUrlDerived={lang:()=> 'en'};
export const stateBet=$state({isTurbo:false});export const stateBetDerived={timeScale:()=>stateBet.isTurbo?2:1};
export const stateGame=$state({gameType:'basegame',winLitCells:null as string[]|null});
const listeners=new Set<Record<string,(e:any)=>any>>();
export const eventEmitter={subscribeOnMount:(handlers:any)=>onMount(()=>{listeners.add(handlers);return()=>listeners.delete(handlers);}),broadcast:(event:any)=>{for(const h of listeners)h[event.type]?.(event);},broadcastAsync:async(event:any)=>{await Promise.all([...listeners].map(h=>h[event.type]?.(event)));}};
export const getContext=()=>({...getContextApp(),eventEmitter,stateLayoutDerived:{mainLayout:()=>dimensions,canvasSizes:()=>dimensions},stateGameDerived:{boardLayout:()=>({x:dimensions.width/2,y:dimensions.height*.52,scale:Math.min(dimensions.width*(dimensions.width<dimensions.height?.94:.78)/660,dimensions.height*.77/660),pivot:{x:295,y:295},width:590,height:590})}});
export const bookEventAmountToCurrencyString=(amount:number)=>'$'+(amount/100).toFixed(2);
