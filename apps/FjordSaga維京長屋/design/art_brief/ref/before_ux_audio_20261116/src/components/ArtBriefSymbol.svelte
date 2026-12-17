<script lang="ts">
 import { Assets, Container, Graphics, Sprite, Texture } from 'pixi.js';
 import { getContextParent } from 'pixi-svelte';
 import manifest from '../game/artBriefSymbols.json';
 type Part={file:string;pivot:number[];motion:string};
 type Rig={parts:Part[];mask:string|null;polygon:number[];frame:string|null;plate:string;kind:string};
 type Props={id:string;width:number;height:number;t:number;tint?:number;alpha?:number;overlay?:boolean;onready:(v:boolean)=>void};
 const props:Props=$props();
 const parent=getContextParent();const root=new Container();parent.addToParent(root);root.visible=false;
 let update:(t:number)=>void=()=>{};
 const rigs=manifest.rigs as Record<string,Rig>;
 $effect(()=>{root.position.set(-props.width/2,-props.height/2);root.scale.set(props.width/512,props.height/512);root.alpha=props.alpha??1;});
 $effect(()=>{
  const rig=rigs[props.id];let disposed=false;const holder=new Container();root.addChild(holder);props.onready(false);
  if(!rig)return()=>holder.destroy({children:true});
  const prefix=`${import.meta.env.BASE_URL}assets/artBriefSymbols/`;
  (async()=>{
   const files=[rig.plate,...rig.parts.map(p=>p.file),...(rig.mask?[rig.mask]:[]),...(rig.frame?[rig.frame]:[])];
   const textures=await Promise.all(files.map(f=>Assets.load<Texture>(prefix+f)));if(disposed)return;
   const sprite=(file:string,target:Container)=>{const s=new Sprite(textures[files.indexOf(file)]);s.tint=props.tint??0xffffff;s.blendMode=props.overlay?'add':'normal';target.addChild(s);return s;};
   sprite(rig.plate,holder);const content=new Container();content.pivot.set(256,480);content.position.set(256,480);holder.addChild(content);
   const parts=rig.parts.map(p=>{const s=sprite(p.file,content);s.pivot.set(p.pivot[0],p.pivot[1]);s.position.set(p.pivot[0],p.pivot[1]);return{p,s};});
   if(rig.polygon.length){const mask=new Graphics().poly(rig.polygon).fill(0xffffff);holder.addChild(mask);content.mask=mask;}
   if(rig.frame)sprite(rig.frame,holder);
   update=(t:number)=>{
    const u=Math.max(0,Math.min(1,t/970));const e=Math.sin(Math.PI*u)**2;const sway=Math.sin(2*Math.PI*u)*e;
    const n=Number(props.id.at(-1));content.rotation=rig.kind==='high'?([.055,-.035,.04,-.05][n-1]??0)*e:0;content.y=480-(rig.kind==='high'&&n===2?8*e:0);
    for(const {p,s} of parts){s.position.set(p.pivot[0],p.pivot[1]);s.rotation=0;s.scale.set(1);s.alpha=1;
     if(p.motion==='prop'){s.rotation=.065*sway;}
     if(p.motion==='cloth'){s.skew.x=.035*sway;}
     if(p.motion==='sail'){s.skew.x=.045*sway;s.scale.x=1+.035*e;}
     if(p.motion==='glyph')s.scale.set(1+.09*e);
     if(p.motion==='awake'){s.skew.x=.018*sway;s.scale.set(1+.025*e);}
     if(p.motion==='train'){s.x+=12*sway;s.y-=4*e;}
     if(p.motion==='building'){s.scale.set(1+.025*e);}
     if(p.motion==='eyes')s.alpha=u>.28&&u<.4?1:0;
    }
   };update(props.t);root.visible=true;props.onready(true);
  })().catch(e=>{if(!disposed)console.error('Symbol layers failed',e);});
  return()=>{disposed=true;root.visible=false;update=()=>{};props.onready(false);holder.destroy({children:true});};
 });
 $effect(()=>update(props.t));
 import { onDestroy } from 'svelte';
 onDestroy(()=>root.destroy({children:true}));
</script>
