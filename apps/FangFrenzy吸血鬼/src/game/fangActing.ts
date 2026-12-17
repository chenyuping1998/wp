export const FANG_WIN_MS = 1850;
export type JointPose = { x?:number; y?:number; yaw?:number; pitch?:number; roll?:number };
export type MotionKey = readonly [number,number];
export const easePose = (x:number) => {const t=Math.max(0,Math.min(1,x));return t*t*t*(t*(t*6-15)+10);};
export function actingTrack(progress:number,keys:readonly MotionKey[]){
 if(progress<=keys[0][0])return keys[0][1];
 // Monotone Hermite tangents carry momentum through passing poses. Only
 // extrema / held poses stop; a zero crossing is not a new anticipation.
 const tangent=(i:number)=>{
  if(i===0||i===keys.length-1)return 0;
  const h0=keys[i][0]-keys[i-1][0],h1=keys[i+1][0]-keys[i][0],d0=(keys[i][1]-keys[i-1][1])/h0,d1=(keys[i+1][1]-keys[i][1])/h1;
  if(d0*d1<=0)return 0;
  const w0=2*h1+h0,w1=h1+2*h0;return (w0+w1)/(w0/d0+w1/d1);
 };
 for(let i=1;i<keys.length;i++)if(progress<=keys[i][0]){
  const [a,x]=keys[i-1],[b,y]=keys[i],h=b-a,t=(progress-a)/h,t2=t*t,t3=t2*t;
  return (2*t3-3*t2+1)*x+(t3-2*t2+t)*h*tangent(i-1)+(-2*t3+3*t2)*y+(t3-t2)*h*tangent(i);
 }
 return keys.at(-1)![1];
}
// All dimensions remain fixed. Each painted part rotates about its physical joint.
export function rigidPartVertex(u:number,v:number,px:number,py:number,pose:JointPose):[number,number]{
 const x=u-px,y=v-py,cy=Math.cos(pose.yaw??0),sy=Math.sin(pose.yaw??0),cx=Math.cos(pose.pitch??0),sx=Math.sin(pose.pitch??0),cz=Math.cos(pose.roll??0),sz=Math.sin(pose.roll??0);
 const xx=x*cy,z=-x*sy,yy=y*cx-z*sx,zz=y*sx+z*cx,projection=2.8/(2.8+zz);
 return [px+(xx*cz-yy*sz)*projection+(pose.x??0),py+(xx*sz+yy*cz)*projection+(pose.y??0)];
}
export function batAct(time:number,energy=1){
 const cycle=(t:number)=>{const p=((t*1.85)%1+1)%1;return p<.37?-1+2*easePose(p/.37):1-2*easePose((p-.37)/.63);};
 const left=cycle(time),right=cycle(time-.018);
 return {left:{roll:left*.38*energy,yaw:cycle(time+.055)*.62*energy},right:{roll:-right*.38*energy,yaw:-cycle(time+.037)*.62*energy},lift:-Math.sin(time*1.85*Math.PI*2-.55)*.008*energy};
}
export function capeClothVertex(u:number,v:number,time:number,progress:number):[number,number]{
 const free=Math.sin(Math.PI*u)*(.3+.7*v),strength=Math.sin(Math.PI*Math.max(0,Math.min(1,progress)));
 return [u+Math.sin(v*5.4-time*7+u*2)*.025*free*strength,v+Math.sin(u*6+v*3-time*5)*.012*free*strength];
}
export function symbolAct(progress:number){
 const p=Math.max(0,Math.min(1,progress));
 const track=(keys:readonly MotionKey[])=>actingTrack(p,keys);
 return {
  energy:track([[0,0],[.12,1],[.76,1],[1,0]]),
  coffin:track([[0,0],[.1,-.035],[.17,0],[.34,1.25],[.51,1.19],[.63,1.29],[.78,0],[.85,.12],[.92,0],[1,0]]),
  goblet:track([[0,0],[.1,-.045],[.25,.12],[.43,-.09],[.61,.045],[.78,-.018],[.94,0],[1,0]]),
  umbrella:track([[0,0],[.13,-.12],[.31,.22],[.5,-.16],[.69,.09],[.85,-.025],[1,0]]),
  straw:track([[0,0],[.15,.06],[.33,-.17],[.51,.11],[.7,-.055],[.87,.02],[1,0]]),
  slosh:track([[0,0],[.17,-.08],[.34,.11],[.5,-.06],[.7,.035],[.9,0],[1,0]]),
  clove:track([[0,0],[.12,-.025],[.32,.26],[.57,.22],[.73,-.025],[.87,.035],[1,0]]),
  sprout:track([[0,0],[.12,-.09],[.3,.28],[.45,-.22],[.61,.12],[.77,-.05],[.94,0],[1,0]]),
  nod:track([[0,0],[.14,.07],[.3,-.11],[.5,.06],[.72,-.025],[.94,0],[1,0]]),
  yaw:track([[0,0],[.18,-.1],[.4,.16],[.66,-.075],[.93,0],[1,0]]),
  lift:track([[0,0],[.12,.015],[.34,-.12],[.63,-.1],[.84,.01],[.94,0],[1,0]]),
  letter:track([[0,0],[.13,-.07],[.35,.5],[.62,-.28],[.84,.06],[1,0]]),
  blink:(p>.12&&p<.185)||(p>.74&&p<.79),grin:p>.29&&p<.68,
 };
}
