import {Application,Assets,Rectangle} from 'pixi.js';
import {SpineCastFigure} from '../../../../src/game/spineCastFigure';
const app=new Application();await app.init({width:480,height:860,backgroundAlpha:0,antialias:true,resolution:1,autoStart:false,preference:'webgl'});document.body.append(app.canvas);app.stop();
let fig:SpineCastFigure|null=null,clock=0;
const seeded=()=>{let seed=7;Math.random=()=>((seed=seed*16807%2147483647)/2147483647)};
const mount=async(base:string,who:string,clip:string)=>{
 fig?.destroy();seeded();const url=`${base}/assets/castLayers/v6/${who}`;const rig=await(await fetch(url+'/cast.spine.json')).json();const textures={};for(const l of rig.cast.layers)textures[l.name]=await Assets.load(url+'/'+l.name+'.png');
 seeded();fig=new SpineCastFigure(rig,textures,'qa-'+who);const b=fig.figureBox,s=Math.min(440/(rig.cast.envelope[1]-rig.cast.envelope[0]),810/(b[3]-b[1]));fig.view.scale.set(s);fig.view.x=240-(b[0]+b[2])/2*s;fig.view.y=25-b[1]*s;app.stage.addChild(fig.view);clock=0;fig.update(0);if(clip!=='idle')fig.director.overlayPlay(clip,1);return {clips:fig.skeleton.data.animations.map(a=>({name:a.name,duration:a.duration})),rig:rig.cast};
};
const frame=async(ms:number)=>{while(clock+1e-5<ms){clock=Math.min(ms,clock+1000/60);fig!.update(clock)}app.renderer.render(app.stage);return await app.renderer.extract.base64({target:app.stage,frame:new Rectangle(0,0,480,860),resolution:1,format:'png'});};
const metrics=(ms:number)=>{while(clock+1e-5<ms){clock=Math.min(ms,clock+1000/60);fig!.update(clock)}return fig!.skeleton.bones.map(b=>b.getAppliedPose().rotation)};
const react=(kind:string)=>fig!.react(kind as any);(window as any).__castQA={mount,frame,metrics,react};
