<script lang="ts" module>
 import type { WinLevelData } from '../game/winLevelMap';
 export type EmitterEventWin = {type:'winShow'} | {type:'winHide'} |
  {type:'winUpdate';amount:number;winLevelData:WinLevelData};
</script>

<script lang="ts">
 import { onDestroy } from 'svelte';
 import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
 import type { Graphics as PixiGraphics } from 'pixi.js';
 import { MainContainer, CanvasSizeRectangle } from 'components-layout';
 import { stateBet } from 'state-shared';
 import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
 import { getContext } from '../game/context';
 import { GAME_FONT } from '../game/fonts';
 import PressToContinue from './PressToContinue.svelte';

 const context=getContext();
 let show=$state(false),value=$state(0),progress=$state(0),age=$state(0);
 let data=$state<WinLevelData>();
 let final=$state(0);
 let raf=0,timer:ReturnType<typeof setTimeout>|undefined;
 let done:(()=>void)|undefined;
 let settled=false;
 let audio:AbortController|undefined;
 const finish=(lock=false)=>{
  if(!done)return;
  cancelAnimationFrame(raf);
  clearTimeout(timer);
  audio?.abort();
  audio=undefined;
  value=final;
  progress=1;
  age=Math.max(age,280);
  if(lock&&!settled){
   settled=true;
   context.eventEmitter.broadcast({type:'soundCue',cue:'winCountLock',turbo:false});
   timer=setTimeout(()=>finish(),stateBet.isTurbo?110:175);
   return;
  }
  const resolve=done;
  done=undefined;
  resolve();
 };

 context.eventEmitter.subscribeOnMount({
  winShow:()=>show=true,
  winHide:()=>{show=false;finish();},
  winUpdate:async ({amount,winLevelData})=>{
   finish();
   data=winLevelData;
   final=amount;
   settled=false;
   value=progress=age=0;
   const duration=stateBet.isTurbo?Math.max(850,winLevelData.presentDuration*.55):winLevelData.presentDuration;
   audio=new AbortController();
   context.eventEmitter.broadcast({type:'soundWinCount',duration,signal:audio.signal});
   await new Promise<void>(resolve=>{
    done=resolve;
    const start=performance.now();
    const tick=(now:number)=>{
     age=now-start;
     progress=Math.min(1,age/duration);
     value=Math.round(final*(1-(1-progress)**2));
     if(progress<1)raf=requestAnimationFrame(tick);
     else finish(true);
    };
    raf=requestAnimationFrame(tick);
    timer=setTimeout(()=>finish(true),duration+120);
   });
  },
 });
 onDestroy(()=>finish());

 const layout=$derived(context.stateLayoutDerived.mainLayout());
 const width=$derived(Math.min(860,layout.width*.90));
 const entrance=$derived(Math.min(1,age/280));
 const tiers:Record<string,number>={big:0xffc461,superwin:0x69dce9,mega:0x8ccfff,epic:0xf3b0ef,max:0xffe4a1};
 const tint=$derived(tiers[data?.alias??'big']??tiers.big);
 const names:Record<string,string>={big:'BIG WIN',superwin:'SUPER WIN',mega:'MEGA WIN',epic:'EPIC WIN',max:'MAX WIN'};
 const outline=(w:number,h:number,cut:number)=>[-w+cut,-h,w-cut,-h,w,-h+cut,w,h-cut,w-cut,h,-w+cut,h,-w,h-cut,-w,-h+cut];

 function housing(g:PixiGraphics,size:number){
  g.clear();
  const w=size*.50,h=size*.193;
  g.poly(outline(w,h,25)).fill(0x0a0e13).stroke({color:0x05080c,width:8});
  g.poly(outline(w-3,h-3,23)).fill(0x8c7043);
  g.poly(outline(w-7,h-7,20)).fill(0x414247).stroke({color:0xa7874b,width:1.4});
  g.poly(outline(w-12,h-12,17)).fill(0x202f37).stroke({color:0x090f16,width:3});
  g.moveTo(-w+27,-h+12).lineTo(w-27,-h+12).stroke({color:0xd5bb7c,width:1.5,alpha:.75});
  g.roundRect(-size*.375,-size*.016,size*.75,size*.138,10)
   .fill(0x0a171f).stroke({color:0x738b91,width:1.35});
  g.moveTo(-size*.36,size*.105).lineTo(size*.36,size*.105).stroke({color:0x365055,width:1.3});
  for(const side of [-1,1]){
   for(const y of [-h+22,h-22]){
    const x=side*(w-23);
    g.circle(x,y,5).fill(0x101b21).stroke({color:0xb29c6c,width:1.4});
    g.moveTo(x-2.5,y+1.4).lineTo(x+2.5,y-1.4).stroke({color:0xb29c6c,width:1.1});
   }
   for(let i=0;i<3;i++){
    const x=side*(w-31-i*7);
    g.moveTo(x-2,12).lineTo(x+2,-10).stroke({color:0x101c23,width:4,cap:'round'});
    g.moveTo(x-1,10).lineTo(x+3,-8).stroke({color:0x647178,width:1,cap:'round'});
   }
  }
  const socketY=-size*.206;
  g.circle(0,socketY,size*.090).fill(0x111d23).stroke({color:0x0a0f14,width:6});
  g.circle(0,socketY,size*.082).stroke({color:0xaf925b,width:3});
 }

 function gauge(g:PixiGraphics,size:number,color:number,fill:number){
  g.clear();
  const sections=18;
  const gap=size*.039;
  for(let i=0;i<sections;i++){
   const x=(i-(sections-1)/2)*gap;
   const level=Math.min(1,Math.max(0,fill*sections-i));
   const y=size*.145;
   g.roundRect(x-gap*.40,y,gap*.80,6,2).fill(0x0d1920);
   if(level>0)g.roundRect(x-gap*.40,y,gap*.80,6,2).fill({color,alpha:.18+.76*level});
  }
 }
</script>

{#if show&&data}
 <CanvasSizeRectangle backgroundColor={0x091221} backgroundAlpha={.67}/>
 <MainContainer>
  <Container x={layout.width*.5} y={layout.height*.44} scale={.89+.11*(1-(1-entrance)**3)} alpha={Math.min(1,entrance*3)}>
   {@const size=width}
   {@const color=tint}
   {@const filled=final>0?value/final:progress}
   <Graphics draw={g=>housing(g,size)}/>
   <Sprite key="coilWarm" y={-size*.206} anchor={.5} width={size*.141} height={size*.141} rotation={.40*(1-entrance)}/>
   <Sprite key="coilCold" y={-size*.206} anchor={.5} width={size*.141} height={size*.141} rotation={-.40*(1-entrance)}/>
   <Sprite key="coilLock" y={-size*.206} anchor={.5} width={size*.064} height={size*.064}/>
   <Graphics draw={g=>g.circle(0,-size*.206,size*.091).stroke({color,width:2.3,alpha:.28+.68*filled})}/>
   <Text y={-size*.067} anchor={.5} text={names[data.alias]??'BIG WIN'}
    style={{fontFamily:GAME_FONT,fontSize:size*.047,fontWeight:'900',letterSpacing:2,fill:color,stroke:{color:0x0a1017,width:3}}}/>
   <Text y={size*.054} anchor={.5} text={bookEventAmountToCurrencyString(value)}
    style={{fontFamily:GAME_FONT,fontSize:size*.079,fontWeight:'900',fill:0xffecb7,stroke:{color:0x0a1118,width:4}}}/>
   <Graphics draw={g=>gauge(g,size,color,filled)}/>
  </Container>
 </MainContainer>
 <PressToContinue onpress={()=>finish(true)}/>
{/if}
