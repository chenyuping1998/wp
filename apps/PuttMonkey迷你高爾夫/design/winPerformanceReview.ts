import sampleData from './win-performance-sample.json';
import { Application, Assets, Container, Graphics, Mesh, MeshGeometry, Sprite, Text } from 'pixi.js';
import { MESH_WINS } from '../src/game/meshWin';
import { buildRig, skin, type Rig } from '../src/game/meshWin/meshRig';
import { drawInkFx, HAS_INK_FX } from '../src/game/meshWin/inkFx';
import { cellKey, createWinPlan, winViewAt, type WinAward } from '../src/game/winChoreography';
import { drawWayPerformance, drawWinScorePlate } from '../src/game/drawWayPerformance';

const size = 140, width = 700, height = 560;
const board = sampleData.board;
const awards: WinAward[] = sampleData.wins;
const sample = document.querySelector<HTMLSelectElement>('#sample')!;
const pace = document.querySelector<HTMLSelectElement>('#pace')!;
const speed = document.querySelector<HTMLSelectElement>('#speed')!;
const slider = document.querySelector<HTMLInputElement>('#seek')!;
const play = document.querySelector<HTMLButtonElement>('#play')!;
const phaseLabel = document.querySelector('#phase')!;
const timeLabel = document.querySelector('#time-label')!;
const names: Record<string,string> = { H1:'風車',H2:'恐龍',H3:'球袋',H4:'檸檬飲料',L1:'A 字母旗',W:'Wild' };
const phases: Record<string,string> = { overview:'得分位置總覽',prepare:'聚焦與預備動作',perform:'接力主動作',count:'得分揭曉與累加',resolve:'分數確認・獎圖回正',release:'收勢與交棒',handoff:'交棒',summary:'本回合合計' };
const options = () => ({ speed:pace.value === 'turbo' ? 2.5 : pace.value === 'fast' ? 1.6 : 1, turbo:pace.value === 'turbo', fast:pace.value === 'fast', beatMs:125,reels:5,rows:4,
	actor:(cell:{reel:number;row:number}) => { const symbol=board[cell.reel][cell.row-1], spec=MESH_WINS[symbol]; return {symbol,durationMs:spec.durationMs,hitMs:spec.hitMs}; } });
const chosen = () => sample.value === 'single' ? [awards[0]] : sample.value === 'flags' ? [awards[2]] : awards;
let plan = createWinPlan(chosen(),options()), time=0, playing=true, previous=performance.now();
const reset = () => { plan=createWinPlan(chosen(),options()); time=0; slider.max=String(plan.duration); playing=true; play.textContent='暫停'; };
sample.onchange=pace.onchange=reset;
document.querySelector<HTMLButtonElement>('#restart')!.onclick=reset;
play.onclick=()=>{playing=!playing;play.textContent=playing?'暫停':'播放';};
document.querySelector<HTMLButtonElement>('#step')!.onclick=()=>{playing=false;play.textContent='播放';time=Math.min(plan.duration,time+1000/60);};
slider.oninput=()=>{playing=false;play.textContent='播放';time=Number(slider.value);};
document.querySelectorAll<HTMLButtonElement>('[data-beat]').forEach(button=>button.onclick=()=>{
	const group=winViewAt(plan,time).group??plan.groups[0];
	const target=button.dataset.beat;
	time=target==='summary'?plan.summary+160:target==='next'?(plan.groups[group.index+1]?.focus??plan.summary)+50
		:target==='trace'?Math.min(...group.acts.map(a=>a.hit))+80:target==='score'?group.score+160:target==='release'?group.release-60:group.focus+100;
	playing=false;play.textContent='播放';
});

const app=new Application();
await app.init({width:760,height:670,backgroundAlpha:0,antialias:true,resolution:Math.min(devicePixelRatio,2),autoDensity:true});
document.querySelector('#board')!.append(app.canvas);
const frame=new Graphics().roundRect(8,8,744,646,22).fill(0xfff4dc).stroke({color:0x132f26,width:5});
frame.roundRect(16,16,728,630,18).stroke({color:0xd76338,width:2});app.stage.addChild(frame);
const stage=new Container();stage.position.set(26,25);app.stage.addChild(stage);
const floor=new Container(), scrim=new Graphics(), acting=new Container(), routes=new Graphics();
stage.addChild(floor,scrim,acting,routes);
const score=new Container();score.position.set(width/2,height+28);stage.addChild(score);
const plate=new Graphics();drawWinScorePlate(plate,size);score.addChild(plate);
const caption=new Text({text:'',anchor:{x:0,y:0.5},style:{fontFamily:'Arial',fontSize:20,fontWeight:'bold',fill:0x173c30}});
caption.x=-size*1.86;score.addChild(caption);
const money=new Text({text:'',anchor:{x:1,y:0.5},style:{fontFamily:'Arial',fontSize:29,fontWeight:'bold',fill:0x173c30}});
money.x=size*1.9;score.addChild(money);

type Actor={name:string;key:string;staticArt:Sprite;holder:Container;mesh:Mesh;geometry:MeshGeometry;positions:Float32Array;rig:Rig;ink:Graphics;rotor?:Sprite;hub?:number;roller?:Sprite;clip?:Graphics};
const actors:Actor[]=[];
const pathFor=(name:string,dynamic=false)=>{
	const spec=MESH_WINS[name];
	if(!dynamic&&/^L\d$/.test(name))return`/assets/sprites/sushiSymbols/${name.toLowerCase()}_flag_v2.png`;
	if(!dynamic)return`/assets/sprites/sushiSymbols/${name.toLowerCase()}.png`;
	return`/assets/sprites/${spec.art}`;
};
for(let reel=0;reel<5;reel++)for(let row=1;row<=4;row++){
	const name=board[reel][row-1], spec=MESH_WINS[name];
	const x=(reel+.53)*size,y=(row-.5)*size;
	const card=new Graphics().roundRect(x-67,y-67,134,134,7).fill(0xfff9e8).stroke({color:0xb5b28c,width:1});floor.addChild(card);
	const staticArt=new Sprite(await Assets.load(pathFor(name)));staticArt.anchor.set(.5);staticArt.width=staticArt.height=size;staticArt.position.set(x,y);floor.addChild(staticArt);
	const rig=buildRig(spec.rig),positions=new Float32Array(rig.rest);
	const geometry=new MeshGeometry({positions,uvs:rig.uvs,indices:rig.indices});
	const mesh=new Mesh({geometry,texture:await Assets.load(pathFor(name,true))});
	const holder=new Container();holder.scale.set(size/256);holder.position.set(x-size/2,y-size/2);holder.addChild(mesh);acting.addChild(holder);
	const ink=new Graphics();
	const actor:Actor={name,key:cellKey({reel,row}),staticArt,holder,mesh,geometry,positions,rig,ink};
	if(spec.spinner){
		actor.rotor=new Sprite(await Assets.load('/assets/sprites/sushiSymbols/h1_sails.png'));
		actor.rotor.anchor.set(spec.spinner.hub[0]/256,spec.spinner.hub[1]/256);holder.addChild(actor.rotor);
		let best=Infinity;for(let v=0;v<rig.rest.length;v+=2){const d=Math.hypot(rig.rest[v]-spec.spinner.hub[0],rig.rest[v+1]-spec.spinner.hub[1]);if(d<best){best=d;actor.hub=v;}}
	}
	if(spec.roller){
		actor.roller=new Sprite(await Assets.load('/assets/sprites/sushiSymbols/flag_ball.png'));actor.roller.anchor.set(.5);
		actor.clip=new Graphics();holder.addChild(actor.clip,actor.roller);
	}
	holder.addChild(ink);actors.push(actor);
}
reset();
const render=()=>{
	const view=winViewAt(plan,time),lit=new Set(view.cells.map(cellKey)),group=view.group;
	scrim.clear();
	for(let r=0;r<5;r++)for(let row=1;row<=4;row++)if(!lit.has(cellKey({reel:r,row})))scrim.rect((r+.03)*size,(row-1)*size,size,size);
	scrim.fill({color:0x05070a,alpha:view.dim});
	for(const actor of actors){
		const act=group?.acts.find(a=>cellKey(a.cell)===actor.key);
		const on=!!act&&time>=act.start&&time<act.end;
		actor.staticArt.visible=!on;actor.holder.visible=on;
		if(!on)continue;
		const t=(time-act!.start)*group!.rate,spec=MESH_WINS[actor.name],pose=spec.pose(actor.rig,t);
		skin(actor.rig,pose,spec.feetY,actor.positions);actor.geometry.getBuffer('aPosition').update();
		if(HAS_INK_FX.has(actor.name))drawInkFx(actor.ink,actor.name,spec.effectTime?.(t)??t,spec.feetY,pose.rigid);
		if(actor.rotor&&spec.spinner&&actor.hub!==undefined){
			const i=actor.hub;actor.rotor.position.set(actor.positions[i]+spec.spinner.hub[0]-actor.rig.rest[i],actor.positions[i+1]+spec.spinner.hub[1]-actor.rig.rest[i+1]);
			actor.rotor.rotation=(spec.spinner.turn(t)+pose.rigid.rot)*Math.PI/180;
			actor.rotor.width=actor.rotor.height=256*pose.rigid.pop*Math.sqrt(Math.abs(pose.rigid.sx*pose.rigid.sy));
		}
		if(actor.roller&&actor.clip&&spec.roller){
			const b=spec.roller.at(t);actor.roller.position.set(b.x,b.y);actor.roller.rotation=b.rot*Math.PI/180;actor.roller.width=actor.roller.height=spec.roller.size*b.scale;actor.roller.alpha=b.alpha;
			actor.clip.clear();if(b.clipY!==undefined){actor.clip.rect(0,0,256,b.clipY).fill(0xffffff);actor.roller.mask=actor.clip;}else actor.roller.mask=null;
			actor.clip.visible=b.clipY!==undefined;
		}
	}
	drawWayPerformance(routes,plan,time,size);
	score.alpha=view.alpha;
	caption.text=view.phase==='summary'?'TOTAL WIN':group?`${names[group.award.symbol]} · ${group.award.ways} WAYS · ${group.index+1}/${plan.groups.length}`:'WINNING WAYS';
	money.text=['count','resolve','release','summary'].includes(view.phase)?`$${(view.amount/100).toFixed(2)}`:'';
	money.scale.set(1);money.scale.set(Math.min(1,size*1.45/Math.max(1,money.width)));
	caption.scale.set(1);caption.scale.set(Math.min(1,size*1.9/Math.max(1,caption.width)));
	phaseLabel.textContent=`${phases[view.phase]}${group?` ｜ 第 ${group.index+1} 組：${names[group.award.symbol]}`:''}`;
	slider.value=String(Math.min(time,plan.duration));timeLabel.textContent=`${(Math.min(time,plan.duration)/1000).toFixed(2)} / ${(plan.duration/1000).toFixed(2)}s`;
};
app.ticker.add(()=>{
	const now=performance.now();if(playing)time=(time+Math.min(80,now-previous)*Number(speed.value))%(plan.duration+650);previous=now;render();
});
