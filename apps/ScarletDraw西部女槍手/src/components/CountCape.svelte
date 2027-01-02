<script lang="ts">
 import {onMount,onDestroy} from 'svelte';import {Mesh,MeshGeometry,Texture} from 'pixi.js';import {getContextApp,getContextParent,getContextSpine} from 'pixi-svelte';
 import {stepCapeInertia,countSetupScaleY,countCapeOffset,type CapeInertia} from '../game/countPerformance';
 const {animationName,previewTime}:{animationName:string;previewTime?:number}=$props();const app=getContextApp(),parent=getContextParent(),spine=getContextSpine();
 const cols=18,rows=32,positions=new Float32Array((cols+1)*(rows+1)*2),uvs=new Float32Array(positions.length),indices:number[]=[];
 for(let r=0;r<=rows;r++)for(let c=0;c<=cols;c++){const i=(r*(cols+1)+c)*2;uvs[i]=c/cols;uvs[i+1]=r/rows;}
 for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){const a=r*(cols+1)+c,b=a+cols+1;indices.push(a,a+1,b+1,a,b+1,b);}
 const geometry=new MeshGeometry({positions,uvs,indices:new Uint32Array(indices)}),mesh=new Mesh({geometry,texture:Texture.EMPTY});mesh.zIndex=-2;parent.addToParent(mesh);
 $effect(()=>{mesh.texture=(app.stateApp.loadedAssets?.fangCountCape as Texture|undefined)??Texture.EMPTY;});
 onMount(()=>{
  const chest=spine.skeleton.findBone('chest')!,root=spine.skeleton.bones[0],start=performance.now(),media=matchMedia('(prefers-reduced-motion: reduce)');
  // Mount can precede Spine's first world-transform update. Build the bind
  // from a separate setup skeleton instead of caching zero / animated matrices.
  const Skeleton=spine.skeleton.constructor as unknown as {new(data:typeof spine.skeleton.data):typeof spine.skeleton;yDown:boolean};
  const setup=new Skeleton(spine.skeleton.data);setup.scaleX=spine.skeleton.scaleX;setup.scaleY=countSetupScaleY(spine.skeleton.scaleY,Skeleton.yDown);setup.updateWorldTransform(0);
  const bindChest=setup.findBone('chest')!,bindRoot=setup.bones[0];
  const bind={a:bindChest.a,b:bindChest.b,c:bindChest.c,d:bindChest.d,x:bindChest.worldX,y:bindChest.worldY,rootX:bindRoot.worldX,rootY:bindRoot.worldY},det=bind.a*bind.d-bind.b*bind.c;
  let previous=performance.now(),last={x:bind.x,y:bind.y},inertia:CapeInertia={x:0,y:0,vx:0,vy:0};
  const paint=()=>{
   const now=performance.now(),dt=Math.min(.05,Math.max(.001,(now-previous)/1000));previous=now;
   const frozen=previewTime!==undefined||media.matches,t=media.matches?0:previewTime??(now-start)/1000;
   const ready=Math.abs(chest.a*chest.d-chest.b*chest.c)>.0001;
   const vx=ready?(chest.worldX-last.x)/dt:0,vy=ready?(chest.worldY-last.y)/dt:0;if(ready)last={x:chest.worldX,y:chest.worldY};
   inertia=frozen?{x:0,y:0,vx:0,vy:0}:stepCapeInertia(inertia,-vx*.17,-vy*.12,dt);
   const track=spine.state.tracks[0],clip=track?.animation?.name??animationName,clipTime=previewTime??track?.trackTime??0;
   const rootX=root.worldX-bind.rootX,rootY=root.worldY-bind.rootY;
   for(let r=0;r<=rows;r++)for(let c=0;c<=cols;c++){
    const u=c/cols,v=r/rows,i=(r*(cols+1)+c)*2,x=(u*1024-512)*.5,y=(v*1536-1450)*.5;
    const dx=x-bind.x,dy=y-bind.y,lx=(bind.d*dx-bind.b*dy)/det,ly=(-bind.c*dx+bind.a*dy)/det;
    const tx=ready?chest.a*lx+chest.b*ly+chest.worldX:x,ty=ready?chest.c*lx+chest.d*ly+chest.worldY:y;
    const free=Math.max(0,Math.min(1,(v-.42)/.58)),follow=1-.74*free;
    const cloth=countCapeOffset(clip,clipTime,t,u,v,inertia,media.matches);
    positions[i]=x+rootX+(tx-x-rootX)*follow+cloth.x;
    positions[i+1]=y+rootY+(ty-y-rootY)*follow+cloth.y;
   }
   geometry.getBuffer('aPosition').update();
  };
  paint();app.stateApp.pixiApplication!.ticker.add(paint,undefined,-3);return()=>app.stateApp.pixiApplication!.ticker.remove(paint);
 });
 onDestroy(()=>geometry.destroy());
</script>
