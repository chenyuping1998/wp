<script lang="ts">
 import { Assets, Container, MeshSimple, Sprite, Texture } from 'pixi.js';
 import { getContextParent } from 'pixi-svelte';
 import { onMount } from 'svelte';
 import { createSceneEvents, type SceneItem } from '../game/sceneEvents';
 // 2026-11-23: Blender relights of this scene's painting (game/sceneLight.ts, built by
 // wp/tools/blender-fx/render_wa_light.py + pack_wa_light.py)
 import sceneLightSpec from '../game/sceneLight.json';
 import { createSceneLight, type SceneLightSpec } from '../game/sceneLight';
 import type { CeilingPlacement } from '../game/sceneFloor';
 import { createGalleryFace } from '../game/galleryFaces';
 import { createGalleryAir } from '../game/galleryAir';
 import { reelLand } from '../game/reelLand.svelte';
 type Props={scene:'mg'|'fg';x:number;scaleX:number;scaleY:number;ceiling?:CeilingPlacement;active:boolean};
 const props:Props=$props();
 // Background passes a per-frame transform spread. Read the stable primitive
 // through a derived value so that movement never restarts network loading.
 const sceneKey=$derived(props.scene);
 type Part={name:string;image:string;uv:number[];indices:number[];count:number;offset:number;repeat:boolean};
 type Track={fps:number;frames:number;stride:number;meshes:Part[]};
 const parent=getContextParent();const root=new Container();parent.addToParent(root);
 let clock=0;let draw:(t:number)=>void=()=>{};
 $effect(()=>{root.x=props.x;root.scale.set(props.scaleX,props.scaleY);});
 $effect(()=>{
  const scene=sceneKey;const abort=new AbortController();let disposed=false;const holder=new Container();root.addChild(holder);
  const prefix=`${import.meta.env.BASE_URL}assets/artBriefMotion/${scene}/`;
  (async()=>{
   const plate=Assets.load<Texture>(prefix+'images/00_base.jpg').then(texture=>{if(!disposed)holder.addChild(new Sprite({texture}));});
   const [,jr,br]=await Promise.all([plate,fetch(prefix+'scene.json',{signal:abort.signal}),fetch(prefix+'tracks.bin',{signal:abort.signal})]);
   if(!jr.ok||!br.ok)throw Error('Blender backdrop tracks missing');
   const meta:Track=await jr.json();const values=new Float32Array(await br.arrayBuffer());if(values.length!==meta.frames*meta.stride)throw Error('Blender track length mismatch');
   const textures=await Promise.all(meta.meshes.map(p=>Assets.load<Texture>(prefix+p.image)));if(disposed)return;
   const last=meta.frames-1;
   const items=meta.meshes.map((p,i)=>{if(p.repeat)textures[i].source.style.addressMode='repeat';const uv=new Float32Array(p.uv);const vertices=new Float32Array(p.count);
    const face = createGalleryFace(p.name);
    const renderVertices=face?new Float32Array(face.uvs.length):vertices;
    const mesh=new MeshSimple({label:p.name,texture:textures[i],vertices:renderVertices,uvs:face?.uvs??uv,indices:new Uint32Array(face?.indices??p.indices)});holder.addChild(mesh);
    // Loop seam: a part whose last frame is a few px off its first used to jump
    // there every 8 s (the fires and torches 5-6 px); those now blend back into
    // frame 0. A part that wraps from one edge to the other (the train) keeps
    // its hard cut, or it would streak across the screen for one frame.
    let seam=0;for(let j=0;j<p.count;j++)seam=Math.max(seam,Math.abs(values[last*meta.stride+p.offset+j]-values[p.offset+j]));
    const item:SceneItem={name:p.name,vertices,alpha:1};
    return {p,mesh,uv,vertices,item,face,renderVertices,wrap:seam<24};});
   const byName=new Map(items.map(({item})=>[item.name,item]));
   const ceilingMeshes = items.filter(({p}) => scene === 'mg'
    ? p.name === 'chandelier' || p.name === 'chandelier_light' : p.name === 'moon');
   const bustBody = byName.get('small_bust_body');
   // the light goes right above the painted base and under every moving object, so it
   // lights the wall and floor, not the pigeons; `hide` drops loop meshes it replaces
   // (the museum's flat white moonbeam, which read as painted on)
   const lightSpec=(sceneLightSpec as unknown as Record<string,SceneLightSpec&{hide?:string[]}>)[scene];
   const light=createSceneLight(lightSpec,prefix);
   holder.addChildAt(light.container,items.length?holder.getChildIndex(items[0].mesh)+1:holder.children.length);
   const air = createGalleryAir(scene);
   const fixtureIndex = ceilingMeshes.length ? holder.getChildIndex(ceilingMeshes[0].mesh) : holder.children.length;
   holder.addChildAt(air.room, Math.max(holder.getChildIndex(light.container) + 1, fixtureIndex));
   holder.addChildAt(air.architecture, holder.getChildIndex(light.container) + 1);
   const hidden=new Set(lightSpec?.hide??[]);
   for(const {mesh,item} of items)if(hidden.has(item.name))mesh.visible=false;
   const events=createSceneEvents(scene);
   const update=(t:number)=>{const pos=(t*meta.fps)%meta.frames;const f=Math.floor(pos);const mix=pos-f;
    for(const {p,mesh,uv,vertices,item,wrap} of items){const next=f===last?(wrap?0:f):f+1;const a=f*meta.stride+p.offset,b=next*meta.stride+p.offset;for(let j=0;j<p.count;j++)vertices[j]=values[a+j]+(values[b+j]-values[a+j])*mix;item.alpha=values[a+p.count]+(values[b+p.count]-values[a+p.count])*mix;if(p.repeat){const shift=values[a+p.count+1]+(values[b+p.count+1]-values[a+p.count+1])*mix;for(let j=0;j<uv.length;j+=2)uv[j]=p.uv[j]+shift;mesh.geometry.getBuffer('aUV').update();}}
    // occasional acts on top of the loop (game/sceneEvents.ts)
    events(t,byName);
    const ceiling = props.ceiling;
    if (ceiling) {
     for (const {mesh} of ceilingMeshes) {
      mesh.position.set(ceiling.x, ceiling.y);
      mesh.scale.set(ceiling.scale);
     }
    }
    for (const {mesh,item,face,renderVertices} of items) {
     face?.update(t, item.vertices, renderVertices, item.name === 'small_bust_head' ? bustBody?.vertices : undefined);
     mesh.alpha=item.alpha;
    }
    light.update(t);
    air.update(t, ceiling, (performance.now() - reelLand.latest) / 1000);
   };draw=update;update(clock);
  })().catch(e=>{if(!disposed)console.error('Backdrop loading failed',e);});
  return()=>{disposed=true;abort.abort();draw=()=>{};holder.destroy({children:true});};
 });
 onMount(()=>{let raf=0,last=performance.now();const tick=(now:number)=>{const dt=Math.min(.05,(now-last)/1000);last=now;if(props.active){clock+=dt;draw(clock);}raf=requestAnimationFrame(tick);};raf=requestAnimationFrame(tick);return()=>{cancelAnimationFrame(raf);root.destroy({children:true});};});
</script>
