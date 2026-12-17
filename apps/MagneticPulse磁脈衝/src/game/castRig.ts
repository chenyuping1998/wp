import type { CastPose, CastRole } from './castMotion';

export type CastPoint = {x:number;y:number};
type Point = CastPoint;
type Part = {width:number;height:number;anchor:Point};
type PartName = 'body'|'head'|'sleeve'|'gauntlet';
export type Layer = Part & {name:PartName;x:number;y:number;angle:number;skew:number};

export const castTextureFile = (role:CastRole,name:PartName) =>
 `cast-${role}-${name}${name==='body'&&role==='operator'?'-v3':name==='body'||name==='gauntlet'?'-v2':''}`;
const part=(width:number,height:number,x:number,y:number):Part=>({width,height,anchor:{x,y}});
export const CAST_BODY_GRID={columns:16,rows:24} as const;

const castArt={
 operator:{
  body:part(194,331,.51,1),head:part(104,107,.56,.90),
  sleeve:part(56,105,.50,.29),gauntlet:part(56,109,.63,.13),
  neck:{x:.49,y:.089},shoulder:{x:.696,y:.165},forearm:{x:.84,y:.294},fist:{x:.44,y:.87},elbow:{x:.50,y:.85},
 },
 supervisor:{
  body:part(262,285,.52,1),head:part(176,145,.552,.92),
  sleeve:part(64,165,.54,.30),gauntlet:part(61,154,.675,.18),
  neck:{x:.465,y:.287},shoulder:{x:.70,y:.386},forearm:{x:.583,y:.353},fist:{x:.43,y:.87},elbow:{x:.49,y:.84},
 },
} as const;

// UV landmarks on the painted back sleeve. The elbow blend leaves the torso, belt and boots fixed.
const backSleeve={
 operator:{elbow:{x:.254,y:.335},inner:.354,taper:.117,tip:.498,reach:.104,blend:.09,rotation:.67},
 supervisor:{elbow:{x:.114,y:.596},inner:.257,taper:.080,tip:1,reach:.183,blend:.105,rotation:.55},
} as const;
const smooth=(value:number)=>{const t=Math.max(0,Math.min(1,value));return t*t*(3-2*t);};

export function castBracePoint(role:CastRole,u:number,v:number,aspect:number,brace:number):Point{
 const {elbow,inner,taper,tip,reach,blend,rotation}=backSleeve[role];
 const along=smooth((v-elbow.y)/reach);
 const sleeveEdge=inner-taper*along;
 const weight=along*smooth((sleeveEdge-u)/blend)*(1-smooth((v-tip)/.040));
 if(!weight||!brace)return {x:u,y:v};
 const radians=brace*weight*rotation;
 const dx=(u-elbow.x)*aspect,dy=v-elbow.y;
 return {x:elbow.x+(dx*Math.cos(radians)-dy*Math.sin(radians))/aspect,
  y:elbow.y+dx*Math.sin(radians)+dy*Math.cos(radians)};
}

export function castCrouchPoint(role:CastRole,u:number,v:number,crouch:number):Point{
 if(role!=='operator'||!crouch)return {x:u,y:v};
 const torso=1-smooth((v-.44)/.45);
 const knee=smooth((v-.46)/.19)*(1-smooth((v-.66)/.24));
 const nearLeg=smooth((u-.35)/.33);
 return {
  x:u-crouch*(.026*torso+(.048+.057*nearLeg)*knee),
  y:v+crouch*(.041*torso+.010*knee),
 };
}

function rotate(point:Point,origin:Point,angle:number):Point{
 const cos=Math.cos(angle),sin=Math.sin(angle);
 return {x:origin.x+point.x*cos-point.y*sin,y:origin.y+point.x*sin+point.y*cos};
}

export function castRig(role:CastRole,pose:CastPose){
 const art=castArt[role];
 const base={x:pose.x*.35,y:0};
 const height=art.body.height-pose.y-(role==='supervisor'?pose.crouch*7:0);
 const attach=(landmark:Point):Point=>{
  const point=castCrouchPoint(role,landmark.x,landmark.y,pose.crouch);
  const y=(point.y-art.body.anchor.y)*height;
  return {
   x:base.x+(point.x-art.body.anchor.x)*art.body.width-y*Math.sin(pose.torso),
   y:y*Math.cos(pose.torso),
  };
 };
 const neck=attach(art.neck);
 const shoulder=attach(art.shoulder);
 const upper=pose.shoulder+pose.torso*.43;
 const elbow=rotate({
  x:(art.elbow.x-art.sleeve.anchor.x)*art.sleeve.width,
  y:(art.elbow.y-art.sleeve.anchor.y)*art.sleeve.height,
 },shoulder,upper);
 const lower=upper+pose.elbow+pose.wrist;
 const locate=(point:Point)=>rotate({
  x:(point.x-art.gauntlet.anchor.x)*art.gauntlet.width,
  y:(point.y-art.gauntlet.anchor.y)*art.gauntlet.height,
 },elbow,lower);
 const gauntlet:Layer={...art.gauntlet,...elbow,name:'gauntlet',angle:lower,skew:0};
 const layers:Layer[]=[
  {...art.body,...base,height,name:'body',angle:0,skew:-pose.torso},
  {...art.head,...neck,name:'head',angle:pose.head-pose.torso*.48,skew:0},
  // The sleeve covers the forearm liner where the two parts overlap.
  gauntlet,
  {...art.sleeve,...shoulder,name:'sleeve',angle:upper,skew:0},
 ];
 return {layers,gauntlet,shoulder,elbow,emitter:locate(art.forearm),muzzle:locate(art.fist),angle:lower};
}
