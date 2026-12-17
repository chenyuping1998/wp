<script lang="ts">
 import {Popup} from 'components-shared';
 import {zIndex} from 'constants-shared/zIndex';
 import {stateModal,LEGAL_NOTICE} from 'state-shared';
 import {createGameInfo} from '../../game/gameInfo';
 import './pulse-panel.css';

 // Layout after Putt Monkey's info page: a hero card with the headline numbers, jump chips,
 // a three-step quick guide, then the full rule cards. Few words up front; the complete rules
 // stay below so nothing has to be guessed.
 const data=createGameInfo();
 const table=$derived(stateModal.modal?.name==='payTable');
 const visible=$derived(table||stateModal.modal?.name==='gameRules');
 const close=()=>stateModal.modal=null;
 let body=$state<HTMLDivElement>();
 const jump=(id:string)=>{
  const target=body?.querySelector<HTMLElement>('#'+id);
  if(body&&target)body.scrollTo({top:target.offsetTop-body.offsetTop-6,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
 };
</script>

{#if visible}
 <Popup zIndex={zIndex.modal} onclose={close}>
  <article class="game-info pulse-panel" role="dialog" aria-modal="true" aria-label={data.title+' '+data.navLabel}>
   <header class="panel-header"><h1>{data.title}</h1><button class="panel-close" aria-label={data.closeLabel} onclick={close}>×</button></header>
   <nav class="tabs" aria-label={data.navLabel}>
    <button aria-pressed={!table} onclick={()=>stateModal.modal={name:'gameRules'}}>{data.rulesLabel}</button>
    <button aria-pressed={table} onclick={()=>stateModal.modal={name:'payTable'}}>{data.tableLabel}</button>
   </nav>
   <div class="info-body p-scroll" bind:this={body}>
    {#if table}
     <div class="table-scroll"><table class="symbol-table">
      <thead><tr><th>{data.symbolLabel}</th>{#each data.tierLabels as tier}<th>{tier}</th>{/each}</tr></thead>
      <tbody>{#each data.symbols as symbol}<tr><th><span class="icon"><img src={symbol.src} alt=""/></span>{symbol.label}</th>{#each symbol.values as value}<td>{value}×</td>{/each}</tr>{/each}</tbody>
     </table></div>
     <p class="note">{data.multipleNote}</p>
    {:else}
     <div class="hero" style:background-image={`url('${data.hero.bg}')`}>
      <div class="hero-text">
       <strong>{data.title}</strong>
       <span>{data.hero.tagline}</span>
      </div>
      <img class="hero-cast" src={data.hero.cast} alt="" aria-hidden="true"/>
      <ul class="stamps">
       <li><b>{data.board}</b><span>{data.boardLabel}</span></li>
       <li><b>{data.rtp}</b><span>RTP</span></li>
       <li class="max"><b>{data.max}</b><span>{data.maxLabel}</span></li>
      </ul>
     </div>

     <nav class="jump" aria-label={data.jumpLabel}>
      {#each data.sections as rule,i (rule.title)}
       <button type="button" onclick={()=>jump('gi-rule-'+i)}><span>{i+1}</span>{rule.title}</button>
      {/each}
      <button type="button" onclick={()=>jump('gi-modes')}><span>{data.sections.length+1}</span>{data.modesLabel}</button>
     </nav>

     <section class="quick" aria-label={data.quickLabel}>
      <h2 class="kicker">{data.quickLabel}</h2>
      <ol>
       {#each data.quick as step,i (step.title)}
        <li style:--d={`${i*.08}s`}>
         <span class="step-no">{i+1}</span>
         <img src={step.src} alt=""/>
         <h3>{step.title}</h3>
         <p>{step.text}</p>
        </li>
       {/each}
      </ol>
     </section>

     <div class="rules">
      {#each data.sections as rule,i (rule.title)}
       <section class="rule" id={'gi-rule-'+i}>
        {#if rule.src}<span class="icon"><img src={rule.src} alt=""/></span>{/if}
        <div>
         <h2><span class="rule-no">{i+1}</span>{rule.title}</h2>
         <p>{rule.body}</p>
         {#if data.chips[i]}
          <ul class="chips" aria-hidden="true">
           {#each data.chips[i] as chip (chip.label)}<li style:--c={chip.color}>{chip.label}</li>{/each}
          </ul>
         {/if}
         {#if rule.example}
          <div class="meter-example" aria-label={rule.example}>
           <span>(1 + 2 + <b>4</b>)</span><span>× 3</span><span aria-hidden="true">→</span><strong>×21</strong>
          </div>
         {/if}
        </div>
       </section>
      {/each}
     </div>
     <h2 class="kicker" id="gi-modes">{data.modesLabel}</h2>
     <div class="table-scroll"><table class="mode-table">
      <thead><tr><th>{data.modeLabel}</th><th>{data.entryLabel}</th></tr></thead>
      <tbody>{#each data.modes as mode}<tr><th>{mode.label}{#if mode.detail}<small>{mode.detail}</small>{/if}</th><td>{mode.entry}×</td></tr>{/each}</tbody>
     </table></div>
    {/if}
    <footer>{LEGAL_NOTICE}</footer>
   </div>
  </article>
 </Popup>
{/if}

<style>
 .game-info{display:none;width:min(620px,calc(100vw - 24px));max-height:92dvh;flex-direction:column;padding:14px 16px 12px;overflow:hidden}
 :global(.top-layer)>.game-info{display:flex}
 :global(.pop-up-wrap:has(.game-info) .close-button-wrap){display:none}
 /* Segmented tabs. */
 .tabs{display:grid;grid-template-columns:1fr 1fr;gap:3px;margin:10px 0 2px;padding:3px;border-radius:9px;background:#0000004d;box-shadow:inset 0 0 0 1px var(--p-rail)}
 .tabs button{border:0;border-radius:7px;background:transparent;color:var(--p-muted);padding:7px 10px;font:800 13px Nunito,Arial,sans-serif;letter-spacing:.06em;text-transform:uppercase;cursor:pointer;transition:background .15s,color .15s}
 .tabs button:hover{color:var(--p-text)}
 .tabs button[aria-pressed='true']{background:linear-gradient(180deg,var(--p-accent-hi),var(--p-accent));color:var(--p-accent-ink);box-shadow:0 2px 0 #00000059}
 .info-body{position:relative;min-height:0;padding:10px 2px 0;display:grid;gap:12px;align-content:start;
  mask-image:linear-gradient(transparent,#000 10px,#000 calc(100% - 14px),transparent)}

 /* Hero card: game art, title, character, headline numbers. */
 .hero{position:relative;overflow:hidden;min-height:150px;padding:16px 16px 0;border-radius:12px;background-size:cover;background-position:30% 45%;
  box-shadow:inset 0 0 0 1px var(--p-rail),0 5px 0 #00000059;text-align:left}
 .hero::before{content:"";position:absolute;inset:0;background:linear-gradient(100deg,var(--p-bg2) 8%,color-mix(in srgb,var(--p-bg2) 70%,transparent) 48%,transparent 78%)}
 .hero-text{position:relative;display:grid;gap:4px;max-width:62%}
 .hero-text strong{font:italic 1000 clamp(24px,6vw,34px)/1 Nunito,Arial,sans-serif;color:var(--p-accent);letter-spacing:.02em;
  -webkit-text-stroke:.1em #00000099;paint-order:stroke fill;text-shadow:0 3px 0 #000a}
 .hero-text span{font-size:11px;font-weight:900;letter-spacing:.2em;text-transform:uppercase;color:var(--p-second)}
 .hero-cast{position:absolute;right:-6px;bottom:42px;height:150px;width:auto;filter:drop-shadow(4px 6px 0 #0007);
  animation:cast-in .55s cubic-bezier(.34,1.5,.64,1) .1s both}
 .stamps{position:relative;list-style:none;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:18px -16px 0;padding:8px 10px;
  background:color-mix(in srgb,var(--p-bg2) 88%,transparent);border-top:1px solid var(--p-rail)}
 .stamps li{display:grid;justify-items:center;padding:3px 2px;border-radius:6px;box-shadow:inset 0 0 0 1px #ffffff14}
 .stamps b{font-size:clamp(14px,3.6vw,18px);font-weight:900;color:var(--p-text);white-space:nowrap;font-variant-numeric:tabular-nums}
 .stamps span{font-size:9.5px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:var(--p-muted)}
 .stamps .max{box-shadow:inset 0 0 0 1px var(--p-accent)}
 .stamps .max b{color:var(--p-accent)}

 /* Jump chips. */
 .jump{display:flex;flex-wrap:wrap;gap:6px}
 .jump button{display:inline-flex;align-items:center;gap:6px;padding:4px 11px 4px 4px;border:0;border-radius:999px;background:var(--p-card-hi);color:var(--p-text);
  font:800 12px Nunito,Arial,sans-serif;cursor:pointer;box-shadow:inset 0 0 0 1px var(--p-rail),0 2px 0 #00000059;transition:transform .12s,box-shadow .12s}
 .jump button:hover{transform:translateY(-2px);box-shadow:inset 0 0 0 1px var(--p-accent),0 4px 0 #00000059}
 .jump button span{display:grid;place-items:center;width:20px;height:20px;border-radius:50%;background:var(--p-accent);color:var(--p-accent-ink);font-size:11px;font-weight:900}

 /* Quick guide: three steps, big art, one line each. */
 .kicker{margin:2px 0 0;color:var(--p-accent);font-size:11.5px;font-weight:900;letter-spacing:.16em;text-transform:uppercase}
 .quick{display:grid;gap:8px}
 .quick ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
 .quick li{position:relative;display:grid;justify-items:center;align-content:start;gap:4px;padding:12px 8px 11px;border-radius:10px;text-align:center;
  background:linear-gradient(180deg,var(--p-card-hi),var(--p-card));box-shadow:inset 0 0 0 1px var(--p-rail),0 4px 0 #00000040;animation:step-in .4s ease-out var(--d) both}
 .step-no{position:absolute;left:7px;top:7px;display:grid;place-items:center;width:22px;height:22px;border-radius:50%;background:var(--p-second);color:var(--p-bg2);font-size:12px;font-weight:900}
 .quick img{width:62px;height:62px;object-fit:contain;filter:drop-shadow(0 4px 3px #000a)}
 .quick h3{margin:2px 0 0;font-size:14px;font-weight:900;color:var(--p-text)}
 .quick p{font-size:11.5px;line-height:1.35}

 /* Full rule cards. */
 .rules{display:grid;gap:7px}
 .rule{display:flex;align-items:flex-start;gap:11px;border-radius:10px;background:var(--p-card);padding:10px 11px;box-shadow:inset 0 0 0 1px var(--p-rail);scroll-margin-top:8px}
 .icon{flex:none;display:grid;place-items:center;width:42px;height:42px;border-radius:9px;background:radial-gradient(circle at 50% 35%,var(--p-card-hi),#00000059);box-shadow:inset 0 0 0 1px var(--p-rail)}
 .icon img{width:36px;height:36px;object-fit:contain}
 h2{display:flex;align-items:center;gap:6px;margin:0 0 3px;font-size:14.5px;line-height:1.25;color:var(--p-second)}
 .rule-no{display:grid;place-items:center;width:18px;height:18px;border-radius:50%;box-shadow:inset 0 0 0 1px var(--p-second);font-size:10.5px;font-weight:900}
 p,footer,small{color:var(--p-muted);margin:0;font-size:12.5px;line-height:1.45}
 .chips{list-style:none;display:flex;flex-wrap:wrap;gap:5px;margin:7px 0 0;padding:0}
 .chips li{display:inline-flex;align-items:center;gap:5px;padding:2px 9px 2px 6px;border-radius:999px;background:#00000059;color:var(--c);font-size:11.5px;font-weight:900;box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--c) 55%,transparent)}
 .chips li::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--c);box-shadow:0 0 6px var(--c)}
 .meter-example{display:flex;align-items:center;gap:5px;flex-wrap:wrap;margin-top:7px;font-size:12px;line-height:1.2;font-variant-numeric:tabular-nums}
 .meter-example span,.meter-example strong{padding:3px 7px;border-radius:5px;background:#00000040;color:var(--p-muted)}
 .meter-example b{color:var(--p-accent)}
 .meter-example strong{box-shadow:inset 0 0 0 1px var(--p-second);color:var(--p-second)}

 /* Tables. */
 .table-scroll{overflow:auto;border-radius:10px;box-shadow:inset 0 0 0 1px var(--p-rail)}
 table{width:100%;border-collapse:collapse;font-size:13px}
 th,td{padding:6px 9px;text-align:center;white-space:nowrap}
 tbody tr:nth-child(odd){background:#ffffff08}
 tbody tr+tr{border-top:1px solid #ffffff0f}
 thead th{background:var(--p-card-hi);color:var(--p-second);font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;border-bottom:1px solid var(--p-rail)}
 th:first-child{text-align:left;white-space:normal}
 tbody th{font-weight:800;color:var(--p-text);display:flex;align-items:center;gap:8px}
 th small{display:block;font-weight:600;font-size:11px}
 td{color:var(--p-accent);font-variant-numeric:tabular-nums;font-weight:900}
 .symbol-table .icon{width:38px;height:38px}
 .mode-table tbody th{display:block}
 footer{margin:4px 0 4px;padding-top:9px;border-top:1px solid var(--p-rail);font-size:10.5px;line-height:1.35}

 @keyframes cast-in{from{opacity:0;transform:translateY(18px) scale(.9)}to{opacity:1;transform:none}}
 @keyframes step-in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
 @media(max-width:480px){
  .game-info{padding:11px}
  .hero{min-height:132px;padding:12px 12px 0}
  .hero-cast{height:116px;bottom:44px}
  .stamps{margin:14px -12px 0}
  .quick ol{grid-template-columns:1fr}
  .quick li{grid-template-columns:52px 1fr;justify-items:start;align-items:center;text-align:left;column-gap:10px;padding:9px 10px}
  .quick li img{grid-row:1/3;width:50px;height:50px}
  .quick li h3,.quick li p{grid-column:2}
  .step-no{left:auto;right:8px}
  .icon{width:34px;height:34px}.icon img{width:28px;height:28px}
  th,td{padding:5px 6px}
 }
 @media(prefers-reduced-motion:reduce){.hero-cast,.quick li{animation:none}.jump button{transition:none}}
</style>
