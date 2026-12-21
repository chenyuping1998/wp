<script lang="ts">
 import { Assets, Container, MeshSimple, Rectangle, Sprite, Texture } from 'pixi.js';
 // 2026-11-25: the flames are cel-animated flipbooks (design/qa_scene/make_fire.py), not warped drawings
 import fireSpec from '../game/fireFlipbook.json';
 import { getContextParent } from 'pixi-svelte';
 import { onMount } from 'svelte';
 import { createSceneEvents, type SceneItem } from '../game/sceneEvents';
 // 2026-11-23: Blender relights of this scene's painting (game/sceneLight.ts, built by
 // wp/tools/blender-fx/render_wa_light.py + pack_wa_light.py)
 import sceneLightSpec from '../game/sceneLight.json';
 import { createSceneLight, type SceneLightSpec } from '../game/sceneLight';
 import { acquire, release } from '../game/sceneTextures';
 const HIDE=new Set(['raven_wing_far','raven_body','raven_head','raven_wing_near']);
 type Props={scene:'mg'|'fg';orient:'land'|'port';x:number;y:number;scale:number;active:boolean;cropL?:number;cropR?:number;wash?:unknown};
 const props:Props=$props();
 // Background passes a per-frame transform spread. Read the stable primitive
 // through a derived value so that movement never restarts network loading.
 const sceneKey=$derived(props.scene);
 type Part={name:string;image:string;uv:number[];indices:number[];count:number;offset:number;repeat:boolean};
 type Track={fps:number;frames:number;stride:number;meshes:Part[]};
 // 2026-12-19 (Engine: iPhone 12 crashed in Free Spins): a scene's textures stayed in the Assets cache after
 // its SceneLife unmounted, so in FG the base scene and the FG scene were both held. Each scene now unloads
 // what it loaded when it goes. SHARED files are also used elsewhere (fjShield sprites, the intro card).
 const SHARED=/wall_shield_\d\.png$/;
 const parent=getContextParent();const root=new Container();parent.addToParent(root);
 let clock=0;let draw:(t:number)=>void=()=>{};
 $effect(()=>{root.position.set(props.x,props.y);root.scale.set(props.scale);});
 $effect(()=>{
  const scene=sceneKey;const abort=new AbortController();let disposed=false;const holder=new Container();root.addChild(holder);
  const prefix=`${import.meta.env.BASE_URL}assets/artBriefMotion/${scene}/`;
  const held:string[]=[];const load=(url:string)=>{if(SHARED.test(url))return Assets.load<Texture>(url);held.push(url);return acquire(url);};
  (async()=>{
   const plate=load(prefix+'images/00_base.jpg').then(texture=>{if(!disposed)holder.addChild(new Sprite({texture}));});
   const [,jr,br]=await Promise.all([plate,fetch(prefix+'scene.json',{signal:abort.signal}),fetch(prefix+'tracks.bin',{signal:abort.signal})]);
   if(!jr.ok||!br.ok)throw Error('Blender backdrop tracks missing');
   const meta:Track=await jr.json();const values=new Float32Array(await br.arrayBuffer());if(values.length!==meta.frames*meta.stride)throw Error('Blender track length mismatch');
   const textures=await Promise.all(meta.meshes.map(p=>load(prefix+p.image)));if(disposed)return;
   const last=meta.frames-1;
   const items=meta.meshes.map((p,i)=>{if(p.repeat)textures[i].source.style.addressMode='repeat';const uv=new Float32Array(p.uv);const vertices=new Float32Array(p.count);const mesh=new MeshSimple({texture:textures[i],vertices,uvs:uv,indices:new Uint32Array(p.indices)});holder.addChild(mesh);
    // Loop seam: a part whose last frame is a few px off its first used to jump
    // there every 8 s (the fires and torches 5-6 px); those now blend back into
    // frame 0. A part that wraps from one edge to the other (the train) keeps
    // its hard cut, or it would streak across the screen for one frame.
    let seam=0;for(let j=0;j<p.count;j++)seam=Math.max(seam,Math.abs(values[last*meta.stride+p.offset+j]-values[p.offset+j]));
    // 2026-11-29 (user: no raven in Fjord Saga's backdrop): its four parts stay loaded (the track layout is fixed) but never show; the painting under it is clean
    if(HIDE.has(p.name))mesh.visible=false;
    const item:SceneItem={name:p.name,vertices,alpha:1};
    return {p,mesh,uv,vertices,item,wrap:seam<24};});
   const byName=new Map(items.map(({item})=>[item.name,item]));
   // the light goes right above the painted base and under every moving object, so it
   // lights the wall and floor, not the pigeons; `hide` drops loop meshes it replaces
   // (the museum's flat white moonbeam, which read as painted on)
   const lightSpec=(sceneLightSpec as unknown as Record<string,SceneLightSpec&{hide?:string[]}>)[scene];
   const light=createSceneLight(lightSpec,prefix,load);
   holder.addChildAt(light.container,items.length?holder.getChildIndex(items[0].mesh)+1:holder.children.length);
   const hidden=new Set(lightSpec?.hide??[]);
   for(const {mesh,item} of items)if(hidden.has(item.name))mesh.visible=false;
   type Fire={name:string;replaces:string[];atlas:string;frames:number;cols:number;fps:number;cell:number[];box:number[]};
   const fireList=((fireSpec as unknown as {scenes:Record<string,Fire[]>}).scenes[scene]??[]);
   const fires=await Promise.all(fireList.map(async f=>{const sheet=await load(prefix+f.atlas);
    const frames=Array.from({length:f.frames},(_,i)=>new Texture({source:sheet.source,frame:new Rectangle((i%f.cols)*f.cell[0],Math.floor(i/f.cols)*f.cell[1],f.cell[0],f.cell[1])}));
    const sprite=new Sprite(frames[0]);sprite.position.set(f.box[0],f.box[1]);sprite.width=f.box[2];sprite.height=f.box[3];
    const first=items.find(({item})=>f.replaces.includes(item.name));
    holder.addChildAt(sprite,first?holder.getChildIndex(first.mesh):holder.children.length);
    for(const {mesh,item} of items)if(f.replaces.includes(item.name))mesh.visible=false;
    return {f,frames,sprite};}));
   if(disposed)return;
   const events=createSceneEvents(scene);
   const update=(t:number)=>{const pos=(t*meta.fps)%meta.frames;const f=Math.floor(pos);const mix=pos-f;
    for(const {p,mesh,uv,vertices,item,wrap} of items){const next=f===last?(wrap?0:f):f+1;const a=f*meta.stride+p.offset,b=next*meta.stride+p.offset;for(let j=0;j<p.count;j++)vertices[j]=values[a+j]+(values[b+j]-values[a+j])*mix;item.alpha=values[a+p.count]+(values[b+p.count]-values[a+p.count])*mix;if(p.repeat){const shift=values[a+p.count+1]+(values[b+p.count+1]-values[a+p.count+1])*mix;for(let j=0;j<uv.length;j+=2)uv[j]=p.uv[j]+shift;mesh.geometry.getBuffer('aUV').update();}}
    // occasional acts on top of the loop (game/sceneEvents.ts)
    events(t,byName);
    for(const {f,frames,sprite} of fires)sprite.texture=frames[Math.floor(t*f.fps)%f.frames];
    for(const {mesh,item} of items)mesh.alpha=item.alpha;
    light.update(t);
   };draw=update;update(clock);
  })().catch(e=>{if(!disposed)console.error('Backdrop loading failed',e);});
  return()=>{disposed=true;abort.abort();draw=()=>{};holder.destroy({children:true});
   // free the GPU and decoded copies; a later mount loads them again (from the HTTP cache)
   // (12-19 rev. 2, game/sceneTextures: held, and unloaded only once nobody has wanted them for a few
   // seconds — an immediate unload destroyed the textures of the remount FadeContainer does on open: black screen)
   release(held);};
 });
 onMount(()=>{let raf=0,last=performance.now();const tick=(now:number)=>{const dt=Math.min(.05,(now-last)/1000);last=now;if(props.active){clock+=dt;draw(clock);}raf=requestAnimationFrame(tick);};raf=requestAnimationFrame(tick);return()=>{cancelAnimationFrame(raf);root.destroy({children:true});};});
</script>
