<script lang="ts">
 /** Native cut meshes driven by one plate-space draught; no camera drift. */
 import {Container,Sprite} from 'pixi-svelte';
 import {Container as PixiContainer,Mesh,MeshGeometry,Rectangle,Sprite as PixiSprite,Texture} from 'pixi.js';
 import {getContextApp,getContextParent} from 'pixi-svelte';
 import {onMount} from 'svelte';
 import {getContext} from '../game/context';
 import {BG_MOTION_PARTS,type BgPart} from '../game/bgMotionParts';
 import {partGrid,linenVertices,flameVertices,fireEnergy,clothVertices,decodeLinenCloth,tombWind,type LinenCloth} from '../game/mummyAmbienceMotion';
 import {LINEN_CLOTH} from '../game/linenCloth';
 import {TORCHLIGHT} from '../game/torchlight';
 import {LIVING_LINEN} from '../game/livingLinen';
 const {mode,x,y,width,height,active=true}:{mode:'base'|'feature'|'hold';x:number;y:number;width:number;height:number;active?:boolean}=$props();
 const app=getContextApp(),parent=getContextParent(),context=getContext();
 const keys={base:'mummyBaseProps',feature:'mummyFeatureProps',hold:'mummyHoldProps'} as const;
 let winStarted=-1;
 context.eventEmitter.subscribeOnMount({winLinesShow:()=>{winStarted=performance.now();}});
 onMount(()=>{
  const root=new PixiContainer();root.label=`mummy ${mode} atmosphere`;parent.parent.addChild(root);
  const assets=app.stateApp.loadedAssets??{},parts=BG_MOTION_PARTS[mode];
  // linen with a Blender cloth bake (linenCloth.ts) switches to it once decoded; until then, the procedural sway
  const meshes:Array<{p:BgPart;grid:ReturnType<typeof partGrid>;geometry:MeshGeometry;mesh:Mesh;fire:boolean;cloth?:LinenCloth|null}>=[];
  for(const [list,fire] of [[(parts.linen??[]).concat(LIVING_LINEN[mode]),false],[parts.flames,true]] as const){
   for(const p of list){
    const texture=assets[p.key] as Texture|undefined;if(!texture)continue;
    const grid=partGrid(p),geometry=new MeshGeometry(grid),mesh=new Mesh({geometry,texture});
    mesh.position.set(p.x,p.y);if(fire){mesh.blendMode='add';mesh.alpha=.25;}
    root.addChild(mesh);const item={p,grid,geometry,mesh,fire,cloth:null as LinenCloth|null};meshes.push(item);
    const baked=fire?undefined:LINEN_CLOTH[`${p.key}@${p.x},${p.y}`];
    if(baked)decodeLinenCloth(baked).then(c=>{item.cloth=c;}).catch(()=>{});
   }
  }
  const glowTex=assets.fxGlow as Texture|undefined;
  const glows=parts.flames.map(p=>{
   if(!glowTex)return null;const sprite=new PixiSprite(glowTex);sprite.anchor.set(.5);sprite.blendMode='add';sprite.tint=0xffbd78;
   sprite.position.set(p.x+p.ax*p.w,p.y+(p.ay-.35)*p.h);sprite.setSize(p.w*1.65,p.h*1.65);root.addChildAt(sprite,0);return sprite;
  });
  const embers=glowTex?parts.flames.flatMap((p,i)=>Array.from({length:3},(_,k)=>{const sprite=new PixiSprite(glowTex);sprite.anchor.set(.5);sprite.blendMode='add';sprite.tint=k===0?0xffe2a5:0xffaa62;root.addChild(sprite);return{sprite,p,seed:i*3+k};})):[];
  // torchlight on the painted stone (Blender relight, tools/blender-fx/render_torchlight.py): a pool round each
  // torch that wavers with the flame, under the cloth and the flames. Atlases load after the first screen.
  const torches=TORCHLIGHT.filter(l=>l.mode===mode).map((l,i)=>{const sprite=new PixiSprite();sprite.blendMode='add';sprite.visible=false;sprite.position.set(l.box[0],l.box[1]);root.addChildAt(sprite,0);return{l,sprite,frames:[] as Texture[],seed:i*2.3};});
  // torch smoke (Blender, tools/blender-fx/render_smoke.py): a faint trail curling up off each flame, leaning with the
  // draught. Its atlas loads after the first screen, so the frames are cut the first time they are there.
  const smokes=parts.flames.map(p=>{const sprite=new PixiSprite();sprite.anchor.set(.5,.97);sprite.tint=0x9a8a76;sprite.visible=false;root.addChild(sprite);return{sprite,p};});
  let smokeFrames:Texture[]=[];
  const cutSmoke=()=>{const atlas=(app.stateApp.loadedAssets??{}).fxSmoke as Texture|undefined;if(atlas)smokeFrames=Array.from({length:32},(_,i)=>new Texture({source:atlas.source,frame:new Rectangle((i%8)*96,Math.floor(i/8)*192,96,192)}));};
  let raf=0;const start=performance.now();
  const tick=(now:number)=>{
   // FadeContainer owns visibility, including the outgoing scene's cloth.
   if(active){
    root.position.set(x,y);root.scale.set(width/1920,height/1080);
    const t=now-start,winAge=winStarted<0?-1:now-winStarted;
    for(const item of meshes){const {p,grid,geometry,mesh,fire,cloth}=item;
     if(cloth)clothVertices(p,cloth,t,winAge,grid.uvs,grid.positions);
     else (fire?flameVertices:linenVertices)(p,t,winAge,grid.uvs,grid.positions);geometry.getBuffer('aPosition').update();
     if(fire)mesh.alpha=.4+.09*fireEnergy(t,p.x/130);
    }
    glows.forEach((s,i)=>{if(s)s.alpha=.1+.035*fireEnergy(t,parts.flames[i].x/130);});
    for(const tl of torches){
     if(!tl.frames.length){const atlas=(app.stateApp.loadedAssets??{})[tl.l.key] as Texture|undefined;if(atlas)tl.frames=Array.from({length:24},(_,i)=>new Texture({source:atlas.source,frame:new Rectangle((i%6)*320,Math.floor(i/6)*320,320,320)}));}
     if(!tl.frames.length)continue;
     tl.sprite.visible=true;tl.sprite.texture=tl.frames[Math.floor(t/1000*12+tl.seed*5)%24];tl.sprite.setSize(tl.l.box[2],tl.l.box[3]);
     tl.sprite.alpha=(.5+.1*fireEnergy(t,tl.l.box[0]/130+tl.seed))*Math.min(1,t/1500);
    }
    if(!smokeFrames.length)cutSmoke();
    smokes.forEach(({sprite,p},i)=>{
     if(!smokeFrames.length)return;
     const w=tombWind(t,p.x,winAge);sprite.visible=true;sprite.texture=smokeFrames[Math.floor((t/1000*16+i*11))%32];
     sprite.position.set(p.x+p.ax*p.w,p.y+p.h*.12);sprite.setSize(p.w*.75,p.w*1.5);sprite.skew.x=-w*.28;
     sprite.alpha=(.2+.04*fireEnergy(t,p.x/130))*Math.min(1,t/2500);
    });
    for(const {sprite,p,seed}of embers){const u=(t/(3700+seed*130)+seed*.347)%1;sprite.position.set(p.x+p.ax*p.w+Math.sin(u*5+seed)*9+u*10,p.y+p.ay*p.h-u*110);sprite.setSize(4+(seed%3),4+(seed%3));sprite.alpha=Math.sin(u*Math.PI)**2*.38;}
   }
   raf=requestAnimationFrame(tick);
  };
  raf=requestAnimationFrame(tick);
  return()=>{cancelAnimationFrame(raf);for(const f of smokeFrames)f.destroy(false);for(const tl of torches)for(const f of tl.frames)f.destroy(false);root.destroy({children:true});for(const {geometry} of meshes)geometry.destroy();};
 });
</script>
<Container {x} {y}><Sprite key={keys[mode]} {width} {height}/></Container>
