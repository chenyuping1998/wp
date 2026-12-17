<script lang="ts">
 import {onDestroy} from 'svelte';import {Mesh,MeshGeometry,Texture} from 'pixi.js';
 import {getContextApp,getContextParent} from 'pixi-svelte';import {capeClothVertex} from '../game/fangActing';
 const props:{width:number;height:number;edge:number;time:number;progress:number}=$props();
 const app=getContextApp(),parent=getContextParent(),cols=14,rows=28,positions=new Float32Array((cols+1)*(rows+1)*2),uvs=new Float32Array(positions.length),indices:number[]=[];
 for(let r=0;r<=rows;r++)for(let c=0;c<=cols;c++){const i=(r*(cols+1)+c)*2;uvs[i]=c/cols;uvs[i+1]=r/rows;}
 for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){const a=r*(cols+1)+c,b=a+cols+1;indices.push(a,a+1,b+1,a,b+1,b);}
 const geometry=new MeshGeometry({positions,uvs,indices:new Uint32Array(indices)}),mesh=new Mesh({geometry,texture:Texture.EMPTY});parent.addToParent(mesh);
 onDestroy(()=>geometry.destroy());
 $effect(()=>{mesh.texture=(app.stateApp.loadedAssets?.fangCapeClothTexture as Texture|undefined)??Texture.EMPTY;});
 $effect(()=>{
  for(let r=0;r<=rows;r++)for(let c=0;c<=cols;c++){
   const i=(r*(cols+1)+c)*2,[u,v]=capeClothVertex(c/cols,r/rows,props.time,props.progress);
   positions[i]=props.edge-props.width*1.38+u*props.width*1.85;positions[i+1]=props.height*(-.45+v*2);
  }
  geometry.getBuffer('aPosition').update();
 });
</script>
