import {mount,unmount} from 'svelte';
import {Application,Assets} from 'pixi.js';
import * as Spine from '@esotericsoftware/spine-pixi-v8';
import Harness from './Harness.svelte';
import {dimensions} from './fixture.svelte';
import gameAssets from '../../src/game/assets';
await document.fonts.load('400 48px "Lilita One"');await document.fonts.ready;
const app=new Application();
await app.init({width:innerWidth,height:innerHeight,resolution:devicePixelRatio,autoDensity:true,antialias:true,background:'#130d20',preference:'webgl'});
document.body.appendChild(app.canvas);
function resize(){const portrait=innerWidth/innerHeight<1.2;dimensions.width=portrait?800:1422;dimensions.height=portrait?1422:800;app.renderer.resize(innerWidth,innerHeight);const s=Math.min(innerWidth/dimensions.width,innerHeight/dimensions.height);app.stage.scale.set(s);app.stage.position.set((innerWidth-dimensions.width*s)/2,(innerHeight-dimensions.height*s)/2);}
resize();addEventListener('resize',resize);
const paths={"fangBatBody":"sprites/fangActingV2/bat_body.png","fangBatBlink":"sprites/fangActingV2/bat_blink.png","fangBatWingL":"sprites/fangActingV2/bat_wing_l.png","fangBatWingR":"sprites/fangActingV2/bat_wing_r.png","fangGobletBody":"sprites/fangActingV2/goblet_body.png","fangGobletUmbrella":"sprites/fangActingV2/goblet_umbrella.png","fangGobletStraw":"sprites/fangActingV2/goblet_straw.png","fangGobletLiquid":"sprites/fangActingV2/goblet_liquid.png","fangGarlicBody":"sprites/fangActingV2/garlic_body.png","fangGarlicBlink":"sprites/fangActingV2/garlic_blink.png","fangGarlicGrin":"sprites/fangActingV2/garlic_grin.png","fangGarlicSprout":"sprites/fangActingV2/garlic_sprout.png","fangGarlicCloveL":"sprites/fangActingV2/garlic_clove_l.png","fangGarlicCloveR":"sprites/fangActingV2/garlic_clove_r.png","fangWildBody":"sprites/fangActingV2/wild_body.png","fangWildHead":"sprites/fangActingV2/wild_head.png","fangWildHeadBlink":"sprites/fangActingV2/wild_head_blink.png","fangWildHeadLaugh":"sprites/fangActingV2/wild_head_laugh.png","fangWildHeadScared":"sprites/fangActingV2/wild_head_scared.png","fangCountCape":"spines/fangCount/cape_back.png","fangCoffinBody":"sprites/fangSymbols/coffin_body.png","fangCoffinLid":"sprites/fangSymbols/coffin_lid.png","fangWildBlink":"sprites/fangSymbols/w_blink.png","fangWildLaugh":"sprites/fangSymbols/w_laugh.png","fangWildScared":"sprites/fangSymbols/w_scared.png","fangL1Letter":"sprites/fangSymbols/l1_letter.png","fangL1Recess":"sprites/fangSymbols/l1_plate.png","fangL2Letter":"sprites/fangSymbols/l2_letter.png","fangL2Recess":"sprites/fangSymbols/l2_plate.png","fangL3Letter":"sprites/fangSymbols/l3_letter.png","fangL3Recess":"sprites/fangSymbols/l3_plate.png","fangL4Letter":"sprites/fangSymbols/l4_letter.png","fangL4Recess":"sprites/fangSymbols/l4_plate.png","fangL5Letter":"sprites/fangSymbols/l5_letter.png","fangL5Recess":"sprites/fangSymbols/l5_plate.png","fangIntroMoon":"sprites/fangIntro/moon_body_v1.png","fangIntroWing":"sprites/fangIntro/wing_left_v1.png","fangIntroBackdrop":"sprites/fangIntro/castle_loading_far_v1.png","fangIntroCurtain":"sprites/fangIntro/curtain_left_v1.png","fangBgFeature":"sprites/fangBackground/bg_feature_far_v1.png","fangBgHold":"sprites/fangBackground/bg_holdandspin_far_v2.png","fangBell":"sprites/fangBackground/bell_v1.png","fangBat":"sprites/fangActingV2/h4.png","gbFrameBg":"sprites/fangFrame/frame_bg.png","gbFrameEdge":"sprites/fangFrame/frame_edge.png","gbH1":"sprites/fangSymbols/h1.png","gbH2":"sprites/fangActingV2/h2.png","gbH3":"sprites/fangActingV2/h3.png","gbH4":"sprites/fangActingV2/h4.png","gbL1":"sprites/fangSymbols/l1.png","gbL2":"sprites/fangSymbols/l2.png","gbL3":"sprites/fangSymbols/l3.png","gbL4":"sprites/fangSymbols/l4.png","gbL5":"sprites/fangSymbols/l5.png","gbW":"sprites/fangActingV2/w.png","gbS":"sprites/fangSymbols/s.png"};
(paths as Record<string,string>).fangCapeClothTexture='sprites/fangActingV2/cape_cloth.png';
const assets=Object.fromEntries(await Promise.all(Object.entries(paths).map(async([key,file])=>[key,await Assets.load('/static/assets/'+file)])));
const countBase='/static/assets/spines/fangCount/';
const [countAtlas,countJson]=await Promise.all([Assets.load(countBase+'fangCount.atlas'),Assets.load(countBase+'fangCount.json')]);
(assets as Record<string,unknown>).gbMonkey=new Spine.SkeletonJson(new Spine.AtlasAttachmentLoader(countAtlas)).readSkeletonData(countJson);
const staticAsset = (url: string) => '/static' + new URL(url).pathname;
await Promise.all(Object.entries(gameAssets).map(async ([key, asset]) => {
 if (key.startsWith('fangWin') && asset.type === 'spine' && typeof asset.src === 'object' && 'atlas' in asset.src && 'skeleton' in asset.src) {
  const [atlas, json] = await Promise.all([Assets.load(staticAsset(asset.src.atlas)), Assets.load(staticAsset(asset.src.skeleton))]);
  (assets as Record<string,unknown>)[key] = new Spine.SkeletonJson(new Spine.AtlasAttachmentLoader(atlas)).readSkeletonData(json);
 } else if (typeof asset.src === 'string' && (['fxGlow', 'winFxBloom', 'winFxAmountFlare'].includes(key) || /^fang(?:Haze|MoonShafts|Candles|FeatureMoon|FeatureLantern|HoldSconce|HoldOrb)/.test(key) || asset.src.includes('/fangPolished/'))) {
  (assets as Record<string,unknown>)[key] = await Assets.load(staticAsset(asset.src));
 }
}));
let instance:ReturnType<typeof mount>;
function start(){instance=mount(Harness,{target:document.querySelector('#mount')!,props:{app,assets}});document.querySelector('#status')!.textContent='FANG FRENZY · 演出預覽 · 無帳戶、無下注';}
let audible=false;const cues={play:'moon_line',change:'cape_sweep',burst:'win_big'};
start();document.querySelectorAll('button[data-action]').forEach(button=>button.addEventListener('click',()=>{const action=(button as HTMLButtonElement).dataset.action!;if(action==='sound'){audible=!audible;button.textContent=audible?'音效：開':'音效：關';button.setAttribute('aria-pressed',String(audible));return;}if(audible&&cues[action as keyof typeof cues])void new Audio('/static/assets/audio/fang/'+cues[action as keyof typeof cues]+'.ogg').play();window.dispatchEvent(new CustomEvent('fang-preview',{detail:action}));}));
addEventListener('beforeunload',()=>{removeEventListener('resize',resize);unmount(instance);app.destroy(true);});

document.querySelector('#pose')?.addEventListener('change',e=>window.dispatchEvent(new CustomEvent('fang-preview-phase',{detail:(e.target as HTMLSelectElement).value})));

document.querySelector('#count-clip')?.addEventListener('change',e=>window.dispatchEvent(new CustomEvent('fang-count-clip',{detail:(e.target as HTMLSelectElement).value})));
