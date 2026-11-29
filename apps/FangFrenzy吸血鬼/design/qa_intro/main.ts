import {mount,unmount} from 'svelte';
import {Application,Assets} from 'pixi.js';
import Harness from './Harness.svelte';
import {dimensions} from './fixture.svelte';
await document.fonts.load('400 48px "Lilita One"');await document.fonts.ready;
const app=new Application();
await app.init({width:innerWidth,height:innerHeight,resolution:devicePixelRatio,autoDensity:true,antialias:true,background:'#130d20',preference:'webgl'});
document.body.appendChild(app.canvas);
function resize(){const portrait=innerWidth/innerHeight<1.2;dimensions.width=portrait?800:1422;dimensions.height=portrait?1422:800;app.renderer.resize(innerWidth,innerHeight);const s=Math.min(innerWidth/dimensions.width,innerHeight/dimensions.height);app.stage.scale.set(s);app.stage.position.set((innerWidth-dimensions.width*s)/2,(innerHeight-dimensions.height*s)/2);}
resize();addEventListener('resize',resize);
const paths={fangIntroMoon:'moon_body_v1.png',fangIntroWing:'wing_left_v1.png',fangIntroBackdrop:'castle_loading_far_v1.png',fangIntroCurtain:'curtain_left_v1.png'};
const assets=Object.fromEntries(await Promise.all(Object.entries(paths).map(async([key,file])=>[key,await Assets.load('/static/assets/sprites/fangIntro/'+file)])));
let instance:ReturnType<typeof mount>;
function start(){instance=mount(Harness,{target:document.querySelector('#mount')!,props:{app,assets,onloaded:()=>{unmount(instance);document.querySelector('#status')!.textContent='CONTINUE OK · loading preview only · reload to replay';}}});document.querySelector('#status')!.textContent='READY · loading preview only · click / Space to test exit';}
start();
addEventListener('beforeunload',()=>{unmount(instance);app.destroy(true);});
