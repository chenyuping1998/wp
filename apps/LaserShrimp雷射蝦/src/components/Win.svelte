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
 import { ease } from '../game/motion';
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
   context.eventEmitter.broadcast({type:'soundCue',cue:'scoreSeal',turbo:false});
   timer=setTimeout(()=>finish(),260);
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
   const duration=stateBet.isTurbo?Math.max(1180,winLevelData.presentDuration*.74):winLevelData.presentDuration;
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
 const amountText=$derived(bookEventAmountToCurrencyString(value));

 function housing(g:PixiGraphics,size:number,color:number){
  g.clear();
  const w=size*.50,h=size*.193;
  g.poly(outline(w+9,h+9,37)).fill({color:0x050b18,alpha:.9}).stroke({color,width:3,alpha:.40});
  g.poly(outline(w,h,31)).fill(0x1b2229).stroke({color:0x05080c,width:8});
  g.poly(outline(w-2,h-2,29)).fill(0xbf824a).stroke({color:0xfce4a3,width:2});
  g.poly(outline(w-10,h-10,24)).fill(0x3a282a).stroke({color:0x4f3c36,width:4});
  g.poly(outline(w-17,h-17,19)).fill(0x143846).stroke({color:0x090f16,width:3});
  g.poly([-w+37,-h+19,w-37,-h+19,w-63,-h+46,-w+63,-h+46]).fill({color:0x468796,alpha:.32});
  g.moveTo(-w+41,-h+18).lineTo(w-41,-h+18).stroke({color:0xf9d687,width:2,alpha:.75});
  g.roundRect(-size*.375,-size*.016,size*.75,size*.138,10)
   .fill(0x081924).stroke({color:0x5d767d,width:2.3});
  g.moveTo(-size*.36,size*.105).lineTo(size*.36,size*.105).stroke({color,width:1.5,alpha:.6});
  for(const side of [-1,1]){
   for(const y of [-h+33,h-33]){
    const x=side*(w-30);
    g.circle(x,y,8).fill(0x101b21).stroke({color:0xdbaf71,width:2});
    g.moveTo(x-3,y+2).lineTo(x+3,y-2).stroke({color:0xdbaf71,width:1.8});
   }
   for(let i=0;i<4;i++){
    const x=side*(w-36-i*12);
    g.moveTo(x-4,13).lineTo(x+4,-13).stroke({color:0x070f1a,width:7,cap:'round'});
    g.moveTo(x-3,12).lineTo(x+3,-12).stroke({color,width:3,alpha:.62,cap:'round'});
   }
  }
  const socketY=-size*.206;
  g.circle(0,socketY,size*.101).fill(0x0b1928).stroke({color:0x0a0f14,width:6});
  g.circle(0,socketY,size*.096).stroke({color:0xffca81,width:3});
  g.circle(0,socketY,size*.084).stroke({color:0x9a7246,width:2});
 }

 function entryPulse(g:PixiGraphics,size:number,color:number,p:number){
  if(p>=1)return;
  const spread=ease(p);
  g.ellipse(0,-size*.206,size*(.10+.22*spread),size*(.10+.07*spread))
   .stroke({color,width:4*(1-spread)+1,alpha:.43*(1-spread)});
  for(let i=0;i<8;i++){
   const angle=i*Math.PI*.25;
   const x=Math.cos(angle)*size*(.11+spread*.16);
   const y=-size*.206+Math.sin(angle)*size*(.105+spread*.08);
   g.circle(x,y,4-2*spread).fill({color,alpha:.86*(1-spread)});
  }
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
  <Container label="Big win plaque" x={layout.width*.5} y={layout.height*.44} scale={.89+.11*(1-(1-entrance)**3)} alpha={Math.min(1,entrance*3)}>
   {@const size=width}
   {@const color=tint}
   {@const filled=final>0?value/final:progress}
   <Graphics draw={g=>entryPulse(g,size,color,Math.min(1,age/580))}/>
   <Graphics draw={g=>housing(g,size,color)}/>
   <Sprite key="emblemScore" y={-size*.206} anchor={.5} width={size*.161} height={size*.161} rotation={.18*(1-entrance)}/>
   <Graphics draw={g=>g.circle(0,-size*.206,size*.091).stroke({color,width:2.3,alpha:.28+.68*filled})}/>
   <Text y={-size*.067} anchor={.5} text={names[data.alias]??'BIG WIN'}
    style={{fontFamily:GAME_FONT,fontSize:size*.047,fontWeight:'900',letterSpacing:2,fill:color,stroke:{color:0x0a1017,width:3}}}/>
   <Text y={size*.054} anchor={.5} text={amountText}
    style={{fontFamily:GAME_FONT,fontSize:Math.min(size*.079,size*.99/amountText.length),fontWeight:'900',fill:0xffecb7,stroke:{color:0x0a1118,width:4}}}/>
   <Graphics draw={g=>gauge(g,size,color,filled)}/>
  </Container>
 </MainContainer>
 <PressToContinue onpress={()=>finish(true)}/>
{/if}
