<script lang="ts">
 import { Container, Graphics, Mesh, MeshGeometry, Sprite, type Texture } from 'pixi.js';
 import { getContextApp, getContextParent } from 'pixi-svelte';
 import { onMount } from 'svelte';
 import { radioPoint, TAPE_REELS } from '../game/radioSymbolMotion';
 import { SYMBOL_LAYERS } from '../game/symbolLayers';
 import { SYMBOL_SIZE } from '../game/constants';
 import type { IdleFrame } from '../game/symbolIdleMotion';
 import { FRAME_ACTS, frameActAt, frameActMs, frameActPop, frameActPeakMs } from '../game/symbolFrameAct';
 // actT: ms into this symbol's hand-drawn frame act (game/symbolFrameAct.ts), -1 / omitted = none. In a win the
 // act runs on the win clock (`ms`) instead.
 type Props = { assetKey:string; name:string; width:number; height:number; ms:number; reelMs?:number; actU?:number; win?:boolean; idle?:IdleFrame; actT?:number };
 const props:Props=$props();
 const app=getContextApp(), parent=getContextParent();
 const root=new Container(); root.label=`radioSymbol ${props.name}`; parent.addToParent(root);
 // The moving part. On a layered card (game/symbolLayers.ts) it is only the
 // keyed figure, between a fixed field and a fixed frame, masked to the frame's
 // window; Symbol.svelte hands the idle move here instead of moving the card.
 const body=new Container(); body.label='subject';
 const layers=SYMBOL_LAYERS[props.name];
 const cols=32, rows=32, count=(cols+1)*(rows+1);
 const positions=new Float32Array(count*2), uvs=new Float32Array(count*2), indices:number[]=[];
 for(let y=0;y<=rows;y++)for(let x=0;x<=cols;x++){const i=(y*(cols+1)+x)*2;uvs[i]=x/cols;uvs[i+1]=y/rows;}
 for(let y=0;y<rows;y++)for(let x=0;x<cols;x++){const i=y*(cols+1)+x;indices.push(i,i+1,i+cols+1,i+1,i+cols+2,i+cols+1);}
 let geometry:MeshGeometry|undefined;
 let subject:Mesh|undefined, rest:Texture|undefined;
 // Hand-drawn frame act: drawings 2..7 of the SUBJECT, same 512 px geometry as the resting layer, so a drawing
 // is a texture swap on the same mesh: ground, window mask and frame overlay never change. A drawing that failed
 // to load falls back to the resting subject (the asset gate checks they are registered).
 const drawings=new Map<string,Texture>();
 const hasAct=!!(layers && FRAME_ACTS[props.name]);
 const reels:{geometry:MeshGeometry; uv:Float32Array; cx:number;cy:number;r:number; mesh:Mesh}[]=[];
 let ready=$state(false);
 onMount(()=>{
  const loaded=app.stateApp.loadedAssets as Record<string,Texture|undefined>|undefined;
  const texture=loaded?.[layers?layers.sub:props.assetKey];
  if(!texture) { console.error(`Radio symbol texture missing: ${layers?.sub??props.assetKey}`); return; }
  const w=props.width, h=props.height;
  if(layers) {
   const plate=layers.plate?loaded?.[layers.plate]:undefined;
   if(plate) root.addChild(new Sprite({texture:plate,anchor:.5,width:w,height:h}));
   else root.addChild(new Graphics().rect(-w/2,-h/2,w,h).fill(layers.ground??0x15191f));
   root.addChild(body);
   if(layers.window) {
    const [l,t,r,b]=layers.window;
    const mask=new Graphics().rect((l-.5)*w,(t-.5)*h,(r-l)*w,(b-t)*h).fill(0xffffff);
    root.addChild(mask); body.mask=mask;
   }
   const over=loaded?.[layers.over];
   if(over) root.addChild(new Sprite({texture:over,anchor:.5,width:w,height:h}));
  } else root.addChild(body);
  geometry=new MeshGeometry({positions,uvs,indices:new Uint32Array(indices)});
  rest=texture; subject=new Mesh({geometry,texture}); body.addChild(subject);
  if(hasAct) for(const key of FRAME_ACTS[props.name].keys) { const t=loaded?.[key]; if(t) drawings.set(key,t); }
  // Disc overlays sample the same source, with an opaque interior covering the
  // printed spokes. The metal rims and the case beneath never turn or stretch.
  for(const [cx,cy,r] of TAPE_REELS[props.name]??[]) {
   const p=new Float32Array(66*2), uv=new Float32Array(66*2), ids:number[]=[];
   p[0]=(cx-.5)*w;p[1]=(cy-.5)*h;
   for(let i=0;i<=64;i++){const a=i/64*Math.PI*2;p[(i+1)*2]=(cx-.5+r*Math.cos(a))*w;p[(i+1)*2+1]=(cy-.5+r*Math.sin(a))*h;if(i<64)ids.push(0,i+1,i+2);}
   const g=new MeshGeometry({positions:p,uvs:uv,indices:new Uint32Array(ids)});
   const mesh=new Mesh({geometry:g,texture}); body.addChild(mesh); reels.push({geometry:g,uv,cx,cy,r,mesh});
  }
  ready=true;
  return()=>{geometry?.destroy();for(const reel of reels)reel.geometry.destroy();};
 });
 // An instance only plays an act it saw START: a card mounted halfway through its cell's idle act (the reel
 // starting, a cell settling after a win) would otherwise cut straight into a middle drawing. Landing and win
 // acts start at 0 on mount, so they play.
 let actSeenStart=false;
 const actLive=(t:number|undefined)=>{
  if(t===undefined || t<0) { actSeenStart=true; return false; }
  if(t<50) actSeenStart=true;
  return actSeenStart;
 };
 $effect(()=>{
  if(!ready)return;
  const t=props.win ? props.ms : props.actT;
  const live=props.win || actLive(t);
  const key=hasAct && live ? frameActAt(props.name, t, props.win) : null;
  const drawing=key ? drawings.get(key) : undefined;
  subject!.texture=drawing ?? rest!;
  // A symbol with a drawn act never warps: during a drawing a warped redraw would distort the face, and in a
  // win the drawings ARE the move (the old head-turn would snap in the moment they end).
  const still=hasAct && (props.win || !!key);
  for(let i=0;i<count;i++) {
   const [u,v]=still ? [uvs[i*2],uvs[i*2+1]] : radioPoint(props.name,uvs[i*2],uvs[i*2+1],props.ms,props.actU??-1,props.win??false);
   positions[i*2]=(u-.5)*props.width;positions[i*2+1]=(v-.5)*props.height;
  }
  geometry!.getBuffer('aPosition').update();
  // the drawings carry their own (turned) reels: the code-spun discs would print over them
  for(const reel of reels) reel.mesh.visible=!key;
  // a drawn act's win spin starts when the drawings end, from where the discs were, so the discs never jump
  const winFrom=hasAct ? frameActMs(props.name, true) : 0;
  const winU=Math.max(0,Math.min(1,(props.ms-winFrom)/(1400-winFrom)));
  for(const reel of reels) {
   const angle=(props.reelMs??props.ms)/(props.name==='L4'?2600:5200)*Math.PI*2 + (props.win ? Math.PI*2*winU*winU*(3-2*winU) : 0);
   reel.uv[0]=reel.cx;reel.uv[1]=reel.cy;
   for(let i=0;i<=64;i++){const a=i/64*Math.PI*2-angle;reel.uv[(i+1)*2]=reel.cx+reel.r*Math.cos(a);reel.uv[(i+1)*2+1]=reel.cy+reel.r*Math.sin(a);}
   reel.geometry.getBuffer('aUV').update();
  }
 });
 $effect(()=>{
  const f=props.idle;
  // the peak pop belongs to the drawings: none while a joined-midway act is being skipped
  const t=props.actT;
  const skip=hasAct && !props.win && t!==undefined && t>=0 && !actSeenStart && t>=50;
  const pop=skip ? frameActPop(props.name,t) : 0;
  if (props.win && hasAct) {
   const since=props.ms-frameActPeakMs(props.name,true);
   const accent=since>=0 ? .035*Math.exp(-since/160) : 0;
   body.position.set(0,-SYMBOL_SIZE*accent*.18);
   body.rotation=0;
   body.scale.set(1+accent);
  } else {
   body.position.set((f?.dx??0)*SYMBOL_SIZE,(f?.dy??0)*SYMBOL_SIZE);
   body.rotation=f?.rotation??0;
   body.scale.set((f?.scaleX??1)-pop,(f?.scaleY??1)-pop);
  }
 });
</script>
