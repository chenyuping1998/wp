<script lang="ts">
 /**
  * The paying lines and the amount. A star (the painted sparkle, ypSparkle) runs along every line from the
  * board's left edge and the painted rope (WinRope, ypRope) is laid in behind it; it reaches reel r as that reel's cells are lit
  * (game/symbolWin.svelte.ts: WIN_LEAD_MS + r * WIN_STAGGER_MS), so the winners pop in the spark's wake.
  *
  * 12-13 (v12 rejected, Poor animations + Low quality assets; Tunnel Teller's 12-11 fix for the same tags): a rope
  * runs only to its line's last winning reel (it ran on through the losing reels and the lines knotted into a net) and
  * is thinner (part="cords", Board.svelte, over the winning cards, clipped to the cells); the star and the amount
  * stay on top (part="top", Game.svelte), and the amount stands off every line (12-23: under the housing, below).
  */
 import { Container,Sprite,Text } from 'pixi-svelte';
 import WinRope from './WinRope.svelte';
 import PaintedPlate from './PaintedPlate.svelte';
 import {getContext} from '../game/context';
 import {roomUnderFrame} from '../game/stageLayout';
 import {bookEventAmountToCurrencyString} from 'utils-shared/amount';
 import {fx} from '../game/stateFx.svelte';
 import {clock,easeOutCubic} from '../game/clock.svelte';
 import {stateBet} from 'state-shared';
 import {ink} from '../game/inkCentre';
 import {SYMBOL_SIZE,BOARD_SIZES,GREY} from '../game/constants';
 import {NUMBER_FONT} from '../game/fonts';
 import {WIN_LEAD_MS,WIN_STAGGER_MS} from '../game/symbolWin.svelte';
 import config from '../game/config';
 let {part}:{part:'cords'|'top'}=$props();
 const context=getContext();
 const now=$derived(clock.now);
 /** each line from the board's left edge through its five cell centres */
 const paths=$derived((fx.lines?.wins??[]).map(w=>{
  const rows=(config.paylines as Record<string,number[]>)[String(w.lineIndex)]??[1,1,1,1,1];
  // 12-23: to the last WINNING reel also for a two-of-a-kind (a floor of three reels ran the rope on to a losing card)
  const last=Math.max(0,...w.positions.map(p=>p.reel));
  const pts=rows.slice(0,last+1).map((row,reel)=>({x:(reel+0.5)*SYMBOL_SIZE,y:(row+0.5)*SYMBOL_SIZE}));
  return [{x:0,y:pts[0].y},...pts];
 }));
 /** how far along the path the spark is: segment index and fraction (edge -> reel 1 in WIN_LEAD_MS, then one reel per WIN_STAGGER_MS) */
 const along=(t:number)=>{
  if(t<=0)return {i:0,f:0};
  if(t<WIN_LEAD_MS)return {i:0,f:t/WIN_LEAD_MS};
  const k=(t-WIN_LEAD_MS)/WIN_STAGGER_MS;
  return k>=4?{i:5,f:0}:{i:1+Math.floor(k),f:k-Math.floor(k)};
 };
 const t=$derived(fx.lines?now-fx.lines.start:-1);
 const pos=$derived(along(t));
 const lerp=(a:{x:number;y:number},b:{x:number;y:number},f:number)=>({x:a.x+(b.x-a.x)*f,y:a.y+(b.y-a.y)*f});
 const heads=$derived(paths.map(pts=>{
  const {i,f}=pos;
  const n=pts.length-1;
  if(i>=n)return {x:pts[n].x,y:pts[n].y,rot:Math.atan2(pts[n].y-pts[n-1].y,pts[n].x-pts[n-1].x),end:WIN_LEAD_MS+(n-1)*WIN_STAGGER_MS};
  const p=lerp(pts[i],pts[i+1],f);
  return {x:p.x,y:p.y,rot:Math.atan2(pts[i+1].y-pts[i].y,pts[i+1].x-pts[i].x),end:WIN_LEAD_MS+(n-1)*WIN_STAGGER_MS};
 }));
 /** each star fades out once it reaches its own line's last winning reel */
 const sparkAlpha=(end:number)=>t<0?0:t<end?1:Math.max(0,1-(t-end)/220);
 /** how much of each line is laid (0..1 of its length): the rope runs out behind the star (12-04: the
  *  painted rope, WinRope + ypRope, replaces two stroked Graphics polylines; house-rules D8) */
 const laid=$derived(paths.map(pts=>{
  const seg=pts.slice(1).map((p,k)=>Math.hypot(p.x-pts[k].x,p.y-pts[k].y));
  const total=seg.reduce((a,b)=>a+b,0)||1;
  const {i,f}=pos;
  if(i>=seg.length)return 1;
  return (seg.slice(0,i).reduce((a,b)=>a+b,0)+seg[i]*f)/total;
 }));
 const cordThick=$derived(paths.length>=6?8:paths.length>=3?10:12);
 const prize=$derived(fx.cellPrize??fx.winAmount);
 /** 12-23 (Stone, two answers the same day; qa/audit-1223/decide/3_plate.jpg then 8_plate_abc.jpg, choice B): the
  *  amount no longer covers the bottom row's cards and has no rope border of its own. It stands on the bet bar
  *  (PLATE.air above it) and reaches UP from there, over the housing's bottom rope if the gap under the housing is
  *  too small for it (every landscape screen: 38-52 units, stageLayout roomUnderFrame), but never above the board's
  *  own bottom edge. Where the gap has room (portrait, 178 units on a 390 x 844 phone) it stands clear under the
  *  rope. A plate that only used the gap had 22 px digits on a 1440 x 900 screen and 6 px on the smallest. */
 const PLATE={air:3,max:72,maxOnRope:66,maxWidth:360,type:0.85,clear:2};
 const plate=$derived.by(()=>{
  const l=context.stateLayoutDerived;
  const room=roomUnderFrame({canvas:l.canvasSizes(),main:l.mainLayout(),standard:l.mainLayoutStandard(),layoutType:l.layoutType()},context.stateGameDerived.boardLayout(),PLATE.maxWidth/2);
  const floor=room.top+room.height-PLATE.air;
  const ceil=BOARD_SIZES.height+PLATE.clear;
  // clear under the rope at full height where the gap has room; otherwise as low as the bar allows
  const clearUnder=room.height-PLATE.air*2>=PLATE.max;
  const h=clearUnder?PLATE.max:Math.max(1,Math.min(PLATE.maxOnRope,floor-ceil));
  const top=clearUnder?room.top+PLATE.air:Math.max(ceil,floor-h);
  return {y:top+h/2,h};
 });
 const age=$derived(prize?(now-prize.start)/1000:0);
 const pop=$derived(age<0.18?0.72+0.28*Math.sin(Math.min(1,age/0.18)*Math.PI/2):1+0.045*Math.sin((age-0.18)*17)*Math.max(0,1-age));
 const SPARK_W=SYMBOL_SIZE*0.95;
 /** The amount counts up from zero inside its own beat (polish 12-04; Bounty Blade counts its board wins the
  *  same way): over the first COUNT_S of closeScoreAndLine's 0.7 s, easing out, so the figure stands still
  *  for the rest. It lands on the maths' own amount through the same formatter as before (sub-cent wins
  *  included). The plate and the type are sized and ink-centred on that final figure, so nothing breathes
  *  as digits are added. */
 const COUNT_S=$derived(stateBet.isTurbo?0.3:0.42);
 const prizeStyle=$derived({fontFamily:NUMBER_FONT,fontSize:plate.h*PLATE.type,fill:GREY.ink});
 const finalText=$derived(prize?bookEventAmountToCurrencyString(prize.amount):'');
 const shownText=$derived(!prize?'':age>=COUNT_S?finalText:bookEventAmountToCurrencyString(Math.round(prize.amount*easeOutCubic(Math.max(0,age)/COUNT_S))));
 const fitText=$derived.by(()=>{
  const i=ink(finalText||' ',prizeStyle);
  const k=Math.min(1,300/Math.max(1,i.w));
  return {k,x:i.x*k,y:i.y*k,plateW:Math.max(plate.h*3.2,Math.min(PLATE.maxWidth,i.w*k+plate.h*1.1))};
 });
</script>
{#if fx.lines&&part==='cords'}
 <Container>
  {#each paths as pts,pi (`${fx.lines.start}-${pi}`)}
   <WinRope points={pts} color={0xffffff} progress={laid[pi]??0} thickness={cordThick} textureKey="ypRope" />
  {/each}
 </Container>
{/if}
{#if fx.lines&&part==='top'}
 {#each heads as h,i (i)}
  <!-- the star running ahead of the rope -->
  <Sprite key="ypSparkle" anchor={0.5} x={h.x} y={h.y} rotation={h.rot} width={SPARK_W*0.5} height={SPARK_W*0.5} alpha={sparkAlpha(h.end)} visible={sparkAlpha(h.end)>0} />
 {/each}
{/if}
{#if prize&&part==='top'}
 <Container x={BOARD_SIZES.width/2} y={plate.y} scale={pop} zIndex={36}>
  <!-- the kit's plain plate (an ink line, no rope): the one the bar's WIN cell lights with -->
  <PaintedPlate key="ypUiOptOn" centred width={fitText.plateW} height={plate.h} border={0.5} />
  <!-- the count at the final figure's scale (fixed for the whole beat), centred on the plate -->
  <Text anchor={0.5} x={fitText.x} y={fitText.y} scale={fitText.k} text={shownText} style={prizeStyle} />
 </Container>
{/if}
