<script lang="ts">
 import { handheldTexture } from '../game/handheldAssets';
	import { Assets, Container, Graphics, Mesh, MeshGeometry, Sprite, Texture } from 'pixi.js';
 import {untrack} from 'svelte';
 import {symbolGesture,symbolIdleGesture,symbolLandGesture} from '../game/SymbolGesture';
 import {warmSymbolRig} from '../game/warmSymbolRig';
 import { getContextParent } from 'pixi-svelte';
 import manifest from '../game/artBriefSymbols.json';
 // 2026-11-23: the person on a high / WILD card is a bendable mesh (game/symbolBody.ts)
 import bodies from '../game/symbolBodies.json';
 import {bodyGrid,bodyPointMove,bodyWeights,deformBody,isRestBody,type BodySpec} from '../game/symbolBody';
 // 2026-11-23 (2D Spine): cards with a Spine 4.3 skeleton play it (game/symbolSpine.ts); the part stack below is the fallback
 import {loadSymbolSpine,makeSymbolPlayer} from '../game/symbolSpine';
 import type {CastSpine43} from '../game/castSpine43';
 type Part={file:string;pivot:number[];motion:string};
 type Rig={parts:Part[];mask:string|null;polygon:number[];frame:string|null;plate:string;kind:string};
 /** phase: 'win' t = ms into the win; 'idle' t = 0..1 of a settled-board act; 'land' t = ms into the 240 ms landing */
 type Phase = 'win' | 'idle' | 'land';
 type Props={id:string;width:number;height:number;t:number;phase?:Phase|'none';tint?:number;alpha?:number;overlay?:boolean;onready:(v:boolean)=>void};
 const props:Props=$props();
 const rigId=$derived(props.id);
 const parent=getContextParent();const root=new Container();parent.addToParent(root);root.visible=false;
 let drawPose: ((t: number, phase: Phase) => void) | null = null;
 const update = () => {
  const phase = props.phase ?? 'win';
  const t = props.t;
  // An outgoing instance can see the parent's resting phase before it is destroyed.
  root.visible = drawPose !== null && phase !== 'none';
  if (phase !== 'none') drawPose?.(t, phase);
 };
 const rigs=manifest.rigs as Record<string,Rig>;
 const bodySpecs=bodies.bodies as Record<string,BodySpec&{part:string}>;
 $effect(()=>{root.position.set(-props.width/2,-props.height/2);root.scale.set(props.width/512,props.height/512);root.alpha=props.alpha??1;});
 $effect(()=>{
  const id=rigId;const rig=rigs[id];let disposed=false;let player:CastSpine43|null=null;const holder=new Container();root.addChild(holder);untrack(()=>props.onready(false));
  if(!rig)return()=>holder.destroy({children:true});
  const prefix=`${import.meta.env.BASE_URL}assets/artBriefSymbols/`;
  (async()=>{
   const files=[rig.plate,...rig.parts.map(p=>p.file),...(rig.mask?[rig.mask]:[]),...(rig.frame?[rig.frame]:[])];
   await warmSymbolRig(id);
   const spine=await loadSymbolSpine(id);if(disposed)return;
   if(spine){
    // the skeleton's origin is the card's centre; the act's clock picks the frame (win/land: ms, idle: 0..1 of the clip)
    const p=makeSymbolPlayer(spine,`sym-spine-${id}`);p.setLook(props.tint??0xffffff,!!props.overlay);p.view.position.set(256,256);holder.addChild(p.view);player=p;
    // the picture stays inside the frame's window (the scatter's round medallion above all), as the part stack's mask did
    const windowMask=rig.polygon.length?p.clipAllBut(['plate','frame'],rig.polygon.map((v,k)=>v-256)):undefined;
    // 2026-11-26 破框: through the win the window reaches up past the frame, so the figure's head rises out of
    // the card (behind the frame's top border, in front of the board above); back to the window by the end
    const winLen=spine.clips.win??0.97;
    const BREAK=[[0,0],[0.1,0],[0.3,1],[0.48,0.45],[0.66,0.8],[0.84,0.1],[1,0]];
    const breakAt=(u:number)=>{if(u<=0||u>=1)return 0;for(let i=1;i<BREAK.length;i++){const [a,x]=BREAK[i-1],[b,y]=BREAK[i];if(u<=b){const v=(u-a)/(b-a);return x+(y-x)*v*v*(3-2*v);}}return 0;};
    const idleLen=spine.clips.idle??1.2;
    drawPose=(t,ph)=>{p.drive(ph,ph==='idle'?t*idleLen:t/1000);if(windowMask)windowMask.scale.y=ph==='win'?1+0.3*breakAt(t/1000/winLen):1;};
    update();untrack(()=>props.onready(true));
    return;
   }
   const textures=await Promise.all(files.map(f=>Assets.load<Texture>(handheldTexture(prefix+f))));if(disposed)return;
   const sprite=(file:string,target:Container)=>{const s=new Sprite(textures[files.indexOf(file)]);s.tint=props.tint??0xffffff;s.blendMode=props.overlay?'add':'normal';target.addChild(s);return s;};
   sprite(rig.plate,holder);const content=new Container();content.pivot.set(256,480);content.position.set(256,480);holder.addChild(content);
   const spec=bodySpecs[id];const bodyIdx=spec?rig.parts.findIndex(p=>p.file.endsWith(spec.part)):-1;
   const grid=bodyGrid();const rest=grid.positions.slice();const weights=spec?bodyWeights(spec,rest):new Float32Array(0);let bodyMesh:Mesh|null=null;
   const parts=rig.parts.map((p,i)=>{
    if(i===bodyIdx){const m=new Mesh({geometry:new MeshGeometry({positions:grid.positions,uvs:grid.uvs,indices:grid.indices}),texture:textures[files.indexOf(p.file)]});m.tint=props.tint??0xffffff;m.blendMode=props.overlay?'add':'normal';content.addChild(m);m.pivot.set(p.pivot[0],p.pivot[1]);m.position.set(p.pivot[0],p.pivot[1]);bodyMesh=m;return{p,s:m as Container};}
    const s=sprite(p.file,content);s.pivot.set(p.pivot[0],p.pivot[1]);s.position.set(p.pivot[0],p.pivot[1]);return{p,s:s as Container};});
   if(rig.polygon.length){const mask=new Graphics().poly(rig.polygon).fill(0xffffff);holder.addChild(mask);content.mask=mask;}
   if(rig.frame)sprite(rig.frame,holder);
   drawPose=(t, phase)=>{
    const pose=phase==='idle'?symbolIdleGesture(manifest.theme,id,rig,t):phase==='land'?symbolLandGesture(manifest.theme,id,rig,t):symbolGesture(manifest.theme,id,rig,t);content.rotation=pose.group.rotation;content.position.set(256,480+pose.group.dy);
    const b=pose.body;const bent=!!spec&&!isRestBody(b);
    if(bodyMesh){deformBody(spec,weights,rest,b,grid.positions);(bodyMesh as Mesh).geometry.getBuffer('aPosition').update();}
    for(let i=0;i<parts.length;i++){const {p,s}=parts[i],m=pose.parts[i];
     // parts sitting on the body ride it: the closed-eye layer with the face, the rest with the outline
     const mv=bent&&i!==bodyIdx?bodyPointMove(spec,p.pivot[0],p.pivot[1],b,p.motion==='eyes'?1:0.2):null;
     s.position.set(p.pivot[0]+m.dx+(mv?.dx??0),p.pivot[1]+m.dy+(mv?.dy??0));s.rotation=m.rotation+(mv?.rotation??0);s.skew.set(m.skew,0);s.scale.set(m.sx,m.sy);s.alpha=m.alpha;}

   };update();untrack(()=>props.onready(true));
  })().catch(e=>{if(!disposed)console.error('Symbol layers failed',e);});
  return()=>{disposed=true;root.visible=false;drawPose=null;untrack(()=>props.onready(false));player?.destroy();player=null;holder.destroy({children:true});};
 });
 $effect(update);
 import { onDestroy } from 'svelte';
 onDestroy(()=>root.destroy({children:true}));
</script>
