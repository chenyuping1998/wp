<script lang="ts">
 import { Mesh, MeshGeometry, Texture } from 'pixi.js';
 import { getContextApp, getContextParent } from 'pixi-svelte';
 import { castBracePoint, castCrouchPoint, CAST_BODY_GRID, type Layer } from '../game/castRig';
 import type { CastRole } from '../game/castMotion';

 const {role,layer,brace,crouch}:{role:CastRole;layer:Layer;brace:number;crouch:number}=$props();
 const app=getContextApp();
 const parent=getContextParent();
 const {columns,rows}=CAST_BODY_GRID;
 const stride=columns+1;
 const uvs=new Float32Array(stride*(rows+1)*2);
 const indices=new Uint32Array(columns*rows*6);
 for(let row=0;row<=rows;row++)for(let column=0;column<=columns;column++){
  const v=row*stride+column;
  uvs[v*2]=column/columns;
  uvs[v*2+1]=row/rows;
  if(row<rows&&column<columns){
   indices.set([v,v+1,v+stride,v+1,v+stride+1,v+stride],(row*columns+column)*6);
  }
 }
 const geometry=new MeshGeometry({positions:new Float32Array(uvs.length),uvs,indices});
 const mesh=new Mesh({geometry,texture:Texture.EMPTY});
 parent.addToParent(mesh);
 let previousBrace=NaN;
 let previousCrouch=NaN;
 let previousAspect=NaN;
 let previousRole:CastRole|undefined;
 $effect(()=>{
  mesh.texture=(app.stateApp.loadedAssets['cast-'+role+'-body'] as Texture|undefined)??Texture.EMPTY;
  mesh.position.set(layer.x,layer.y);
  mesh.scale.set(layer.width,layer.height);
  mesh.skew.x=layer.skew;
  // The texture-space warp stays stable while the feet-based torso transform carries the mesh.
  const aspect=mesh.texture.width/mesh.texture.height;
  if(previousRole===role&&previousAspect===aspect&&Math.abs(previousBrace-brace)<.0015&&
   Math.abs(previousCrouch-crouch)<.0015)return;
  previousRole=role;
  previousBrace=brace;
  previousCrouch=crouch;
  previousAspect=aspect;
  const positions=geometry.positions;
  for(let i=0;i<uvs.length;i+=2){
   const sleeve=castBracePoint(role,uvs[i],uvs[i+1],aspect,brace);
   const source=castCrouchPoint(role,sleeve.x,sleeve.y,crouch);
   positions[i]=source.x-layer.anchor.x;
   positions[i+1]=source.y-layer.anchor.y;
  }
  geometry.getBuffer('aPosition').update();
 });
</script>
