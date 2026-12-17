<script lang="ts">
 import {Container as PixiContainer,Sprite,Graphics,Mesh,MeshGeometry,Rectangle,Texture} from 'pixi.js';
 import {getContextApp,getContextParent} from 'pixi-svelte';
 import {onMount} from 'svelte';
 import {getContext} from '../game/context';
 import {sceneLight} from '../game/sceneLight';
 import {VOLT_PROPS,propMotion,cableDisplacement,lampPoint,type VoltScene} from '../game/voltBackground';
 import {drawVoltAtmosphere} from '../game/voltAtmosphereDrawing';
 import {stormAt,STORM_SCENES,STRIKES,STORM_COLS,STORM_FRAMES,type StrikeName} from '../game/voltStorm';
 const {mode,x,y,width,height,active=true}:{mode:VoltScene;x:number;y:number;width:number;height:number;active?:boolean}=$props();
 const app=getContextApp(),parent=getContextParent(),context=getContext();
 let lastWin=-Infinity;
 context.eventEmitter.subscribeOnMount({winLinesShow:({audible})=>{if(audible)lastWin=performance.now();}});
 onMount(()=>{
  const root=new PixiContainer();root.label=`Volt ${mode} independent background objects`;root.eventMode='none';parent.parent.addChild(root);
  const assets=app.stateApp.loadedAssets??{};
  // Lightning in the window or opening: the painted clouds relit and a bolt, rendered in Blender, add-blended over
  // the sky; the same flash lights the hall (the floor under the base window, the stone round the other openings).
  const storm=STORM_SCENES[mode],[fw,fh]=storm.frame;
  const strikes:Partial<Record<StrikeName,Texture[]>>={};
  STRIKES.forEach((name,k)=>{
   const sheet=assets[storm.keys[k]] as Texture|undefined;if(!sheet)return;
   strikes[name]=Array.from({length:STORM_FRAMES},(_,i)=>new Texture({source:sheet.source,frame:new Rectangle((i%STORM_COLS)*fw,Math.floor(i/STORM_COLS)*fh,fw,fh)}));
  });
  const sky=strikes.near?new Sprite(strikes.near[0]):null;
  if(sky){const [wx,wy,ww,wh]=storm.window;sky.label=`Volt ${mode} lightning (Blender)`;sky.position.set(wx,wy);sky.setSize(ww,wh);sky.blendMode='add';sky.visible=false;root.addChild(sky);}
  const lightTexture=assets[storm.light] as Texture|undefined;
  const floor=lightTexture?new Sprite(lightTexture):null;
  if(floor){const [lx,ly,lw,lh]=storm.lightBox;floor.label=`Volt ${mode} lightning in the hall (Blender)`;floor.position.set(lx,ly);floor.setSize(lw,lh);floor.blendMode='add';floor.tint=0x9fdcff;floor.alpha=0;root.addChild(floor);}
  const parts=VOLT_PROPS[mode].map(p=>{
   const texture=assets[p.texture] as Texture|undefined;if(!texture)throw new Error(`Missing Volt background texture: ${p.texture}`);
   const node=new Sprite(texture);node.label=`Volt ${p.id} ${p.motion}`;node.anchor.set(...p.pivot);node.setSize(p.w,p.h);
   const deform=p.texture==='voltCables'?'cable':p.texture==='voltLamp'?'lamp':null;
   let geometry:MeshGeometry|undefined,mesh:Mesh|undefined;
   const cols=deform==='cable'?24:6,rows=deform==='cable'?6:28;
   if(deform){
    const positions=new Float32Array((cols+1)*(rows+1)*2),uvs=new Float32Array(positions.length),indices:number[]=[];
    for(let row=0;row<=rows;row++)for(let col=0;col<=cols;col++){
     const k=(row*(cols+1)+col)*2;positions[k]=p.w*col/cols;positions[k+1]=p.h*row/rows;uvs[k]=col/cols;uvs[k+1]=row/rows;
     if(row<rows&&col<cols){const v=row*(cols+1)+col;indices.push(v,v+1,v+cols+1,v+1,v+cols+2,v+cols+1);}
    }
    geometry=new MeshGeometry({positions,uvs,indices:new Uint32Array(indices)});mesh=new Mesh({geometry,texture});
    mesh.label=`Volt ${p.id} ${deform==='cable'?'pinned cable':'fixed ceiling lamp'} mesh`;mesh.position.set(p.x,p.y);root.addChild(mesh);
   }else root.addChild(node);
   return{p,node,geometry,mesh,deform,cols,rows};
  });
  const fx=new Graphics() as Graphics &{voltAtmosphereFrame?:{filaments:number}};
  fx.label=`Volt ${mode} lightning filaments and instruments`;root.addChild(fx);
  let elapsed=0,previous=performance.now();
  const tick=()=>{
   const now=performance.now(),dt=Math.min(100,Math.max(0,now-previous));previous=now;
   root.position.set(x,y);root.scale.set(width/1920,height/1080);
   if(!active){fx.clear();if(sky)sky.visible=false;if(floor)floor.alpha=0;return;}
   elapsed+=dt;
   for(const {p,node,geometry,deform,cols,rows}of parts){
    const m=propMotion(p,elapsed);node.position.set(p.x+p.w*p.pivot[0],p.y+p.h*p.pivot[1]);node.rotation=m.angle;
    if(geometry){
     const vertices=geometry.getBuffer('aPosition').data as Float32Array;
     for(let row=0;row<=rows;row++)for(let col=0;col<=cols;col++){
      const k=(row*(cols+1)+col)*2,u=col/cols,xx=p.w*u,yy=p.h*row/rows;
      if(deform==='lamp'){const point=lampPoint(p,elapsed,xx,yy);vertices[k]=point[0];vertices[k+1]=point[1];}
      else{vertices[k]=xx;vertices[k+1]=yy+cableDisplacement(p,elapsed,u);}
     }
     geometry.getBuffer('aPosition').update();
    }
   }
   fx.voltAtmosphereFrame=drawVoltAtmosphere(fx,mode,elapsed,Math.max(0,1-(now-lastWin)/900));
   const strike=sky?stormAt(elapsed):null;
   if(sky){sky.visible=!!strike;if(strike)sky.texture=strikes[strike.name]![strike.frame];}
   if(floor)floor.alpha=strike?storm.room[strike.name][strike.frame]*storm.lightStrength:0;
   if(active)sceneLight.flash=strike?storm.room[strike.name][strike.frame]:0;
  };
  tick();const ticker=app.stateApp.pixiApplication?.ticker;ticker?.add(tick);
  return()=>{ticker?.remove(tick);for(const list of Object.values(strikes))for(const t of list??[])t.destroy(false);root.removeFromParent();root.destroy({children:true});for(const p of parts){p.geometry?.destroy();if(p.mesh)p.node.destroy();}};
 });
</script>
