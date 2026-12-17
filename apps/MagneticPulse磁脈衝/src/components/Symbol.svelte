<script lang="ts">
 import { getContext as getSvelteContext, untrack } from 'svelte';
 import { Sprite, Container, Graphics } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { stateBet } from 'state-shared';
 import { SYMBOL_SIZE } from '../game/constants';
 import { getSymbolInfo } from '../game/utils';
 import { getContext } from '../game/context';
 import type { RawSymbol, SymbolName, SymbolState } from '../game/types';
 import { clamp01, reelLandingLight, SYMBOL_IDLE_CLOCK, symbolLandingPose, symbolLandProgress, symbolLandTime, symbolMechanics, type SymbolLandWindow } from '../game/symbolMotion';
 import { symbolWinDuration, symbolWinPose, type SymbolWinWindow } from '../game/symbolWinMotion';
 import { drawSymbolWin } from '../game/symbolWinFx';
 import { drawBevelGlints, SYMBOL_SURFACE } from '../game/symbolSurface';
 import SymbolLever from './SymbolLever.svelte';
 import SymbolCore from './SymbolCore.svelte';
 import SymbolClamp from './SymbolClamp.svelte';

 const props:{x?:number;y?:number;state:SymbolState;rawSymbol:RawSymbol;oncomplete?:()=>void;blur?:number;loop?:boolean;idleSeed?:number;winWindow?:SymbolWinWindow;landWindow?:SymbolLandWindow;reelLanding?:boolean}=$props();
 const info=$derived(getSymbolInfo({rawSymbol:props.rawSymbol,state:props.state}));
 const context=getContext();
 const name=$derived(props.rawSymbol.name);
 const winning=$derived(props.state==='win');
 const landing=$derived(props.state==='land');
 const resting=$derived(props.state==='static'||props.state==='postWinStatic'||landing);
 const idleClock=getSvelteContext<(()=>number|null)|undefined>(SYMBOL_IDLE_CLOCK);
 const idleAge=$derived(resting?idleClock?.():null);
 const heavy=$derived(name==='S'||name==='P'||name.startsWith('H'));
 const still={tilt:0,detail:0,power:0};
 let progress=$state(0);
 let winEntry=$state.raw(still);
 let reelLanding=$state(false);
 let carriedLand=$state(1);
 $effect(()=>{
  if(props.state!=='land'&&props.state!=='win'){progress=0;return;}
  const kind=props.rawSymbol.name;
  const win=props.state==='win';
  if(!win)reelLanding=untrack(()=>props.reelLanding??false);
  const duration=win?symbolWinDuration(kind,props.winWindow?.turbo??stateBet.isTurbo):symbolLandTime(props.landWindow?.turbo??stateBet.isTurbo,kind);
  const now=performance.now();
  const previous=props.landWindow;
  const start=win?(props.winWindow?.at??now):(previous?.at??now);
  progress=0;
  carriedLand=win&&previous?symbolLandProgress(kind,previous,now):1;
  if(win)winEntry=untrack(()=>{
   const elapsed=idleClock?.();
   return elapsed==null?still:symbolMechanics(kind,elapsed,props.idleSeed??0,previous?symbolLandProgress(kind,previous,now):0);
  });
  let frame=0,finished=false;
  const finish=()=>{
   if(finished)return;
   finished=true;
   props.oncomplete?.();
  };
  const step=()=>{
   const sampledAt=performance.now();
   progress=clamp01((sampledAt-start)/duration);
   if(win&&previous)carriedLand=symbolLandProgress(kind,previous,sampledAt);
   if(progress<1)frame=requestAnimationFrame(step);
   else finish();
  };
  frame=requestAnimationFrame(step);
  const timeout=setTimeout(finish,Math.max(0,start-now)+duration+90);
  return()=>{cancelAnimationFrame(frame);clearTimeout(timeout);};
 });
 const winPose=$derived(symbolWinPose(name,winning?progress:0));
 const footfall=$derived(symbolLandingPose(name,landing?progress:0,landing&&reelLanding));
 const reelGlow=$derived(landing&&reelLanding?reelLandingLight(progress):0);
 const carried=$derived(symbolLandingPose(name,carriedLand,props.landWindow?.reel));
 const carryWeight=$derived(1-clamp01(progress/.23));
 const dy=$derived(winning?winPose.y+carried.y*carryWeight:footfall.y);
 const sx=$derived(winning?winPose.sx+(carried.scaleX-1)*carryWeight:footfall.scaleX);
 const sy=$derived(winning?winPose.sy+(carried.scaleY-1)*carryWeight:footfall.scaleY);
 const size=$derived(SYMBOL_SIZE*info.sizeRatios.width);
 const axis=$derived(context.stateGame.pulseAxis);
 const powered=$derived(name==='P'&&axis!==null);
 const mechanics=$derived(idleAge==null?still:symbolMechanics(name,idleAge,props.idleSeed??0,landing?progress:0));
 const winBlend=$derived(1-clamp01(progress/.18));
 const detail=$derived(winning?winPose.detail+(name==='H3'?winEntry.detail:name==='L1'?0:winEntry.detail*winBlend):mechanics.detail);
 const energy=$derived(winning?Math.max(winPose.energy,winEntry.power*winBlend):mechanics.power);
 const landingDirection=$derived((props.idleSeed??0)%2===0?1:-1);
 const symbolRotation=$derived(winning?winPose.turn+(name==='H4'?winEntry.detail:winEntry.tilt*winBlend):
  (name==='H4'?mechanics.detail:mechanics.tilt)+footfall.turn*landingDirection);
 const outerTurn=$derived(-.09+(winning?winEntry.detail*.66+winPose.detail+winPose.turn:detail*.66+footfall.turn*landingDirection));

 function drawEnergy(g:PixiGraphics,kind:SymbolName,width:number,energy:number,phase:number){
  g.clear();
  const unit=width*.01;
  const color=kind==='H1'||kind==='L3'||kind==='S'?0xffc265:kind==='L4'?0xf192ff:0x78eeff;
  let x=0,y=0,rx=11,ry=10;
  switch(kind){
   case 'H2':x=-4;y=6;rx=12;ry=7;break;
   case 'H4':rx=9;ry=9;break;
   case 'L1':x=(phase-.5)*23;rx=8;ry=4;break;
   case 'L2':rx=10;ry=10;break;
   case 'L3':x=25;y=3;rx=5;ry=13;break;
   case 'L4':x=-14;rx=8;ry=9;break;
   case 'S':y=5;rx=13;ry=13;break;
  }
  for(let i=0;i<3;i++){
   g.ellipse(x*unit,y*unit,(rx+i*4)*unit,(ry+i*3)*unit)
    .fill({color,alpha:energy*(.44-i*.108)});
  }
  if(kind==='S'){
   for(const direction of [-1,1]){
    const start=direction===1?-.68:Math.PI-.68;
    const arc=(19+12*Math.sqrt(energy))*unit;
    g.moveTo(Math.cos(start)*arc,y*unit+Math.sin(start)*arc)
     .arc(0,y*unit,arc,start,start+1.36)
     .stroke({color,width:1.8,alpha:energy*.63});
   }
  }
  if(kind==='L1')g.moveTo((x-6)*unit,y*unit).lineTo((x+6)*unit,y*unit)
   .stroke({color:0xeeffff,width:1.8*unit,alpha:energy*.77,cap:'round'});
  if(kind==='P'){
   for(const side of [-1,1]){
    const glow=side===1?0xabf3ff:0xffb267;
    const pos=side*19*unit;
    g.ellipse(pos,side*11*unit,9*unit,5*unit).fill({color:glow,alpha:energy*.41});
    g.ellipse(pos,side*11*unit,13*unit,8*unit).stroke({color:glow,width:1.3,alpha:energy*.34});
   }
  }
 }

 function landingLight(g:PixiGraphics,kind:SymbolName,width:number,t:number,lift:number,impact:number,showSparks:boolean,bloom:number){
  const weight=showSparks?1:.54;
  const shock=clamp01(t*17)*(1-clamp01(t/.41));
  const radius=width*(.20+.28*clamp01(t/.50));
  const bottom=width*.34;
  const tint=kind==='S'||kind==='H1'||kind==='H2'||kind==='L3'?0xffc579:0x70e9ff;
  g.ellipse(0,bottom,width*.31-lift*.30,width*.061).fill({color:0x03090f,alpha:.24*(1-t)});
  if(bloom>.02){
   const span=width*(.23+.10*t);
   g.ellipse(0,bottom-2,span*1.27,7).fill({color:tint,alpha:bloom*.17});
   g.ellipse(0,bottom-1,span,3.8).fill({color:tint,alpha:bloom*.34});
   g.moveTo(-span*.59,bottom-1).lineTo(span*.59,bottom-1)
    .stroke({color:0xfff4e4,width:2,alpha:bloom*.74,cap:'round'});
  }
  if(impact>.02){
   g.ellipse(0,bottom,width*.20,2+3*impact).fill({color:tint,alpha:.56*impact*weight});
   g.moveTo(-width*.105,bottom).lineTo(width*.105,bottom)
    .stroke({color:0xfff8e0,width:1.5,alpha:.69*impact*weight,cap:'round'});
  }
  g.ellipse(0,bottom,radius,5+t*8).stroke({color:tint,width:2.4,alpha:shock*.65*weight});
  if(showSparks&&shock>.025){
   for(const side of [-1,1]){
    const x=side*radius*.89;
    g.moveTo(x,bottom+1).lineTo(x+side*(6+t*11),bottom-3-t*8)
     .stroke({color:tint,width:1.35,alpha:shock*.77});
   }
  }
 }

 function mountShadow(g:PixiGraphics,width:number,lift:number,solid:boolean){
  g.clear();
  const separation=clamp01(lift/21);
  const floor=width*(solid?.33:.20);
  const span=width*(solid?.33:.27);
  g.ellipse(2+separation*3,floor,span+separation*5,width*.088)
   .fill({color:0x091521,alpha:.58-.30*separation});
  g.ellipse(1,floor-1,span*.68,width*.047).fill({color:0x050c13,alpha:.56-.36*separation});
 }
</script>

{#if props.state!=='explosion'}
 {#if resting||winning}
  {@const width=size}
  {@const lift=Math.max(0,-dy)}
  {@const solid=heavy}
  <Graphics x={props.x??0} y={props.y??0} draw={g=>mountShadow(g,width,lift,solid)}/>
 {/if}
 {#if landing&&idleAge!=null}
  {@const kind=name}
  {@const width=size}
  {@const t=progress}
  {@const lift=Math.max(0,-dy)}
  {@const impact=footfall.impact}
  {@const showSparks=heavy}
  {@const bloom=reelGlow}
  <Graphics x={props.x??0} y={props.y??0} draw={g=>landingLight(g,kind,width,t,lift,impact,showSparks,bloom)}/>
 {/if}
 <Container x={(props.x??0)+(winning?winPose.x+carried.x*carryWeight*landingDirection:footfall.x*landingDirection)}
  y={(props.y??0)+dy} scale={{x:sx,y:sy}} rotation={winning?carried.turn*carryWeight*landingDirection:0}>
  {#if props.state==='spin'&&(props.blur??0)>.02}
   {@const smear=props.blur??0}
   <Sprite key={info.assetKey} anchor={.5} width={size*.94} height={size*(1+smear*.26)}
    y={-smear*11} alpha={smear*.21}/>
  {/if}
  {#if name==='H1'&&detail>.023}
   <Container rotation={symbolRotation}>
    <SymbolCore {size} opening={detail} {energy}/>
   </Container>
  {:else if name==='H3'}
   <Sprite key="gyroInner" anchor={.5} width={size*.81} height={size*.81} rotation={-detail}/>
   <Sprite key="gyroBall" anchor={.5} width={size*.28} height={size*.28}/>
   <Sprite key="gyroOuter" anchor={.5} width={size} height={size} y={size*.02}
    rotation={outerTurn}/>
  {:else if name==='P'}
   <Sprite key="coilWarm" anchor={.5} width={size*(axis==='warm'?1.13:1)} height={size*(axis==='warm'?1.13:1)} rotation={axis==='warm'?-.13:detail}/>
   <Sprite key="coilCold" anchor={.5} width={size*(axis==='cold'?1.13:1)} height={size*(axis==='cold'?1.13:1)} rotation={axis==='cold'?.13:-detail}/>
   <Sprite key="coilLock" anchor={.5} width={size*(powered?.50:.46)} height={size*(powered?.50:.46)}/>
  {:else if name==='H2'&&Math.abs(detail)>.013}
   <Container rotation={symbolRotation}><SymbolLever {size} turn={detail}/></Container>
  {:else if name==='L3'&&detail>.025}
   <Container rotation={symbolRotation}>
    <SymbolClamp {size} pressure={detail}/>
   </Container>
  {:else}
   <Sprite key={info.assetKey} anchor={.5} width={size} height={size} rotation={symbolRotation}/>
  {/if}
  {#if props.state!=='spin'&&(!(name==='H1'&&detail>.12)||reelGlow>.02)}
   {@const kind=name}
   {@const width=size}
   {@const reflection=Math.min(1,energy)}
   {@const sweep=landing||winning?progress:undefined}
   {@const bloom=reelGlow}
   <Graphics rotation={kind==='H3'?outerTurn:kind==='P'?0:symbolRotation}
    blendMode="add" draw={g=>drawBevelGlints(g,kind,width,reflection,sweep,bloom)}/>
   {#if bloom>.1&&heavy}
    {@const [gx,gy,dx,dy]=SYMBOL_SURFACE[kind].glints[0]}
    {@const sparkSize=width*(.12+bloom*.07)}
    <Container rotation={kind==='H3'?outerTurn:kind==='P'?0:symbolRotation}>
     <Sprite key="contactSpark" anchor={.5} x={width*(gx+dx*.52)} y={width*(gy+dy*.52)}
      width={sparkSize} height={sparkSize} alpha={bloom*.63} blendMode="add"/>
    </Container>
   {/if}
  {/if}
  {#if winning&&energy>.015}
   {@const kind=name}
   {@const width=size}
   {@const t=progress}
   {@const look=winPose}
   <Graphics blendMode="add" draw={g=>drawSymbolWin(g,kind,width,t,look)}/>
  {:else if mechanics.power>.015}
   {@const kind=name}
   {@const width=size}
   {@const {power,detail}=mechanics}
   <Graphics blendMode="add" draw={g=>drawEnergy(g,kind,width,power,detail)}/>
  {/if}
 </Container>
{/if}
