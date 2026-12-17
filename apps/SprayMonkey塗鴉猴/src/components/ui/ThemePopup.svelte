<script lang="ts">
 import { onMount,onDestroy,type Snippet } from 'svelte';
 import { stateUrlDerived } from 'state-shared';
 type Props={children:Snippet;zIndex:number;persistent?:boolean;onclose:()=>void;label?:string};
 const props:Props=$props();let dialog=$state<HTMLDivElement>();let closeButton=$state<HTMLButtonElement>();let previous:HTMLElement|null=null;
 const close=()=>{if(!props.persistent)props.onclose();};
 const key=(e:KeyboardEvent)=>{if(e.key==='Escape'){e.preventDefault();close();}if(e.key==='Tab'&&dialog){const nodes=Array.from(dialog.querySelectorAll<HTMLElement>('button,a[href],input,select,textarea,[tabindex="0"]')).filter(n=>!n.hasAttribute('disabled')&&n.getClientRects().length);if(!nodes.length)return;const first=nodes[0],last=nodes.at(-1)!;if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}}};
 onMount(()=>{previous=document.activeElement as HTMLElement;closeButton?.focus({preventScroll:true});});onDestroy(()=>previous?.focus({preventScroll:true}));
</script>
<svelte:window onkeydown={key}/>
<div class="theme-popup" style:z-index={props.zIndex}>
 <button class="dismiss" tabindex="-1" aria-label={stateUrlDerived.lang()==='zh'?'關閉':'Close'} onclick={close}></button>
 <div class="dialog" role="dialog" aria-modal="true" aria-label={props.label??'Game information'} bind:this={dialog}>
  {@render props.children()}
  {#if !props.persistent}<button class="close" bind:this={closeButton} aria-label={stateUrlDerived.lang()==='zh'?'關閉':'Close'} onclick={close}></button>{/if}
 </div>
</div>
<style>
 .theme-popup{position:fixed;inset:0;display:grid;place-items:center;padding:12px;box-sizing:border-box;background:#080909b8;backdrop-filter:blur(5px);font-family:var(--gb-body-font);touch-action:manipulation}
 .dismiss{position:absolute;inset:0;border:0;background:transparent;cursor:default}.dialog{position:relative;max-width:100%;max-height:100%;z-index:1}.close{position:absolute;inset-block-start:12px;inset-inline-end:12px;width:42px;height:42px;border:1px solid #fff5;border-radius:50%;background:#101719db;color:#fff;padding:0;cursor:pointer}
 /* 12-11：× 改用兩條 CSS 線畫在按鈕正中央（字形的 × 墨跡不在 em 框中心，看起來偏）*/
 .close::before,.close::after{content:'';position:absolute;left:50%;top:50%;width:18px;height:2.5px;border-radius:2px;background:currentColor;transform:translate(-50%,-50%) rotate(45deg)}.close::after{transform:translate(-50%,-50%) rotate(-45deg)}.close:hover,.close:focus-visible{background:#fff;color:#241b14;outline:2px solid #ecc254;outline-offset:2px}
</style>
