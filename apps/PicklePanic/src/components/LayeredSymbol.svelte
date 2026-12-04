<script lang="ts">
 import {onMount} from 'svelte';
 import {Container,Sprite,Graphics} from 'pixi-svelte';
 import {SYMBOL_LAYERS} from '../game/symbolLayers';
 import {SYMBOL_SIZE} from '../game/constants';
 import {getSymbolInfo} from '../game/utils';
 import {FRAME_ACTS} from '../game/symbolFrameAct';
 import {accessoryPose} from '../game/symbolAccessoryMotion';
 // flat: the symbol has a hand-drawn frame act (game/symbolFrameAct.ts) and its win IS that act: one sprite (the
 // resting art, or the drawing Symbol.svelte passes as actKey) under the root pop, never the part layers. The part
 // performance would be mid-pose (top bun 80-900 ms, the W mouth overlay 380-970 ms) when the ~0.65 s act ends.
 const props:{symbolName:string;symbolInfo:ReturnType<typeof getSymbolInfo>;mode:'win'|'land'|'idle';impact?:number;oncomplete?:()=>void;flat?:boolean;actKey?:string|null;actPop?:number}=$props();
 const act=$derived(props.flat?FRAME_ACTS[props.symbolName]:undefined);
 type Layer={name:string;key:string;pivot:readonly number[];box:readonly number[];polygon?:readonly(readonly number[])[]};
 const nameMap:Record<string,keyof typeof SYMBOL_LAYERS>={H1:'h1',H2:'h2',H3:'h3',H4:'h4',W:'w',S:'s',P:'p',L1:'l1_a',L2:'l2_k',L3:'l3_q',L4:'l4_j',L5:'l5_10'};
 const name=$derived(nameMap[props.symbolName]),spec=$derived(SYMBOL_LAYERS[name]);
 const layers=$derived(spec.layers as readonly Layer[]);
 const w=$derived(SYMBOL_SIZE*props.symbolInfo.sizeRatios.width),h=$derived(SYMBOL_SIZE*props.symbolInfo.sizeRatios.height);
 // idle = the win performance at IDLE_AMP, no pop out of the plate (idleLife.svelte.ts)
 const IDLE_AMP=.38;
 const duration=$derived(props.mode==='land'?240:1200);
 let t=$state(0);
 const clamp=(v:number)=>Math.max(0,Math.min(1,v));
 const pulse=(start:number,end:number)=>Math.sin(clamp((t-start)/(end-start))*Math.PI);
 const pose=(part:string,i:number)=>{
  const p=winPose(part,i);
  if(props.mode!=='idle')return p;
  return{dx:p.dx*IDLE_AMP,dy:p.dy*IDLE_AMP,rotation:p.rotation*IDLE_AMP,sx:1+(p.sx-1)*IDLE_AMP,sy:1+(p.sy-1)*IDLE_AMP};
 };
 const winPose=(part:string,i:number)=>{
  if(t>=duration||t<=0)return {dx:0,dy:0,rotation:0,sx:1,sy:1};
  if(props.mode==='land'){
   const weight=props.impact??1,delay=part==='body'?0:Math.min(60,40+i*4),p=clamp((t-delay)/(240-delay));
   const squash=Math.sin(p*Math.PI*2)*Math.exp(-p*3)*weight;
   return{dx:0,dy:part==='body'?0:-h*.025*weight*Math.sin(p*Math.PI),rotation:part==='flag'?squash*.12:0,sx:1+squash*.1,sy:1-squash*.14};
  }
  let dx=0,dy=0,rotation=0,sx=1,sy=1;
  if(name==='h1'){if(part.startsWith('pickle'))dy=-h*.13*pulse(130+i*50,780+i*50);if(part==='top_bun')dy=-h*.18*pulse(80,900);if(part==='cheese')sy=1+.14*pulse(210,810);}
  if(name==='h2'){if(part==='pickle'){dx=w*.05*Math.sin(clamp((t-100)/950)*Math.PI*2);rotation=.1*Math.sin(clamp((t-100)/950)*Math.PI*2);}if(part==='mustard')sy=1+.10*pulse(170,1050);}
  if(name==='h3'&&part.startsWith('ring')){dy=-h*.15*pulse(120+i*50,780+i*50);rotation=.35*pulse(120+i*50,780+i*50)*(i%2?1:-1);}
  if(name==='h4'&&part.startsWith('spear'))rotation=part==='spear_middle'?.22*Math.sin(clamp((t-140)/860)*Math.PI*2):(part==='spear_left'?-.22:.22)*pulse(140,1000);
  if(name==='w'){if(part==='head')dy=-h*.03*pulse(160,920);if(part==='glasses'){dy=-h*.03*pulse(200,960);rotation=.04*Math.sin(clamp((t-200)/760)*Math.PI*2);}if(part==='hat'){dy=-h*.045*pulse(230,990);rotation=.07*pulse(230,990);}}
  if(name==='s'){if(part==='clapper')rotation=.384*Math.sin(clamp((t-100)/900)*Math.PI*6)*Math.exp(-clamp((t-100)/900)*1.5);if(part==='flag')rotation=.15*Math.sin(clamp((t-150)/900)*Math.PI*6)*(1-clamp((t-150)/900));if(part==='paper'){dy=-h*.10*pulse(180,1000);rotation=-.13*pulse(180,1000);}}
  if(name==='p'){if(part==='lid')rotation=-.611*pulse(100,1040);if(part.startsWith('pickle'))dy=-h*.1*pulse(180+i*40,860+i*40);if(part==='liquid')sx=1+.04*pulse(200,1000);}
  if(name.startsWith('l'))return accessoryPose(name,part,t,w,h);
  return{dx,dy,rotation,sx,sy};
 };
 // Win pop (review 10-17, "Poor animations"): the parts moved but the symbol as a
 // whole never left its tile, so a win read as a twitch. It now swells out of the
 // plate with an overshoot, holds proud while the parts perform, and settles.
 const winScale=(ms:number)=>{if(ms<90)return 1-.06*(ms/90);if(ms<260){const p=(ms-90)/170;return .94+.30*Math.sin(p*Math.PI/2);}if(ms<420){const p=(ms-260)/160;return 1.24-.12*p;}if(ms<1000)return 1.12+.015*Math.sin((ms-420)/580*Math.PI*2);const p=Math.min(1,(ms-1000)/200);return 1.12-.12*p*p*(3-2*p);};
 const root=$derived.by(()=>{if(props.mode!=='win'||t>=1200)return{y:0,x:1,yScale:1};const anticip=t<80?t/80:t<160?1-(t-80)/80:0;const squash=name==='p'?.07*pulse(1000,1200):0;const k=winScale(t);return{y:h*.04*anticip,x:(1+squash)*k,yScale:(1-squash)*k};});
 onMount(()=>{let raf=0,prev=performance.now(),done=false;const finish=()=>{if(done)return;done=true;t=duration;props.oncomplete?.();};const tick=(now:number)=>{t=Math.min(duration,t+Math.min(60,now-prev));prev=now;if(t>=duration){finish();return;}raf=requestAnimationFrame(tick);};raf=requestAnimationFrame(tick);const timeout=setTimeout(finish,duration+500);return()=>{cancelAnimationFrame(raf);clearTimeout(timeout);};});
</script>
<Container y={root.y} scale={{x:root.x*(1+(props.actPop??0)),y:root.yScale*(1+(props.actPop??0))}}>
 {#if act}
  <!-- two sprites, exactly one visible (see SymbolSprite for why not one sprite with a swapped key) -->
  <Sprite key={props.symbolInfo.assetKey} anchor={.5} width={w} height={h} visible={!props.actKey}/>
  <Sprite key={props.actKey??act.keys[0]} anchor={{x:act.canvas.ax,y:act.canvas.ay}} width={w*act.canvas.w} height={h*act.canvas.h} visible={!!props.actKey}/>
 {:else if t<=0||t>=duration}
  <Sprite key={props.symbolInfo.assetKey} anchor={.5} width={w} height={h}/>
 {:else}
  {#if spec.underpaint}
   <Container>
    <Graphics isMask draw={g=>{g.clear();for(const layer of layers){if(layer.polygon)g.poly(layer.polygon.flatMap(p=>[(p[0]/512-.5)*w,(p[1]/512-.5)*h]));}g.fill(0xffffff);}}/>
    <Sprite key={`under_${name}`} anchor={.5} width={w} height={h}/>
   </Container>
  {/if}
  {#each layers as layer,i}
   {@const p=pose(layer.name,i)}
   <Container x={(layer.pivot[0]/512-.5)*w+p.dx} y={(layer.pivot[1]/512-.5)*h+p.dy} rotation={p.rotation} scale={{x:p.sx,y:p.sy}}>
    <Sprite key={layer.key} anchor={{x:(layer.pivot[0]-layer.box[0])/(layer.box[2]-layer.box[0]),y:(layer.pivot[1]-layer.box[1])/(layer.box[3]-layer.box[1])}} width={w*(layer.box[2]-layer.box[0])/512} height={h*(layer.box[3]-layer.box[1])/512}/>
    {#if name==='w'&&props.mode==='idle'&&layer.name==='glasses'&&t>=300&&t<430}<Sprite key='gbWEyesClosedV2' anchor={{x:layer.pivot[0]/512,y:layer.pivot[1]/512}} width={w} height={h}/>{/if}
    {#if name==='w'&&props.mode==='win'&&layer.name==='glasses'&&t>=80&&t<780}<Sprite key={t<210?'gbWEyesClosedV2':'gbWEyesWideV2'} anchor={{x:layer.pivot[0]/512,y:layer.pivot[1]/512}} width={w} height={h}/>{/if}
    {#if name==='w'&&props.mode==='win'&&layer.name==='mouth'&&t>=380&&t<970}<Sprite key={t<730?'gbWMouthGrinV2':'gbWMouthBiteV2'} anchor={{x:layer.pivot[0]/512,y:layer.pivot[1]/512}} width={w} height={h}/>{/if}
   </Container>
  {/each}
 {/if}
</Container>
