<script lang="ts">
 import { onMount } from 'svelte';
 import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
 import { getContext } from '../game/context';
 import { sceneMotion } from '../game/sceneMotion.svelte';
 import { GAME_FONT } from '../game/fonts';
 import { FRAME, stageFrame } from '../game/stageLayout';
 import { barShapes } from './ui/mummyBarGeometry';
 // The life that stands against the UI, in main-layout units: the studio sign
 // (the mode light; FreeSpinCounter lines its ticket up under it) and the pigeon
 // walking the floor above the bet bar. Everything drawn on the plate itself
 // moves in SceneLife (Background.svelte).
 const c=getContext();const l=$derived(c.stateLayoutDerived.mainLayout());const free=$derived(c.stateGame.gameType==='freegame');
 let t=$state(0),kickAt=-1000,kickStrength=0;let kickDuration=100;let raf=0;
 c.eventEmitter.subscribeOnMount({boardFrameImpact:({strength,kind})=>{
  if((strength??1)<=0)return; const now=performance.now(),next=Math.min(1.8,strength??1);
  kickStrength=now-kickAt<32?Math.max(kickStrength,next):next;kickAt=now;
  kickDuration=kind==='upgrade'?150:kind==='win'?125:100;
  performance.mark('staticshift:impact:'+ (kind??'landing'));
 }});
 onMount(()=>{const started=performance.now();const tick=(now:number)=>{
  t=(now-started)/1000;const k=(now-kickAt)/kickDuration;
  // A sharp downward hit, two descending shelves, then a clean rest. Never random x jitter.
  const envelope=k<0||k>=1?0:k<.38?1:k<.70?.33:.10;
  sceneMotion.y=envelope*l.height*.0107*kickStrength;
  raf=requestAnimationFrame(tick);
 };raf=requestAnimationFrame(tick);return()=>{cancelAnimationFrame(raf);sceneMotion.y=0;};});

 // The pigeon's floor, from the real layout (2026-11-13). It used to walk at
 // 0.91 of the layout height in the left 4-17%, which ran behind the Buy Bonus
 // tile in the base game, and was switched off with the sign below 1.3 (so a
 // phone had nothing moving at all). Landscape: just above the Buy tile's top,
 // from the screen edge to the tile's right side. Portrait: the floor between
 // the screen edge and the Spin disc, above the tile and the disc, kept under
 // the board frame (shrunk if the gap is tight).
 const PIGEON={w:84,h:70};
 const floor=$derived.by(()=>{
  const canvas=c.stateLayoutDerived.canvasSizes(),standard=c.stateLayoutDerived.mainLayoutStandard();
  const layoutType=c.stateLayoutDerived.layoutType();
  const f=stageFrame({canvas,main:l,standard,layoutType}),bar=barShapes(canvas,standard);
  const b=c.stateGameDerived.boardLayout();
  const frameLeft=b.x-FRAME.left*b.scale,frameBottom=b.y+FRAME.bottom*b.scale;
  const spin=bar.discs[0];
  if(layoutType==='portrait'){
   const y=f.my(Math.min(bar.buy.y0,spin.y-spin.r)-4);
   const room=y-frameBottom-6;
   const k=Math.max(.45,Math.min(1,room/PIGEON.h));
   return {y,x0:f.mx(14)+PIGEON.w*k*.5,x1:f.mx(spin.x-spin.r-12)-PIGEON.w*k*.5,k};
  }
  const y=f.my(bar.buy.y0-4);
  const x1=Math.min(f.mx(bar.buy.x1),frameLeft-16)-PIGEON.w*.5;
  return {y,x0:f.mx(14)+PIGEON.w*.5,x1,k:1};
 });
 // Three drawn poses since 2026-11-13 (stand / walk / peck, drawn facing right):
 // it stands, walks left, pecks at the floor twice, walks back. Same 16.2 s path.
 const POSE={stand:{key:'ssPigeonStand',w:76,h:70},walk:{key:'ssPigeonWalk',w:89,h:64},peck:{key:'ssPigeonPeck',w:85.5,h:47.5}};
 const bird=$derived.by(()=>{const p=t%16.2;const {x0,x1,y,k}=floor;let u=1,face=1,pose:keyof typeof POSE='stand';
 if(p>3.5&&p<7.8){u=1-(p-3.5)/4.3;pose='walk';}
 else if(p>=7.8&&p<13.2){u=0;if(p>=9.6&&p<12.6)pose=((p-9.6)%1.5)<.75?'peck':'stand';}
 else if(p>=13.2){u=(p-13.2)/3;face=-1;pose='walk';}
 const walking=pose==='walk';
 return{x:x0+(x1-x0)*u,y:y-(walking?Math.abs(Math.sin(t*19))*3*k:0),r:walking?Math.sin(t*19)*.035:0,face,k,pose:POSE[pose]};});
 const sign=$derived(free?0xb8d080:(t%6<.35?0xe7aa53:0x82c9cf));
</script>
{#if l.width/l.height>1.3}
 <Container x={l.width*.105} y={l.height*.19}>
  <Graphics draw={(g)=>{g.clear();g.poly([-93,-38,95,-35,91,35,-90,38]).fill(0x15191f).stroke({width:3,color:0x535e88});}}/>
  <Text anchor={0.5} y={-10} text={free?'ON AIR':'STATIC'} style={{fontFamily:GAME_FONT,fontSize:28,fill:sign}}/>
  <Text anchor={0.5} y={17} text={free?'AFTER HOURS':'89.4 FM'} style={{fontFamily:GAME_FONT,fontSize:14,fill:0xe5e2d6}}/>
 </Container>
{/if}
{#if floor.x1-floor.x0>PIGEON.w*floor.k*.6}
 <Container x={bird.x} y={bird.y} rotation={bird.r} scale={{x:-bird.face*bird.k,y:bird.k}}><Sprite key={bird.pose.key} anchor={{x:.5,y:1}} width={bird.pose.w} height={bird.pose.h}/></Container>
{/if}
