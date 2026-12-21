import type {getContextSpine} from 'pixi-svelte';
export const COUNT_CLIPS = {
 idle:4.8,wave:2.15,point:1.75,point_hold:2.6,throw:1.65,cheer:1.65,laugh:2.05,disappoint:2.1,dance:2.4,
} as const;
export type CountClip=keyof typeof COUNT_CLIPS;
// Moves added by tools/mascot-rig/inject_acting.mjs (seconds). Kept apart from COUNT_CLIPS: build_count_performance
// re-bakes every COUNT_CLIPS entry from the original template build, where these do not exist.
export const ACTING_CLIPS:Record<string,number>={nailBuff:2.4,sniffAir:2.2,steeple:1.6,toastMoon:2,capeSwirl:1.8,draculaBow:2.2,waltz:2.4,capeReveal:2.2,hiss:1.6,levitate:3,batSummon:2,collarFix:2,cowerCape:2.2,look:2.8,scratch:2.6,jolt:1.5,stretch:3,footTap:2.6,bellyScratch:2.4,nod:1,fistPump:1.5,clap:1.7,flex:2,dance2:1.6,anticipate:1.6,pointLoop:1.6,sigh:2,shock:1.7,peek:1.2,
 // 2026-11-15: nine more moves
 hopHop:1.4,headBob:2.4,yawn:3.2,wiggle:2.2,facepalm:1.8,shrug:1.4,airGuitar:2.4,stomp:2,taDa:1.8,
 drumroll:1.8,knock:1.6,salute:1.3,rubHands:1.8,bow:2,kick:1.6,sneeze:2.2,phew:1.8,nodOff:3.2,
 runInPlace:1.8,pointUp:1.6,kneeSlap:1.8,startle:1.6,ponder:2.6,muscleKiss:2,waveBoth:1.8,lassoSpin:2.4,jazzHands:1.6,
 lookout:2.4,shimmy:1.8,fingerWag:1.8,robot:2.4,bellyLaugh:2,sideStretch:3,fanSelf:2,sideStep:2,cupEar:2.4};
const clipSeconds=(name:string)=>(COUNT_CLIPS as Record<string,number>)[name]??ACTING_CLIPS[name]??1;
const LOOPING=['idle','point_hold','dance','dance2','anticipate','pointLoop','waltz'];
export const COUNT_POINT_TIME=.62;
export const COUNT_RELEASE_TIME=.42;
// Spine's scaleY getter already applies yDown; its setter accepts the raw scale.
export const countSetupScaleY=(visibleScale:number,yDown:boolean)=>visibleScale*(yDown?-1:1);
export function sampleCountHand(skeleton:ReturnType<typeof getContextSpine>['skeleton'],name:string,time:number):{x:number;y:number}|null{
 const animation=skeleton.data.findAnimation(name);if(!animation)return null;
 const Skeleton=skeleton.constructor as unknown as {new(data:typeof skeleton.data):typeof skeleton;yDown:boolean};
 const pose=new Skeleton(skeleton.data);pose.x=skeleton.x;pose.y=skeleton.y;pose.scaleX=skeleton.scaleX;pose.scaleY=countSetupScaleY(skeleton.scaleY,Skeleton.yDown);
 animation.apply(pose,0,time,false,[],1,0,0);pose.updateWorldTransform(0);
 const hand=pose.findBone('handL');return hand?{x:hand.worldX+hand.a*hand.data.length*.65,y:hand.worldY+hand.c*hand.data.length*.65}:null;
}
export function countFaceAt(name:string,time:number):'head'|'head_blink'|'head_laugh'|'head_scared'{
 const duration=clipSeconds(name),p=Math.max(0,Math.min(1,(LOOPING.includes(name)?time%duration:time)/duration));
 // the injected acting: delight, fright, or a blink on the way in
 if(name==='anticipate'){const local=time%duration;return local>1.1&&local<1.2?'head_blink':'head_scared';}
 if(name==='dance2'){const local=time%duration;return local>.5&&local<.6?'head_blink':'head_laugh';}
 if(name==='shock')return p<.76?'head_scared':p<.84?'head_blink':'head';
 if(name==='jolt')return p<.36?'head_scared':p>.5&&p<.58?'head_blink':'head';
 if(name==='sigh')return p<.06||p>.78?'head':p>.3&&p<.36?'head_blink':'head_scared';
 if(name==='clap'||name==='flex'||name==='fistPump')return p>.07&&p<.13?'head_blink':p>.17&&p<.78?'head_laugh':'head';
 if(name==='stretch')return p>.2&&p<.7?'head_blink':'head';
 if(name==='idle'||name==='point_hold'){
  const cycle=Math.floor(time/duration),local=time%duration,at=name==='idle'?[2.75,3.8,2.1,3.35][cycle%4]:1.65;
  return (local>=at&&local<at+.11)||(cycle%3===1&&local>=at+.22&&local<at+.30)?'head_blink':'head';
 }
 if(name==='dance'){const local=time%duration;return local>.49&&local<.59||local>1.7&&local<1.79?'head_blink':'head_laugh';}
 if(name==='disappoint')return p<.08||p>.88?'head':p>.59&&p<.66?'head_blink':'head_scared';
 if(name==='throw')return p>.12&&p<.18?'head_blink':p>.25&&p<.53?'head_laugh':'head';
 if(name==='cheer')return time>.12&&time<.24?'head_blink':time>=.28&&time<1.04?'head_laugh':time>=1.04&&time<1.15?'head_blink':'head';
 if(name==='laugh')return p>.13&&p<.82?(p>.51&&p<.57?'head_blink':'head_laugh'):'head';
 if(name==='wave')return p>.09&&p<.145?'head_blink':p>.21&&p<.72?'head_laugh':'head';
 // 2026-11-28 the Count's own moves (tools/mascot-rig/lib/acting.ts, GAME_ONLY)
 if(name==='capeReveal')return p>.09&&p<.14?'head_blink':p>.49&&p<.9?'head_laugh':'head';
 if(name==='hiss')return p>.1&&p<.76?'head_laugh':'head';
 if(name==='levitate')return p>.16&&p<.2?'head_blink':p>.3&&p<.8?'head_laugh':'head';
 if(name==='batSummon')return p>.07&&p<.12?'head_blink':p>.33&&p<.88?'head_laugh':'head';
 if(name==='collarFix')return p>.16&&p<.21?'head_blink':p>.47&&p<.83?'head_laugh':'head';
 if(name==='cowerCape')return p>.48&&p<.54?'head_blink':p<.85?'head_scared':'head';
 // 2026-12-12 batch 2: the villain's grin through the steeple, the toast and the whirl; eyes shut at the bottom of the
 // courtly bow; a smug grin all through the waltz with a slow blink once a loop
 if(name==='steeple')return p>.07&&p<.12?'head_blink':p>.2&&p<.85?'head_laugh':'head';
 if(name==='toastMoon')return p>.05&&p<.1?'head_blink':p>.22&&p<.62?'head_laugh':p>.64&&p<.7?'head_blink':p<.88?'head_laugh':'head';
 if(name==='capeSwirl')return p>.06&&p<.11?'head_blink':p>.3&&p<.86?'head_laugh':'head';
 if(name==='draculaBow')return p>.25&&p<.6?'head_blink':p>.62&&p<.88?'head_laugh':'head';
 // 12-12 batch 3: a pleased grin when the nails pass inspection; the garlic face from the recoil until he composes himself
 if(name==='nailBuff')return p>.21&&p<.26?'head_blink':p>.7&&p<.9?'head_laugh':'head';
 if(name==='sniffAir')return p>.05&&p<.1?'head_blink':p>.44&&p<.68?'head_scared':p>.68&&p<.72?'head_blink':'head';
 if(name==='waltz'){const local=time%duration;return local>1.5&&local<1.62?'head_blink':'head_laugh';}
 // 2026-12-19: the moves he plays as the reels start (Mascot onSpin) wear a hopeful grin after a blink
 if(name==='peek'||name==='cupEar'||name==='lookout'||name==='drumroll')return p>.05&&p<.1?'head_blink':p>.16&&p<.8?'head_laugh':p>.82&&p<.87?'head_blink':'head';
 // the cheerful acting moves grin through the middle of the move
 if(HAPPY.has(name))return p>.06&&p<.11?'head_blink':p>.14&&p<.84?'head_laugh':'head';
 if(name==='startle')return p<.45?'head_scared':p>.46&&p<.52?'head_blink':'head';
 return p>.08&&p<.14?'head_blink':'head';
}
const HAPPY=new Set(['hopHop','headBob','wiggle','airGuitar','taDa','salute','rubHands','kick','runInPlace','pointUp','kneeSlap','muscleKiss','waveBoth','lassoSpin','jazzHands','shimmy','bellyLaugh','fanSelf','sideStep','robot','bow']);
export type CapeInertia={x:number;y:number;vx:number;vy:number};
// Waves travel down the cloth; acting adds a delayed directional sweep; idle
// keeps moving between the character's beats. The tall collar beside the neck
// (canvas v .26-.37, tips at u ~.3 / ~.7) flutters too: its tips flare out and
// ripple, more toward the tips, while the base where it meets the neck stays put.
function collarOffset(u:number,v:number,windTime:number,energy:number,inertia:CapeInertia):{x:number;y:number}{
 const side=Math.sign(u-.5),reach=Math.max(0,Math.min(1,(Math.abs(u-.5)-.04)/.17)),height=Math.max(0,Math.min(1,(.375-v)/.09));
 const w=reach*reach*(3-2*reach)*height*height*(3-2*height);
 if(w<=0)return {x:0,y:0};
 const amp=5+9*energy,phase=side>0?0:1.7;
 const flare=(Math.sin(windTime*2.3+phase)*.6+Math.sin(windTime*5.1+phase*2+v*14)*.4)*amp;
 return {x:(side*flare+inertia.x*.35)*w,y:(Math.sin(windTime*3.7+phase+u*9)*amp*.45-Math.abs(flare)*.25+inertia.y*.3)*w};
}
export function countCapeOffset(name:string,clipTime:number,windTime:number,u:number,v:number,inertia:CapeInertia,reduced=false):{x:number;y:number}{
 if(reduced)return {x:0,y:0};
 if(v<=.38){
  // the collar only needs the acting's energy, worked out below; keep the early-out cheap for the rest of the top
  if(v<.25||Math.abs(u-.5)<.04)return {x:0,y:0};
 }
 const duration=clipSeconds(name),loop=LOOPING.includes(name);
 const p=Math.max(0,Math.min(1,(loop?clipTime%duration:clipTime)/duration));
 const pulse=(at:number,width:number)=>Math.exp(-Math.pow((p-at)/width,2));
 let energy=0,sweep=0;
 if(name==='wave'){energy=pulse(.42,.27);sweep=18*Math.sin(p*Math.PI*3)*Math.sin(p*Math.PI);}
 if(name==='point'){energy=pulse(.40,.23);sweep=-25*pulse(.45,.18)+12*pulse(.72,.17);}
 if(name==='point_hold')energy=.16;
 if(name==='throw'){energy=pulse(.37,.22);sweep=-38*pulse(.36,.15)+22*pulse(.66,.19);}
 if(name==='cheer'){energy=pulse(.42,.29);sweep=25*pulse(.36,.16)-29*pulse(.69,.16);}
 if(name==='laugh'){energy=pulse(.48,.30)*.65;sweep=12*Math.sin(p*Math.PI*7)*Math.sin(p*Math.PI);}
 if(name==='disappoint'){energy=pulse(.37,.23);sweep=28*pulse(.35,.14)-15*pulse(.62,.18);}
 if(name==='dance'){energy=.85;sweep=29*Math.sin(p*Math.PI*2-.45);}
 // injected acting: the cape answers the big gestures, a beat late
 if(name==='dance2'){energy=.8;sweep=26*Math.sin(p*Math.PI*2-.45);}
 if(name==='shock'){energy=pulse(.25,.3);sweep=30*Math.sin(p*Math.PI*9)*pulse(.25,.25)-18*pulse(.68,.14);}
 if(name==='jolt'){energy=pulse(.2,.25)*.8;sweep=18*Math.sin(p*Math.PI*8)*pulse(.2,.2);}
 if(name==='flex'||name==='fistPump'){energy=pulse(.3,.25);sweep=22*pulse(.24,.13)-14*pulse(.5,.16);}
 if(name==='stretch'){energy=pulse(.5,.3)*.6;sweep=14*pulse(.45,.25)-20*pulse(.8,.1);}
 if(name==='clap'||name==='nod'){energy=pulse(.4,.3)*.5;sweep=8*Math.sin(p*Math.PI*8)*Math.sin(p*Math.PI);}
 if(name==='anticipate')energy=.3;
 if(name==='capeReveal'){energy=pulse(.5,.22);sweep=-20*pulse(.16,.1)+34*pulse(.52,.12)-16*pulse(.75,.14);}
 if(name==='batSummon'){energy=pulse(.38,.22);sweep=-24*pulse(.14,.1)+36*pulse(.38,.11)-14*pulse(.62,.15);}
 if(name==='hiss'){energy=pulse(.3,.3)*.6;sweep=10*pulse(.18,.1);}
 if(name==='levitate'){energy=.35*Math.sin(p*Math.PI);sweep=6*Math.sin(p*Math.PI*4)*Math.sin(p*Math.PI);}
 if(name==='collarFix'){energy=pulse(.48,.2)*.4;sweep=-8*pulse(.48,.12);}
 if(name==='cowerCape'){energy=pulse(.1,.15)*.7+.2;sweep=14*Math.sin(p*Math.PI*10)*pulse(.25,.2);}
 // 12-12 batch 2: the whirl throws the cape hardest; the bow lets it fall forward and swing back as he rises; the
 // waltz swings it with the rocking, a beat behind
 if(name==='capeSwirl'){energy=pulse(.36,.2);sweep=-26*pulse(.14,.1)+40*pulse(.36,.11)-18*pulse(.6,.15);}
 if(name==='draculaBow'){energy=pulse(.3,.25)*.6+pulse(.78,.15)*.5;sweep=-14*pulse(.25,.15)+18*pulse(.78,.12);}
 if(name==='toastMoon'){energy=pulse(.2,.15)*.5;sweep=12*pulse(.2,.1)-6*pulse(.35,.1);}
 if(name==='nailBuff'){energy=pulse(.72,.15)*.35;sweep=-8*pulse(.72,.1);}
 if(name==='sniffAir'){energy=pulse(.45,.15)*.7;sweep=-16*pulse(.45,.1)+6*Math.sin(p*Math.PI*14)*pulse(.55,.12);}
 if(name==='steeple'){energy=.15;sweep=-6*pulse(.2,.12);}
 if(name==='waltz'){energy=.55;sweep=20*Math.sin(p*Math.PI*2-.6);}
 if(name==='sigh'){energy=pulse(.3,.2)*.5;sweep=-16*pulse(.28,.15);}
 if(name==='look'||name==='peek'||name==='footTap'){energy=.12;sweep=10*pulse(.2,.12)-8*pulse(.6,.15);}
 const collar=collarOffset(u,v,windTime,energy,inertia);
 if(v<=.38)return collar;
 const free=Math.max(0,Math.min(1,(v-.38)/.62)),weight=free*free,edge=.35+.65*Math.abs(u-.5)*2;
 // more flow at the hem: a bigger swing, a long slow billow under the quick one, and a curl that runs along the
 // bottom edge a beat behind the rest
 const amplitude=21+30*energy;
 const billow=Math.sin(windTime*1.65-v*4.7+u*1.8)*amplitude;
 const swell=Math.sin(windTime*.9-v*2.4+u*1.1)*amplitude*.55;
 const ripple=Math.sin(windTime*3.1-v*8.8-u*2.6)*amplitude*.34;
 const hem=Math.max(0,(v-.82)/.18),curl=Math.sin(windTime*2.6-u*7.5-1.2)*amplitude*.45*hem*hem;
 return {
  x:(inertia.x*1.25+sweep*1.15+(billow+swell+ripple)*edge+curl)*weight,
  y:(inertia.y+Math.sin(windTime*2.05-v*4.1-u*3)*amplitude*.5-sweep*(u-.5)*.24+Math.abs(curl)*.35)*weight,
 };
}
export function stepCapeInertia(state:CapeInertia,targetX:number,targetY:number,elapsed:number):CapeInertia{
 const next={...state},dt=Math.min(.05,Math.max(0,elapsed)),steps=Math.max(1,Math.ceil(dt/(1/120))),h=dt/steps;
 for(let i=0;i<steps;i++){
  next.vx+=(Math.max(-38,Math.min(38,targetX))-next.x)*85*h;next.vy+=(Math.max(-24,Math.min(24,targetY))-next.y)*85*h;
  next.vx*=Math.exp(-11*h);next.vy*=Math.exp(-11*h);next.x+=next.vx*h;next.y+=next.vy*h;
 }
 return next;
}
