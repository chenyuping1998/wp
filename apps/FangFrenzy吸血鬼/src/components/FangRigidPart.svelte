<script lang="ts">
 import {onDestroy} from 'svelte';
 import {Mesh,MeshGeometry,Texture} from 'pixi.js';
 import {getContextApp,getContextParent} from 'pixi-svelte';
 import {rigidPartVertex,type JointPose} from '../game/fangActing';
 const props:{assetKey:string;width:number;height:number;pivotX?:number;pivotY?:number;pose?:JointPose;alpha?:number;tint?:number}=$props();
 const app=getContextApp(),parent=getContextParent(),n=8,positions=new Float32Array((n+1)*(n+1)*2),uvs=new Float32Array(positions.length),indices:number[]=[];
 for(let y=0;y<=n;y++)for(let x=0;x<=n;x++){const i=(y*(n+1)+x)*2;uvs[i]=x/n;uvs[i+1]=y/n;}
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){const a=y*(n+1)+x,b=a+n+1;indices.push(a,a+1,b+1,a,b+1,b);}
 const geometry=new MeshGeometry({positions,uvs,indices:new Uint32Array(indices)}),mesh=new Mesh({geometry,texture:Texture.EMPTY});parent.addToParent(mesh);
 onDestroy(()=>geometry.destroy());
 $effect(()=>{mesh.texture=(app.stateApp.loadedAssets?.[props.assetKey] as Texture|undefined)??Texture.EMPTY;});
 $effect(()=>{
  mesh.alpha=props.alpha??1;mesh.tint=props.tint??0xffffff;
  for(let y=0;y<=n;y++)for(let x=0;x<=n;x++){
   const i=(y*(n+1)+x)*2,[u,v]=rigidPartVertex(x/n,y/n,(props.pivotX??128)/256,(props.pivotY??128)/256,props.pose??{});
   positions[i]=(u-.5)*props.width;positions[i+1]=(v-.5)*props.height;
  }
  geometry.getBuffer('aPosition').update();
 });
</script>
