import { clamp01 } from './symbolMotion.ts';

export type Spark = {
 delay:number;
 life:number;
 vx:number;
 vy:number;
 gravity:number;
};

export function sparkPose(spark:Spark,progress:number){
 const age=clamp01((progress-spark.delay)/spark.life);
 const drift=age*(1-.42*age);
 const alpha=clamp01(age*15)*(1-age)**1.65;
 return {
  x:spark.vx*drift,
  y:spark.vy*drift+spark.gravity*age*age,
  u:spark.vx*(1-.84*age),
  v:spark.vy*(1-.84*age)+2*spark.gravity*age,
  alpha,
  heat:(1-age)**3,
 };
}

export const REFILL_SPARKS:readonly Spark[]=[
 {delay:0,life:.65,vx:29,vy:-18,gravity:8},
 {delay:.065,life:.52,vx:36,vy:-9,gravity:5},
 {delay:.13,life:.58,vx:19,vy:-25,gravity:11},
];

export const LOCK_SPARKS:readonly Spark[]=[
 {delay:0,life:.82,vx:54,vy:-29,gravity:23},
 {delay:.03,life:.68,vx:70,vy:-12,gravity:17},
 {delay:.08,life:.77,vx:35,vy:-41,gravity:27},
 {delay:.16,life:.80,vx:46,vy:-19,gravity:28},
];
