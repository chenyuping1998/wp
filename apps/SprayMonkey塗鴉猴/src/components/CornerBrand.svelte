<script lang="ts">
 import {Container,Sprite} from 'pixi-svelte';
 import {onDestroy} from 'svelte';
 import {boardKick} from '../game/boardKick.svelte';
 import {brandHandoff} from '../game/brandHandoff.svelte';
 import symbolManifest from '../game/artBriefSymbols.json';
 import {stateUi} from 'state-shared';
 import {getContext} from '../game/context';
 import {housingRect} from '../game/cornerLogo';
 import {hudLayout} from '../game/hudLayout';
 import {castLogoObstacle} from '../game/castLogoObstacle.svelte';
 import {pickCornerBrand,projectSceneObjects,type Rect} from '../game/BrandPlacement';
 import exclusions from '../game/brandExclusions.json';
 const context=getContext();
 const canvas=$derived(context.stateLayoutDerived.canvasSizes());
 const mode=$derived(context.stateGame.gameType==='freegame'?'fg':'mg');
 const obstacles=$derived.by(()=>{
  const h=housingRect(context);const hard:Rect[]=[{x:h.left,y:h.top,width:h.right-h.left,height:h.bottom-h.top},{x:0,y:0,width:100,height:30}];
  if(castLogoObstacle.box)hard.push(castLogoObstacle.box);
  if(stateUi.freeSpinCounterShow){
   const main=context.stateLayoutDerived.mainLayout(),hud=hudLayout(context);
   const boxes=[hud.flask,hud.points,hud.counter,{x:hud.ladder.x,y:hud.ladder.y,width:hud.ladder.width,height:hud.ladder.rungHeight+hud.ladder.pitch*4}];
   for(const b of boxes)hard.push({x:main.x+(b.x-main.width*main.anchor)*main.scale,y:main.y+(b.y-main.height*main.anchor)*main.scale,width:b.width*main.scale,height:b.height*main.scale});
  }
  return hard;
 });
 const position=$derived(pickCornerBrand(canvas,exclusions.ink,obstacles,projectSceneObjects(canvas,exclusions[mode]),exclusions.preferred[mode] as 'left'|'right'));
 // where the entry page's logo flies to (brandHandoff)
 $effect(()=>{brandHandoff.rect=position?{x:position.x,y:position.y,width:position.width,height:position.height}:null;});
 // 2026-11-27 (user: more motion everywhere): the corner logo was a still picture. It now acts briefly
 // every 10-15 s and when the board's big moments land (boardKick.bigAt: a 3+ WILD haul, a trigger),
 // then rests — each game its own act:
 //   spray    a sticker slapped on the wall: squash, stretch, wobble on its bottom edge
 //   gallery  a sign on a chain: a damped swing from its top
 //   fjord    the carved runes light up: a cold glow swells through the letters and fades, the
 //            plank lifting a hair
 const THEME=(symbolManifest as {theme?:string}).theme??'spray';
 const PIVOT=THEME==='gallery'?{x:.5,y:0}:THEME==='fjord'?{x:.5,y:.5}:{x:.5,y:1};
 const ACT_S=THEME==='gallery'?2.2:THEME==='fjord'?1.6:0.9;
 let t=$state(-1);let raf=0;let lastT=0;let next=performance.now()+6000;let seenBig=boardKick.bigAt;
 const play=()=>{t=0;lastT=performance.now();if(!raf)raf=requestAnimationFrame(step);};
 const step=(now:number)=>{t+=Math.min(.05,(now-lastT)/1000);lastT=now;if(t>=ACT_S){t=-1;raf=0;next=now+10000+Math.random()*5000;return;}raf=requestAnimationFrame(step);};
 const idle=setInterval(()=>{if(t<0&&performance.now()>next)play();},500);
 $effect(()=>{const b=boardKick.bigAt;if(b!==seenBig){seenBig=b;play();}});
 onDestroy(()=>{clearInterval(idle);cancelAnimationFrame(raf);});
 const key=(k:number[][],u:number)=>{if(u<=k[0][0])return k[0][1];for(let i=1;i<k.length;i++){const[a,x]=k[i-1],[b,y]=k[i];if(u<=b){const v=(u-a)/(b-a);return x+(y-x)*v*v*(3-2*v);}}return k[k.length-1][1];};
 const pose=$derived.by(()=>{
  if(t<0)return{r:0,sx:1,sy:1,dy:0,glow:0};
  if(THEME==='gallery')return{r:0.07*Math.exp(-2.2*t)*Math.sin(t*Math.PI*2*1.1),sx:1,sy:1,dy:0,glow:0};
  if(THEME==='fjord'){const g=Math.sin(Math.PI*Math.min(1,t/ACT_S))**2;return{r:0,sx:1+0.015*g,sy:1+0.015*g,dy:-3*g,glow:0.45*g};}
  const sy=key([[0,1],[.08,.86],[.2,1.1],[.34,.95],[.5,1.03],[.7,1]],t);
  return{r:0.05*Math.sin(t*22)*Math.exp(-5*t),sx:1+(1-sy)*.8,sy,dy:0,glow:0};
 });
</script>
{#if position && !brandHandoff.flying && !context.stateGame.featureSplashShow && !context.stateGame.winCelebrationShow}
 <Container x={position.x+PIVOT.x*position.width} y={position.y+PIVOT.y*position.height+pose.dy} rotation={pose.r} scale={{x:pose.sx,y:pose.sy}}>
  <Sprite key="waLogo" x={-PIVOT.x*position.width} y={-PIVOT.y*position.height} width={position.width} height={position.height}/>
  {#if pose.glow>0.01}
   <Sprite key="waLogo" x={-PIVOT.x*position.width} y={-PIVOT.y*position.height} width={position.width} height={position.height} tint={0x7fd6ff} blendMode="add" alpha={pose.glow}/>
  {/if}
 </Container>
{/if}

<svelte:head>{#if import.meta.env.DEV}<meta name="brand-review" content={JSON.stringify({mode,canvas,position,obstacles})}/>{/if}</svelte:head>
