<script lang="ts">
 import { onMount } from 'svelte';
 import { assets } from '$app/paths';
 import { getContext } from '../game/context';
 import { BAR_FONT } from '../game/fonts';
 import { MAGNETIC_TITLE, magneticTitleAnchor, STARTUP_COVER_MS, STARTUP_ENTRY_MS, STARTUP_RELEASE_MS, startupEntryPose, TITLE_LETTER_SPACING } from '../game/startupMotion';
 import config from '../game/config';

 // Start screen after Hexblast's splash (official demo, 2026-11-24): the game's own backdrop blurred,
 // a centred title in a framed badge, a MAX WIN line, a row of feature symbols, then "press to continue".
 // The three feature cards are ours and borrow the competitor's chunky framed-badge look.
 type EntryPose=ReturnType<typeof startupEntryPose>;
 let { onloaded,onentry }: {onloaded:()=>void;onentry:(frame:EntryPose)=>void} = $props();
 const context=getContext();
 const art=(file:string)=>assets+'/assets/pulse/'+file+'.webp';
 const sparkTexture=assets+'/assets/pulse/effekseer/contact-spark.png';
 const sparkPaths=[
  {y:32,x:25,drift:-16,delay:0},
  {y:53,x:35,drift:12,delay:.18},
  {y:71,x:21,drift:19,delay:.08},
 ];
 const {trigger,spins,retrigger,retriggerSpins}=config.freeSpins;
 const maxWin=new Intl.NumberFormat('en-US').format(config.betModes.base.max_win);
 let progress=$state(0), phase=$state<'loading'|'ready'|'exit'>('loading'), reduced=$state(false);
 const titleWords=MAGNETIC_TITLE.split(' ');
 let first:HTMLSpanElement, second:HTMLSpanElement;
 let entryFrame=$state.raw<EntryPose>();
 let entryRaf=0;
 let measuring:CanvasRenderingContext2D|null=null;
 let origins=$state.raw<{x:number;y:number;size:number;spacing:number;stroke:number;color:string}[]>([]);
 const landing=$derived.by(()=>{
  if(!origins.length||!measuring)return;
  const meter=measuring;
  const layout=context.stateLayoutDerived.mainLayout();
  const title=magneticTitleAnchor(layout.width,context.stateGameDerived.boardLayout(),context.stateLayoutDerived.layoutType()==='portrait');
  const size=title.fontSize*layout.scale,spacing=TITLE_LETTER_SPACING*layout.scale;
  const x=layout.x+(title.x-layout.width*.5)*layout.scale;
  const y=layout.y+(title.y-layout.height*.5)*layout.scale;
  meter.font=`italic 1000 ${size}px ${BAR_FONT}`;
  const widths=titleWords.map(word=>meter.measureText(word).width+word.length*spacing);
  const gap=meter.measureText(' ').width+spacing;
  const start=x-(widths[0]+gap+widths[1])*.5;
  return {x:[start+widths[0]*.5,start+widths[0]+gap+widths[1]*.5],y,size,spacing,stroke:9*layout.scale};
 });
 const marks=$derived.by(()=>{
  const motion=entryFrame,to=landing;
  if(!motion||!to)return [];
  const t=motion.flight;
  return origins.map((from,i)=>{
   const mix=(a:number,b:number)=>a+(b-a)*t;
   return {x:mix(from.x,to.x[i]),y:mix(from.y,to.y)-Math.sin(Math.PI*t)*18,
    size:mix(from.size,to.size),spacing:mix(from.spacing,to.spacing),stroke:mix(from.stroke,to.stroke),color:from.color};
  });
 });

 onMount(()=>{
  const media=matchMedia('(prefers-reduced-motion: reduce)');
  const onMotion=()=>reduced=media.matches;
  onMotion();
  media.addEventListener('change',onMotion);
  window.addEventListener('keydown',keydown,true);
  const start=performance.now();
  let raf=0, completeAt=0;
  const tick=(now:number)=>{
   const loaded=context.stateApp.loaded;
   const limit=reduced?100:Math.min(100,(now-start)/24);
   const assetPercent=loaded?100:Math.min(94,context.stateApp.loadingProgress);
   progress=Math.max(progress,Math.min(assetPercent,limit));
   if(loaded&&progress>=100){
    if(!completeAt)completeAt=now;
    if(reduced||now-completeAt>=220){phase='ready';return;}
   }
   raf=requestAnimationFrame(tick);
  };
  raf=requestAnimationFrame(tick);
  return ()=>{
   cancelAnimationFrame(raf);
   cancelAnimationFrame(entryRaf);
   media.removeEventListener('change',onMotion);
   window.removeEventListener('keydown',keydown,true);
  };
 });

 function advance(){
  if(phase!=='ready')return;
  context.eventEmitter.broadcast({type:'soundUnlock'});
  context.eventEmitter.broadcast({type:'soundCue',cue:'ignite',turbo:false});
  if(reduced){onloaded();return;}
  measuring=document.createElement('canvas').getContext('2d');
  origins=[first,second].map(word=>{
   const {left,top,width,height}=word.getBoundingClientRect();
   const style=getComputedStyle(word);
   return {x:left+width*.5,y:top+height*.5,size:parseFloat(style.fontSize),
    spacing:parseFloat(style.letterSpacing)||0,stroke:parseFloat(style.webkitTextStrokeWidth)||0,color:style.color};
  });
  phase='exit';
  let start=performance.now(), covered=false;
  context.eventEmitter.broadcast({type:'soundCue',cue:'irisLock',turbo:false,rate:.94,level:.88,
   timing:{at:start+STARTUP_COVER_MS}});
  const reveal=(now:number)=>{
   if(!covered&&now-start>=STARTUP_COVER_MS){
    covered=true;
    // Keep the covered beat even if a frame arrives late.
    if(now-start>STARTUP_COVER_MS+18)start=now-STARTUP_COVER_MS;
    context.eventEmitter.broadcast({type:'soundCue',cue:'startupDoorOpen',turbo:false,
     timing:{at:start+STARTUP_RELEASE_MS}});
   }
   const elapsed=Math.min(STARTUP_ENTRY_MS,now-start);
   const frame=startupEntryPose(elapsed);
   entryFrame=frame;
   onentry(frame);
   if(elapsed<STARTUP_ENTRY_MS)entryRaf=requestAnimationFrame(reveal);
   else onloaded();
  };
  reveal(start);
 }

 function keydown(event:KeyboardEvent){
  if(event.altKey||event.ctrlKey||event.metaKey)return;
  const startKey=event.code==='Space'||event.key==='Enter';
  if((phase==='exit'&&startKey)||(event.shiftKey&&event.key!=='Tab')){
   event.preventDefault();
   event.stopPropagation();
   return;
  }
  if(phase!=='ready'||event.repeat||!startKey)return;
  if(event.target instanceof HTMLElement && event.target.closest('button,input,textarea,select,a[href],[contenteditable]'))return;
  event.preventDefault();
  event.stopPropagation();
  advance();
 }
</script>

<section class="startup" class:ready={phase!=='loading'} class:leaving={phase==='exit'} class:scene-open={entryFrame?.sceneOpen} lang="en" aria-label="Magnetic Pulse"
 style:--scene={'url("'+art('reactor-deck')+'")'}>
 <div class="scene" aria-hidden="true"></div>
 <div class="light left" aria-hidden="true"></div><div class="light right" aria-hidden="true"></div>
 <div class="cast" aria-hidden="true"><img src={art('operator-ready')} alt=""/></div>
 <div class="column">
  <div class="badge">
   <svg class="badge-frame" viewBox="0 0 520 250" aria-hidden="true" preserveAspectRatio="none">
    <defs>
     <linearGradient id="mp-plate" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a3f4c"/><stop offset="1" stop-color="#0c1824"/></linearGradient>
    </defs>
    <polygon class="plate" points="46,6 474,6 514,52 514,198 474,244 46,244 6,198 6,52"/>
    <polygon class="inner" points="54,20 466,20 500,58 500,192 466,230 54,230 20,192 20,58"/>
    <path class="arc warm" d="M70 214 A150 118 0 0 1 70 36"/>
    <path class="arc cold" d="M450 36 A150 118 0 0 1 450 214"/>
    <circle class="bolt" cx="46" cy="30" r="5"/><circle class="bolt" cx="474" cy="30" r="5"/>
    <circle class="bolt" cx="46" cy="220" r="5"/><circle class="bolt" cx="474" cy="220" r="5"/>
   </svg>
   <h1><span bind:this={first}>{titleWords[0]}</span> <em><span bind:this={second}>{titleWords[1]}</span></em></h1>
  </div>
  <p class="maxwin"><small>MAX<br/>WIN</small><strong>{maxWin}X</strong></p>
  {#if phase==='loading'}
   <div class="icons" aria-hidden="true">
    <img class="beacon" src={art('s')} alt=""/>
    <div class="core">
     <img class="coil warm" src={art('coil-warm')} alt=""/>
     <img class="coil cold" src={art('coil-cold')} alt=""/>
     <img class="lock" src={art('coil-lock')} alt=""/>
    </div>
    <img class="beacon right" src={art('s')} alt=""/>
   </div>
   <div class="charge" role="progressbar" aria-label="Charging reactor" aria-valuemin={0} aria-valuemax={100}
    aria-valuenow={Math.floor(progress)} style:--charge={progress+'%'}>
    <div class="bar"><i></i></div>
    <span>CHARGING REACTOR <b>{Math.floor(progress)}%</b></span>
   </div>
  {:else}
   <div class="brief">
    <article class="card copper">
     <div class="demo stack" aria-hidden="true">
      {#each [0,1,2,3,4,5,6,7] as tile}
       <div class="cell" style:--tick={tile}><img src={art('l1')} alt=""/></div>
      {/each}
     </div>
     <div class="copy">
      <h2>CASCADE WINS</h2>
      <p>Match <b>8 or more</b> of the same symbol anywhere. Winning symbols break apart and new ones drop in.</p>
     </div>
    </article>
    <article class="card steel">
     <div class="demo cross" aria-hidden="true">
      <img src={art('p')} alt=""/>
      <i class="ray warm"></i><i class="ray cold"></i>
      <div class="number"><img src={art('l2')} alt=""/><span>+2</span><span>+4</span></div>
     </div>
     <div class="copy">
      <h2>DOUBLE IMPACT</h2>
      <p>Two magnetic beams hitting the same symbol <b>double its value</b> before it flies to the multiplier.</p>
     </div>
    </article>
    <article class="card brass">
     <div class="demo beacon-demo" aria-hidden="true">
      <div class="scan"></div>
      <img src={art('s')} alt=""/>
      <b>+{retriggerSpins}</b>
     </div>
     <div class="copy">
      <h2>FREE SPINS</h2>
      <p><b>{trigger} beacons</b> award {spins} Free Spins. In the feature, {retrigger} beacons add {retriggerSpins} spins. The multiplier carries over.</p>
     </div>
    </article>
   </div>
  {/if}
 </div>
 {#if phase!=='loading'}
  <button class="accept" onclick={advance} disabled={phase==='exit'}>
   <span class="prompt">PRESS ANYWHERE TO CONTINUE</span>
  </button>
 {/if}
 {#if entryFrame}
  {@const frame=entryFrame}
  <div class="doors" aria-hidden="true" style:--travel={((1-frame.door)*101)+'%'} style:--seam={frame.seam}
   style:--spark={'url("'+sparkTexture+'")'}>
   {#each ['warm','cold'] as side}
    <div class="door {side}">
     {#if frame.sparks>0&&frame.sparks<1}
      {#each sparkPaths as path}
       {@const age=Math.max(0,(frame.sparks-path.delay)/(1-path.delay))}
       <span class="door-spark" style:top={path.y+'%'} style:opacity={Math.sin(Math.PI*age)*(1-age)}
        style:transform={`translate(${path.x*age}px,${path.drift*age}px) rotate(${path.drift*2}deg) scale(${1-age*.75})`}></span>
      {/each}
     {/if}
    </div>
   {/each}
  </div>
  <div class="wordmark-flight" aria-hidden="true" style:opacity={1-frame.title} style:--mix={frame.flight*100+'%'}
   style:--glint={frame.titleFlash*67+'%'}>
   {#each marks as word,i}
    <span class="flight-word" style:left={word.x+'px'} style:top={word.y+'px'} style:font-size={word.size+'px'}
     style:letter-spacing={word.spacing+'px'} style:--stroke={word.stroke+'px'} style:--before={word.color}>{titleWords[i]}</span>
   {/each}
  </div>
 {/if}
</section>

<style>
 .startup{position:fixed;inset:0;z-index:20;overflow:hidden;isolation:isolate;color:#ebf5f7;
  font-family:var(--gb-body-font,Arial,sans-serif);background:#0b2130}
 .scene{position:absolute;inset:-6px;z-index:-2;background:var(--scene) no-repeat center/cover;
  filter:blur(4px) brightness(.82) saturate(1.1);transition:filter .58s ease-out}
 .ready .scene{filter:blur(1px) brightness(.94) saturate(1.08)}
 .scene-open{background:transparent}
 .scene-open .scene,.scene-open .column,.scene-open .light,.scene-open .cast,.scene-open::before{visibility:hidden}
 .startup::before{content:"";position:absolute;inset:0;z-index:-1;
  background:radial-gradient(ellipse 67% 80% at 50% 46%,#06121e32,#030a147a 100%),linear-gradient(180deg,#030b1666,transparent 29%,transparent 66%,#030c18bf)}
 .light{position:absolute;width:31%;height:70%;top:13%;filter:blur(17px);animation:field-lamp 5s ease-in-out infinite alternate;pointer-events:none}
 .light.left{left:-14%;background:radial-gradient(ellipse,#ffb14266,transparent 65%)}
 .light.right{right:-14%;background:radial-gradient(ellipse,#18d9ff75,transparent 65%);animation-delay:-2.25s}
 .cast{position:absolute;right:1.5vw;bottom:0;height:min(70vh,620px);width:auto;pointer-events:none;
  filter:drop-shadow(8px 12px 12px #02070ccc);transition:height .5s ease-out,bottom .5s ease-out,opacity .4s ease-out}
 .cast img{display:block;width:auto;height:100%;transform-origin:50% 95%;animation:poster-in .58s ease-out both,breathe 4.6s .58s ease-in-out infinite}
 .column{position:relative;z-index:1;height:100%;display:flex;flex-direction:column;align-items:center;
  padding:clamp(14px,4.5vh,52px) 12px clamp(56px,9vh,90px);box-sizing:border-box}

 /* Title badge: octagonal plate with a warm coil arc on the left and a cold one on the right. */
 .badge{position:relative;display:grid;place-items:center;width:min(56vw,620px);aspect-ratio:520/250;flex:none;
  animation:badge-in .6s cubic-bezier(.2,.85,.28,1.15) both}
 .badge-frame{position:absolute;inset:0;width:100%;height:100%;overflow:visible;filter:drop-shadow(0 10px 16px #000b)}
 .plate{fill:url(#mp-plate);stroke:#05090f;stroke-width:6}
 .inner{fill:none;stroke:#6e8794;stroke-width:2;opacity:.55}
 .bolt{fill:#ffc361;stroke:#3a2410;stroke-width:2}
 .arc{fill:none;stroke-width:7;stroke-linecap:round;stroke-dasharray:60 340;animation:arc-run 2.8s linear infinite}
 .arc.warm{stroke:#ffae42;filter:drop-shadow(0 0 6px #ffae42)}
 .arc.cold{stroke:#5fe9ff;filter:drop-shadow(0 0 6px #5fe9ff);animation-delay:-1.4s}
 h1{position:relative;margin:0;text-align:center;color:#ffe4b1;
  font:italic 1000 clamp(30px,5.1vw,78px)/.92 var(--gb-display-font,Arial,sans-serif);letter-spacing:.02em;
  -webkit-text-stroke:.09em #0b1119;paint-order:stroke fill;text-shadow:0 5px 0 #0b1119,0 10px 22px #000c}
 h1 em{display:block;color:#ffae42;font-style:inherit;font-size:1.18em;animation:title-charge 6s 1s ease-in-out infinite}
 h1 span{display:inline-block}
 .maxwin{display:flex;align-items:center;gap:.4em;margin:clamp(6px,1.4vh,14px) 0 0;
  font:italic 1000 clamp(24px,3.4vw,50px)/1 var(--gb-display-font,Arial,sans-serif);
  color:#ffd76a;-webkit-text-stroke:.1em #2a1606;paint-order:stroke fill;text-shadow:0 4px 0 #2a1606}
 .maxwin small{font-size:.42em;line-height:.95;text-align:right;color:#ffe6a8}

 /* Feature symbols row: beacon, critical core, beacon. */
 .icons{display:flex;align-items:center;gap:clamp(10px,2vw,28px);margin-top:clamp(12px,3vh,34px)}
 .icons .beacon{width:clamp(54px,7vw,96px);filter:drop-shadow(0 6px 6px #000a);animation:icon-bob 2.4s ease-in-out infinite}
 .icons .beacon.right{animation-delay:-1.2s}
 .core{position:relative;width:clamp(78px,10vw,136px);aspect-ratio:1;filter:drop-shadow(0 0 18px #ffae4255)}
 .core img{position:absolute;inset:0;width:100%;height:100%}
 .core .warm{animation:coil-turn 6s linear infinite}
 .core .cold{animation:coil-turn 6s linear infinite reverse}
 .core .lock{inset:27%;width:46%;height:46%;animation:core-pulse 1.6s ease-in-out infinite}
 .charge{display:grid;justify-items:center;gap:8px;margin-top:clamp(14px,3vh,30px);width:min(46vw,420px)}
 .bar{width:100%;height:10px;border-radius:6px;background:#0b1824;border:2px solid #05090f;box-shadow:0 0 0 1px #5f7886;overflow:hidden}
 .bar i{display:block;height:100%;width:var(--charge);background:linear-gradient(90deg,#ffae42,#ffd88a 55%,#7cf0ff);box-shadow:0 0 12px #ffb74a}
 .charge span{font-size:clamp(11px,1.3vw,15px);font-weight:900;letter-spacing:.22em;color:#ffe2a6;text-shadow:0 2px 6px #000}
 .charge b{font-variant-numeric:tabular-nums;color:#fff}

 /* Cards in the competitor's framed-badge language: dark bevelled plate, cut corners, glowing rim. */
 .brief{margin-top:clamp(10px,2.4vh,26px);width:min(70vw,930px);margin-right:7vw;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:clamp(12px,1.7vw,22px)}
 .card{--accent:#ffc06c;--cut:16px;position:relative;min-width:0;display:grid;grid-template-rows:clamp(78px,17vh,152px) auto;text-align:center;
  padding:3px;background:#05090f;clip-path:polygon(var(--cut) 0,calc(100% - var(--cut)) 0,100% var(--cut),100% calc(100% - var(--cut)),calc(100% - var(--cut)) 100%,var(--cut) 100%,0 calc(100% - var(--cut)),0 var(--cut));
  filter:drop-shadow(0 12px 18px #000c);animation:deploy .46s cubic-bezier(.16,.83,.27,1.1) both}
 .card::before{content:"";position:absolute;inset:3px;z-index:-1;clip-path:inherit;
  background:linear-gradient(160deg,color-mix(in srgb,var(--accent) 26%,#203845),#0a1622 48%,#060e18);
  box-shadow:inset 0 0 0 2px color-mix(in srgb,var(--accent) 70%,transparent)}
 .card::after{content:"";position:absolute;left:10%;right:10%;top:3px;height:3px;background:var(--accent);box-shadow:0 0 12px var(--accent);border-radius:2px}
 .steel{--accent:#79f1ff;animation-delay:135ms}
 .brass{--accent:#ffdc79;animation-delay:270ms}
 .copy{padding:clamp(8px,1.6vw,22px) clamp(10px,1.6vw,22px) clamp(12px,2vw,24px)}
 .copy h2{margin:0 0 .4em;color:var(--accent);font:italic 1000 clamp(16px,2vw,28px)/1.05 var(--gb-display-font,Arial,sans-serif);letter-spacing:.04em;
  -webkit-text-stroke:.12em #05090f;paint-order:stroke fill;text-shadow:0 3px 0 #05090f}
 .copy p{margin:0;color:#d5e5ec;font-weight:700;font-size:clamp(12px,1.22vw,16px);line-height:1.4}
 .copy b{color:var(--accent)}
 .demo{position:relative;display:grid;place-content:center;min-width:0;overflow:hidden;
  background:radial-gradient(ellipse at 50% 70%,color-mix(in srgb,var(--accent) 22%,transparent),transparent 62%)}
 .stack{grid-template-columns:repeat(4,clamp(25px,5.2vw,52px));gap:4px}
 .cell{display:grid;place-items:center;aspect-ratio:1;background:#0e202d;border:1px solid #677783;border-radius:4px;
  animation:tile 8.4s calc(.4s + .043s * var(--tick)) infinite both}
 .cell img{width:87%}
 .cross>img{position:absolute;width:clamp(37px,6.6vw,90px);top:18%;left:8%;filter:drop-shadow(0 0 10px #ffab4066)}
 .number{place-self:center;position:relative;translate:15% 12%;display:grid;place-items:center;width:clamp(42px,6.6vw,80px);aspect-ratio:1;
  border:2px solid #75e5ee;border-radius:11px;color:#e1fdff;background:#0c1a28;font-size:clamp(18px,3.2vw,40px);font-weight:1000}
 .number span{grid-area:1/1;animation:first-hit 8.4s infinite}
 .number img{grid-area:1/1;width:79%;animation:target-in 8.4s infinite}
 .number span+span{color:#ffd3ff;animation-name:second-hit}
 .ray{position:absolute;background:#ffe0a2;height:2px;width:68%;top:52%;left:0;opacity:0;box-shadow:0 0 8px 2px #ffa84e;animation:beam 8.4s infinite}
 .ray.cold{left:54%;top:0;height:94%;width:2px;background:#d7fbff;box-shadow:0 0 7px 2px #39d3ff;animation-name:beam-cold}
 .beacon-demo img{width:clamp(62px,10vw,140px);z-index:1;filter:drop-shadow(0 0 20px #ffb85152);animation:beacon 8.4s infinite}
 .beacon-demo b{position:absolute;z-index:2;top:58%;left:60%;padding:2px 8px;border:1px solid #ffc365;
  background:#081826;border-radius:6px;color:#ffdb88;font-size:clamp(14px,2vw,24px)}
 .scan{position:absolute;inset:16% 25%;border:1px solid #ffb15b55;border-radius:50%;box-shadow:0 0 22px #ffa74847}
 .accept{position:absolute;inset:0;z-index:3;display:grid;align-content:end;justify-items:center;gap:clamp(5px,1.4vh,12px);
  padding:0 max(8px,env(safe-area-inset-right)) max(12px,calc(env(safe-area-inset-bottom) + 10px));
  background:transparent;color:#ffffff;border:0;cursor:pointer;font:italic 1000 clamp(14px,1.6vw,22px)/1.2 var(--gb-display-font,Arial,sans-serif);letter-spacing:.1em}
 .prompt{-webkit-text-stroke:.14em #05090f;paint-order:stroke fill;text-shadow:0 3px 0 #05090f;animation:accept-in .3s .32s both}
 .accept:focus-visible{outline:0}.accept:focus-visible .prompt,.accept:hover .prompt{color:#ffe4a4}
 .doors,.wordmark-flight{position:absolute;inset:0;pointer-events:none}
 .doors{z-index:5;overflow:hidden}
 .door{position:absolute;top:0;bottom:0;width:51%;--rim:#ffae53;--travel-dir:-1;
  background:linear-gradient(90deg,#0a1924,#192f3a 77%,#385460 95%,#172936 98%,#71888e 100%);
  transform:translateX(calc(var(--travel) * var(--travel-dir)));will-change:transform}
 .door::before{content:"";position:absolute;inset:2.5% 2.4% 2.5% 4%;border-block:1px solid #5a7281;border-right:2px solid #0a1520;
  background:repeating-linear-gradient(145deg,transparent 0 38px,#172833 39px,#151f2a 40px 44px,transparent 45px 94px);opacity:.7}
 .door::after{content:"";position:absolute;right:0;top:12%;bottom:12%;width:2px;
  background:linear-gradient(transparent,var(--rim) 22%,#f4faff 50%,var(--rim) 78%,transparent);
  box-shadow:-3px 0 8px 2px var(--rim),-9px 0 25px 5px color-mix(in srgb,var(--rim) 55%,transparent);
  opacity:var(--seam)}
 .door.warm{left:-.3%}
 .door.cold{right:-.3%;--rim:#61e9ff;transform:translateX(var(--travel)) scaleX(-1)}
 .door-spark{position:absolute;right:-12px;width:17px;height:10px;mask:var(--spark) center/contain no-repeat;
  background:linear-gradient(90deg,var(--rim),#effaff 58%,var(--rim))}
 .wordmark-flight{z-index:6}
 .flight-word{position:absolute;white-space:nowrap;transform:translate(-50%,-50%);color:color-mix(in srgb,var(--before),#ffcb6b var(--mix));
  font:italic 1000 1rem/.92 var(--gb-display-font,Arial,sans-serif);-webkit-text-stroke:var(--stroke) #111924;paint-order:stroke fill;
  text-shadow:0 .08em 0 #0b1119,0 .16em .24em #000b,0 0 .42em color-mix(in srgb,#ffc478 var(--glint),transparent)}
 .ready .cast{bottom:11vh;height:min(52vh,424px);right:calc(10px - min(52vh,424px) * .184)}
 .badge{transition:width .45s cubic-bezier(.3,.7,.25,1)}
 .ready .badge{width:min(40vw,460px);aspect-ratio:520/211}
 .leaving .brief,.leaving .maxwin,.leaving .prompt,.leaving .cast{transition:opacity .18s ease-out;opacity:0}
 .leaving .prompt{animation:none}
 .leaving .badge-frame{opacity:0;transform:scale(.93);transition:opacity .19s ease-out,transform .23s ease-out}
 .leaving .badge h1{visibility:hidden}

 @keyframes field-lamp{from{opacity:.25}to{opacity:.68}}
 @keyframes poster-in{from{opacity:0;translate:0 22px}to{opacity:1;translate:0 0}}
 @keyframes breathe{50%{transform:scale(1.014,1.022)}}
 @keyframes badge-in{from{opacity:0;transform:scale(.7) translateY(-18px)}to{opacity:1;transform:none}}
 @keyframes arc-run{to{stroke-dashoffset:-400}}
 @keyframes title-charge{0%,86%,100%{filter:none}90%{filter:brightness(1.45) drop-shadow(0 0 12px #ffae42)}94%{filter:brightness(1.2) drop-shadow(0 0 10px #5fe9ff)}}
 @keyframes icon-bob{50%{transform:translateY(-6px)}}
 @keyframes coil-turn{to{transform:rotate(360deg)}}
 @keyframes core-pulse{50%{transform:scale(1.08);filter:brightness(1.3)}}
 @keyframes deploy{from{opacity:0;transform:translateY(-16px) scaleY(.72);transform-origin:top}to{opacity:1;transform:none}}
 @keyframes tile{0%,9%,86%,100%{opacity:1;transform:none}15%{filter:brightness(1.8);transform:scale(1.09)}19%{opacity:.15;transform:scale(.7) translateY(5px)}30%{opacity:1;transform:none}}
 @keyframes first-hit{0%,37%,47%,100%{opacity:0}39%,43%{opacity:1}}
 @keyframes target-in{0%,35%,69%,100%{opacity:1}39%,65%{opacity:0}}
 @keyframes second-hit{0%,43%,68%,100%{opacity:0;transform:scale(.92)}46%{opacity:1;transform:scale(1.24)}57%{opacity:1;transform:scale(1)}}
 @keyframes beam{0%,36%,44%,100%{opacity:0}39%{opacity:.94}}
 @keyframes beam-cold{0%,43%,51%,100%{opacity:0}46%{opacity:.94}}
 @keyframes beacon{0%,69%,89%,100%{transform:none}76%{transform:translateY(-8px) scale(1.09);filter:drop-shadow(0 0 20px #ffc65f94)}}
 @keyframes accept-in{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}
 @media(max-aspect-ratio:6/5){
  .column{padding-top:clamp(12px,3vh,30px)}
  .badge,.ready .badge{width:min(88vw,520px)}
  .ready .badge{aspect-ratio:520/197}
  h1{font-size:clamp(28px,8.4vw,60px)}
  .cast{right:5%;bottom:0;height:min(34vh,335px)}
  .ready .cast{right:-3vw;bottom:3vh;height:min(21vh,170px)}
  .icons{margin-top:2vh}
  .charge{width:min(78vw,420px);text-align:center}
  .brief{width:min(92vw,560px);margin-right:0;gap:clamp(7px,1.4vh,13px);grid-template-columns:1fr}
  .card{--cut:12px;min-height:clamp(88px,14vh,160px);grid-template-columns:34% 66%;grid-template-rows:1fr;align-items:stretch;text-align:left}
  .copy{padding:clamp(8px,2.6vw,18px);align-content:center}
  .copy h2{font-size:clamp(15px,4.4vw,24px)} .copy p{font-size:clamp(12px,3.3vw,15px)}
  .stack{grid-template-columns:repeat(4,min(6vw,30px));gap:2px}
  .cross>img{left:3%;top:15%}
 }
 @media(max-aspect-ratio:6/5) and (max-height:700px){
  .card{min-height:78px}
  .copy{padding:7px 9px}
  .copy p{font-size:12px;line-height:1.28}
  .ready .cast{height:min(17vh,115px);bottom:4vh}
 }
 @media(min-aspect-ratio:6/5) and (max-height:490px){
  .column{padding-top:9px}
  .ready .badge{width:min(35vw,340px);aspect-ratio:520/171}
  h1{font-size:clamp(24px,3.7vw,48px)}
  .maxwin{font-size:clamp(20px,2.6vw,32px)}
  .brief{width:min(76vw,760px);margin-top:9px}
  .card{grid-template-rows:55px auto}
  .copy{padding:6px 8px 9px}
  .copy p{font-size:clamp(10px,1.44vw,13px);line-height:1.23}
  .stack{grid-template-columns:repeat(4,18px);gap:2px}
  .beacon-demo img{width:47px}
  .accept{gap:4px;padding-bottom:max(8px,env(safe-area-inset-bottom))}
  .ready .cast{right:-2vw;bottom:9vh;height:48vh}
 }
 @media(prefers-reduced-motion:reduce){
  *,*::before{animation:none!important;transition:none!important}
  .number span{opacity:0}.number span+span{opacity:1}
  .number img{opacity:0}
 }
</style>
