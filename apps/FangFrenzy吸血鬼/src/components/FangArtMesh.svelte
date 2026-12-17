<script lang="ts">
 import {onDestroy} from 'svelte';
 import {Mesh,MeshGeometry,Texture} from 'pixi.js';
 import {getContextApp,getContextParent} from 'pixi-svelte';
 import {fangArtVertex,type FangMeshKind} from '../game/fangArtMotion';
 const props:{assetKey:string;kind:FangMeshKind;width:number;height:number;x?:number;y?:number;time:number;amount?:number;alpha?:number}=$props();
 const context=getContextApp(),parent=getContextParent(),cols=32,rows=32;
 const positions=new Float32Array((cols+1)*(rows+1)*2),uvs=new Float32Array(positions.length),indices:number[]=[];
 for(let r=0;r<=rows;r++)for(let c=0;c<=cols;c++){const i=(r*(cols+1)+c)*2;uvs[i]=c/cols;uvs[i+1]=r/rows;}
 for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){const a=r*(cols+1)+c,b=a+cols+1;indices.push(a,a+1,b+1,a,b+1,b);}
 const geometry=new MeshGeometry({positions,uvs,indices:new Uint32Array(indices)});
 const mesh=new Mesh({geometry,texture:Texture.EMPTY});parent.addToParent(mesh);
 onDestroy(()=>geometry.destroy());
 $effect(()=>{mesh.texture=(context.stateApp.loadedAssets?.[props.assetKey] as Texture|undefined)??Texture.EMPTY;});
 $effect(()=>{
  mesh.position.set(props.x??0,props.y??0);mesh.alpha=props.alpha??1;
  for(let r=0;r<=rows;r++)for(let c=0;c<=cols;c++){
   const i=(r*(cols+1)+c)*2,[x,y]=fangArtVertex(props.kind,c/cols,r/rows,props.time,props.amount??1);
   positions[i]=(x-.5)*props.width;positions[i+1]=(y-.5)*props.height;
  }
  geometry.getBuffer('aPosition').update();
 });
</script>
