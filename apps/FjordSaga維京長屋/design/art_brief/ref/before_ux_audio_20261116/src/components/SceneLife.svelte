<script lang="ts">
 import { Assets, Container, MeshSimple, Sprite, Texture } from 'pixi.js';
 import { getContextParent } from 'pixi-svelte';
 import { onMount } from 'svelte';
 type Props={scene:'mg'|'fg';orient:'land'|'port';x:number;y:number;scale:number;active:boolean;cropL?:number;cropR?:number;wash?:unknown};
 const props:Props=$props();
 // Background passes a per-frame transform spread. Read the stable primitive
 // through a derived value so that movement never restarts network loading.
 const sceneKey=$derived(props.scene);
 type Part={name:string;image:string;uv:number[];indices:number[];count:number;offset:number;repeat:boolean};
 type Track={fps:number;frames:number;stride:number;meshes:Part[]};
 const parent=getContextParent();const root=new Container();parent.addToParent(root);
 let clock=0;let draw:(t:number)=>void=()=>{};
 $effect(()=>{root.position.set(props.x,props.y);root.scale.set(props.scale);});
 $effect(()=>{
  const scene=sceneKey;const abort=new AbortController();let disposed=false;const holder=new Container();root.addChild(holder);
  const prefix=`${import.meta.env.BASE_URL}assets/artBriefMotion/${scene}/`;
  (async()=>{
   const plate=Assets.load<Texture>(prefix+'images/00_base.jpg').then(texture=>{if(!disposed)holder.addChild(new Sprite({texture}));});
   const [,jr,br]=await Promise.all([plate,fetch(prefix+'scene.json',{signal:abort.signal}),fetch(prefix+'tracks.bin',{signal:abort.signal})]);
   if(!jr.ok||!br.ok)throw Error('Blender backdrop tracks missing');
   const meta:Track=await jr.json();const values=new Float32Array(await br.arrayBuffer());if(values.length!==meta.frames*meta.stride)throw Error('Blender track length mismatch');
   const textures=await Promise.all(meta.meshes.map(p=>Assets.load<Texture>(prefix+p.image)));if(disposed)return;
   const items=meta.meshes.map((p,i)=>{if(p.repeat)textures[i].source.style.addressMode='repeat';const uv=new Float32Array(p.uv);const vertices=new Float32Array(p.count);const mesh=new MeshSimple({texture:textures[i],vertices,uvs:uv,indices:new Uint32Array(p.indices)});holder.addChild(mesh);return {p,mesh,uv,vertices};});
   const update=(t:number)=>{const pos=(t*meta.fps)%meta.frames;const f=Math.floor(pos);const next=f===meta.frames-1?f:f+1;const mix=pos-f;
    for(const {p,mesh,uv,vertices} of items){const a=f*meta.stride+p.offset,b=next*meta.stride+p.offset;for(let j=0;j<p.count;j++)vertices[j]=values[a+j]+(values[b+j]-values[a+j])*mix;mesh.alpha=values[a+p.count]+(values[b+p.count]-values[a+p.count])*mix;if(p.repeat){const shift=values[a+p.count+1]+(values[b+p.count+1]-values[a+p.count+1])*mix;for(let j=0;j<uv.length;j+=2)uv[j]=p.uv[j]+shift;mesh.geometry.getBuffer('aUV').update();}}
   };draw=update;update(clock);
  })().catch(e=>{if(!disposed)console.error('Backdrop loading failed',e);});
  return()=>{disposed=true;abort.abort();draw=()=>{};holder.destroy({children:true});};
 });
 onMount(()=>{let raf=0,last=performance.now();const tick=(now:number)=>{const dt=Math.min(.05,(now-last)/1000);last=now;if(props.active){clock+=dt;draw(clock);}raf=requestAnimationFrame(tick);};raf=requestAnimationFrame(tick);return()=>{cancelAnimationFrame(raf);root.destroy({children:true});};});
</script>
