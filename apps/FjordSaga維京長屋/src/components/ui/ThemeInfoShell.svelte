<script lang="ts">
 import { onMount,type Snippet } from 'svelte';
 import { base } from '$app/paths';
 import theme from '../../game/theme.json';
 type Props={title:string;kicker?:string;children:Snippet};const props:Props=$props();
 let shell:HTMLDivElement;let chapters=$state<{id:string;label:string}[]>([]);
 onMount(()=>{chapters=Array.from(shell.querySelectorAll<HTMLElement>('.wp-card h3,.wp-lines-title')).slice(0,12).map((node,i)=>{const id='chapter-'+i;node.closest('section')?.setAttribute('data-chapter',id);node.setAttribute('data-chapter',id);return{id,label:(node.textContent??'').trim()};});});
 const jump=(id:string)=>shell.querySelector<HTMLElement>(`[data-chapter="${id}"]`)?.scrollIntoView({block:'start',behavior:'smooth'});
 // 11-27 polish: the chapter row follows the reading (the chip of the section under the top edge is lit and
 // kept in view), and fades at an edge that still has chips beyond it — it used to be cut off with no hint
 let body:HTMLDivElement;let nav:HTMLElement|undefined=$state();let active=$state('');let navStart=$state(true);let navEnd=$state(false);
 const navEdges=()=>{if(!nav)return;navStart=nav.scrollLeft<4;navEnd=nav.scrollLeft+nav.clientWidth>=nav.scrollWidth-4;};
 const spy=()=>{if(!body)return;const top=body.getBoundingClientRect().top+48;let on=chapters[0]?.id??'';
  for(const c of chapters){const el=body.querySelector<HTMLElement>(`section[data-chapter="${c.id}"],[data-chapter="${c.id}"]`);if(el&&el.getBoundingClientRect().top<=top)on=c.id;}
  if(body.scrollTop+body.clientHeight>=body.scrollHeight-4&&chapters.length)on=chapters[chapters.length-1].id;
  if(on!==active){active=on;const chip=nav?.querySelector<HTMLElement>(`[data-for="${on}"]`);if(nav&&chip){const l=chip.offsetLeft-nav.offsetLeft,r=l+chip.offsetWidth;if(l<nav.scrollLeft+16)nav.scrollTo({left:l-16,behavior:'smooth'});else if(r>nav.scrollLeft+nav.clientWidth-16)nav.scrollTo({left:r-nav.clientWidth+16,behavior:'smooth'});}}};
 $effect(()=>{if(chapters.length){spy();navEdges();}});
</script>
<div class="theme-info" data-theme={theme.id} bind:this={shell} style={`--info-bg:${theme.panel};--info-card:${theme.card};--info-accent:${theme.accent};--info-text:${theme.text}`}>
 <header style:background-image={`linear-gradient(90deg,${theme.panel}f2,${theme.panel}a8),url('${base}/assets/entry/scene.jpg')`}>
  <img src={`${base}/assets/sprites/wildAlchemyScene/brand/logo.png`} alt={theme.name}/>
  <div><span>{props.kicker??theme.name}</span><h2>{props.title}</h2><i class="rule" aria-hidden="true"></i></div>
 </header>
 <!-- a row with a single chip (the pay table) is no navigation: only from two chapters up -->
 {#if chapters.length>1}<nav aria-label="Chapters" bind:this={nav} onscroll={navEdges} class:fade-l={!navStart} class:fade-r={!navEnd}>{#each chapters as chapter}<button data-for={chapter.id} class:on={active===chapter.id} aria-current={active===chapter.id?'true':undefined} onclick={()=>jump(chapter.id)}>{chapter.label}</button>{/each}</nav>{/if}
 <div class="info-body" bind:this={body} onscroll={spy}>{@render props.children()}</div>
</div>
<style>
 .theme-info{width:min(54rem,calc(100dvw - 24px));height:min(88dvh,58rem);display:flex;flex-direction:column;overflow:hidden;border:1px solid var(--info-accent);border-radius:14px;background:var(--info-bg);color:var(--info-text);font-family:var(--gb-body-font);box-shadow:0 20px 70px #0008}
 header{flex:none;min-height:112px;display:flex;align-items:center;gap:24px;padding:18px 70px 18px 24px;background-size:cover;background-position:center;box-sizing:border-box}header img{width:150px;max-height:70px;object-fit:contain}header span{color:var(--info-accent);font-size:11px;letter-spacing:.17em;text-transform:uppercase}h2{font-family:var(--hm-title-font);font-size:24px;line-height:1.2;margin:5px 0 0;color:var(--info-text)}nav{display:flex;flex:none;gap:8px;padding:10px 16px;overflow-x:auto;scrollbar-width:none;border-block:1px solid #fff2;background:#0002}nav::-webkit-scrollbar{display:none}nav button{flex:none;max-width:240px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;border:1px solid #fff3;border-radius:20px;background:transparent;color:var(--info-text);padding:8px 14px;font:600 12px var(--gb-body-font);cursor:pointer}nav button:hover,nav button:focus-visible{background:var(--info-accent);color:#241b14;outline:none}.info-body{flex:1;min-height:0;overflow:auto;overscroll-behavior:contain;scroll-behavior:smooth;padding:20px;scrollbar-color:var(--info-accent) var(--info-bg)}
 :global(.theme-info .wp-rules),:global(.theme-info .wp-paytable){width:100%!important;max-width:none!important;max-height:none!important;padding:0!important;overflow:visible!important;background:transparent!important;color:var(--info-text)!important;box-shadow:none!important;border:0!important;animation:none!important;box-sizing:border-box}
 :global(.theme-info .wp-card),:global(.theme-info .wp-row){background:var(--info-card)!important;border:1px solid #ffffff26!important;border-radius:10px;box-shadow:none!important;animation:none!important}
 :global(.theme-info .wp-card){padding:18px!important;scroll-margin-top:8px}
 :global(.theme-info p),:global(.theme-info li),:global(.theme-info td),:global(.theme-info .wp-control-text),:global(.theme-info .wp-symbol-name){color:var(--info-text)!important;font-size:14px!important;line-height:1.6!important}
 :global(.theme-info h3),:global(.theme-info th),:global(.theme-info em),:global(.theme-info .wp-control-name),:global(.theme-info .wp-special){color:var(--info-accent)!important;background:none!important;-webkit-text-fill-color:var(--info-accent)!important;filter:none!important;text-shadow:none!important;animation:none!important}
 :global(.theme-info .wp-pay-chip){background:#0002!important;border-color:#fff2!important;color:var(--info-text)!important}:global(.theme-info .wp-accent-bar){background:var(--info-accent)!important}:global(.theme-info .wp-note){color:var(--info-text)!important;opacity:.82}:global(.theme-info .wp-row:hover){transform:none!important}:global(.theme-info .wp-lines){grid-template-columns:repeat(auto-fit,minmax(76px,1fr))!important}
 /* ── 2026-11-26 polish: a framed panel in the game's material, a lit header with an ornament rule,
    symbol medallions in the pay table, chips that read count / pay, the WILD and the specials singled out ── */
 .theme-info{--frame:var(--info-accent);--frame2:#ffffff33;--panel-bg:linear-gradient(180deg,color-mix(in srgb,var(--info-bg) 92%,#fff) 0%,var(--info-bg) 22%,color-mix(in srgb,var(--info-bg) 88%,#000) 100%);background:var(--panel-bg);border:2px solid var(--frame);box-shadow:inset 0 0 0 5px #0006,inset 0 0 0 6px color-mix(in srgb,var(--frame2) 70%,transparent),0 24px 80px #000a}
 header{position:relative;border-bottom:1px solid color-mix(in srgb,var(--frame) 60%,transparent);box-shadow:0 10px 18px -12px #000c}
 header img{width:170px;filter:drop-shadow(0 3px 4px #000a)}
 h2{letter-spacing:.06em;text-shadow:0 2px 0 #0008}
 .rule{display:block;margin-top:8px;width:150px;height:2px;background:linear-gradient(90deg,var(--frame),transparent)}
 .rule::before{content:'';display:block;width:8px;height:8px;margin-top:-3px;transform:rotate(45deg);background:var(--frame);box-shadow:0 0 8px var(--frame)}
 nav button{transition:background .15s,color .15s,border-color .15s}
 nav button.on{background:color-mix(in srgb,var(--info-accent) 22%,transparent);border-color:var(--info-accent);color:var(--info-text)}
 nav.fade-r{-webkit-mask-image:linear-gradient(90deg,#000 calc(100% - 44px),transparent);mask-image:linear-gradient(90deg,#000 calc(100% - 44px),transparent)}
 nav.fade-l{-webkit-mask-image:linear-gradient(90deg,transparent,#000 44px);mask-image:linear-gradient(90deg,transparent,#000 44px)}
 nav.fade-l.fade-r{-webkit-mask-image:linear-gradient(90deg,transparent,#000 44px,#000 calc(100% - 44px),transparent);mask-image:linear-gradient(90deg,transparent,#000 44px,#000 calc(100% - 44px),transparent)}
 nav button:hover,nav button:focus-visible{box-shadow:0 0 12px color-mix(in srgb,var(--frame) 50%,transparent)}
 .info-body::-webkit-scrollbar{width:10px}.info-body::-webkit-scrollbar-track{background:#0004;border-radius:6px}.info-body::-webkit-scrollbar-thumb{background:linear-gradient(180deg,var(--frame),color-mix(in srgb,var(--frame) 60%,#000));border-radius:6px;border:2px solid #0006}
 :global(.theme-info .wp-card),:global(.theme-info .wp-row){background:linear-gradient(180deg,color-mix(in srgb,var(--info-card) 100%,#fff 4%),var(--info-card))!important;border:1px solid color-mix(in srgb,var(--frame) 40%,transparent)!important;box-shadow:inset 0 1px 0 #ffffff10,0 4px 10px #0005!important}
 :global(.theme-info .wp-card){position:relative}
 :global(.theme-info .wp-card h3),:global(.theme-info .wp-lines-title){font-family:var(--hm-title-font)!important;letter-spacing:.05em;display:flex;align-items:center;gap:10px}
 :global(.theme-info .wp-card h3::before),:global(.theme-info .wp-lines-title::before){content:'';flex:none;width:7px;height:7px;transform:rotate(45deg);background:var(--frame);box-shadow:0 0 6px var(--frame)}
 :global(.theme-info .wp-row){padding:10px 14px!important;transition:border-color .15s,background .15s}
 :global(.theme-info .wp-row:hover){border-color:var(--frame)!important}
 :global(.theme-info .wp-symbol-glow){width:3.9rem!important;height:3.9rem!important;border-radius:50%!important;display:grid!important;place-items:center;background:radial-gradient(circle at 50% 35%,#ffffff18,#0006 72%)!important;box-shadow:0 0 0 2px var(--frame),0 0 0 4px #0007,0 4px 10px #0008!important}
 :global(.theme-info .wp-symbol-glow img){width:3.3rem!important;height:3.3rem!important;object-fit:contain;border-radius:6px}
 :global(.theme-info .wp-symbol-name){font-family:var(--hm-title-font)!important;font-size:15px!important;letter-spacing:.03em}
 :global(.theme-info .wp-pay-chip){display:inline-flex!important;align-items:baseline;gap:3px;padding:6px 10px!important;border-radius:8px!important;background:#0005!important;border:1px solid color-mix(in srgb,var(--frame) 45%,transparent)!important;box-shadow:inset 0 1px 0 #ffffff12!important}
 :global(.theme-info .wp-pay-chip b){font-weight:600;opacity:.75;font-size:12px}
 :global(.theme-info .wp-pay-chip em){font-style:normal;font-weight:800;font-size:15px;color:var(--frame)!important;-webkit-text-fill-color:var(--frame)!important}
 :global(.theme-info .wp-grid > .wp-row:first-child){border:1px solid var(--frame)!important;box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--frame) 40%,transparent),0 0 18px color-mix(in srgb,var(--frame) 25%,transparent),0 4px 10px #0005!important}
 :global(.theme-info .wp-special){font-family:var(--hm-title-font)!important;letter-spacing:.04em}
 :global(.theme-info .wp-line){background:#0004!important;border:1px solid color-mix(in srgb,var(--frame) 30%,transparent)!important;border-radius:8px!important}
 :global(.theme-info .wp-cell.lit){background:var(--frame)!important;box-shadow:0 0 6px var(--frame)!important}
 /* the three materials */
 .theme-info[data-theme='fjord']{--frame:#c8973a;--frame2:#8a8f94;--panel-bg:repeating-linear-gradient(90deg,#ffffff04 0 2px,transparent 2px 10px),linear-gradient(180deg,#2f2318,#1c140d 30%,#140e09)}
 .theme-info[data-theme='gallery']{--frame:#d6ae55;--frame2:#f3dc9b;--panel-bg:linear-gradient(180deg,#1f3a30,#132a21 30%,#0d1d17);border-radius:6px}
 .theme-info[data-theme='gallery'] :global(.wp-card),.theme-info[data-theme='gallery'] :global(.wp-row){border-radius:4px!important}
 .theme-info[data-theme='spray']{--frame:#ff4f8b;--frame2:#2ec4e6;--panel-bg:linear-gradient(180deg,#23262e,#17191f 30%,#111317)}
 .theme-info[data-theme='spray'] .rule{background:linear-gradient(90deg,#ff4f8b,#ffd23f,#2ec4e6)}
 .theme-info[data-theme='spray'] :global(.wp-card){box-shadow:4px 4px 0 #ff4f8b55,0 4px 10px #0005!important}
 @media(max-width:600px){header{min-height:94px;gap:12px;padding:16px 58px 16px 16px}header img{width:100px}header span{font-size:9px}h2{font-size:20px}.info-body{padding:12px}:global(.theme-info .wp-card){padding:14px!important}nav{padding:8px 12px}.theme-info{height:88dvh}}
 @media(prefers-reduced-motion:reduce){.info-body{scroll-behavior:auto}}
 /* 11-27: the pay table in two columns on a wide panel (half the scrolling), each symbol medallion a size up;
    one column again on a phone */
 @media (min-width:760px){:global(.theme-info .wp-paytable .wp-grid){display:grid!important;grid-template-columns:1fr 1fr;gap:10px!important}:global(.theme-info .wp-paytable .wp-row){margin:0!important;flex-wrap:wrap;row-gap:8px}:global(.theme-info .wp-paytable .wp-pays){flex-wrap:wrap;justify-content:flex-end}}
 :global(.theme-info .wp-paytable .wp-symbol img){width:58px!important;height:58px!important}
</style>
