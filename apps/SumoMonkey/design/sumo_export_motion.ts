/** Bake Spine 4.3 evaluated regional transforms; the game shares a 4.2 runtime.
 * Baking keeps the new tool's IK/physics without changing sibling runtimes.
 * Run AFTER spine-motion character, using Node >=22.18.
 */
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {Skeleton,AnimationState,AnimationStateData,Physics,MeshAttachment} from '/Users/stone/tools/spine-generator/node_modules/@esotericsoftware/spine-core/dist/index.js';
import {parseSkeleton} from '/Users/stone/tools/spine-generator/src/spineJson.ts';
const root=dirname(fileURLToPath(import.meta.url));
for(const cast of ['mg','fg']){
 const json=JSON.parse(readFileSync(join(root,'sumo_cast',cast,`${cast}_spine`,`${cast}.json`),'utf8'));
 const crops=JSON.parse(readFileSync(join(root,'sumo_cast',cast,'crops.json'),'utf8'));
 const data=parseSkeleton(json,{attachments:true}), sk=new Skeleton(data);
 const skin=json.skins.find((s:any)=>s.name==='default').attachments;
 const names=json.slots.map((s:any)=>s.attachment);
 const binding=JSON.parse(readFileSync(join(root,'sumo_cast',cast,'shoulder-region-binding.json'),'utf8'));
 const meshes:any={};
 for(const slot of sk.slots){
  const att=slot.getAppliedPose().getAttachment();
  if(!(att instanceof MeshAttachment))continue;
  const [x0,y0,x1,y1]=crops[att.name],uvs:number[]=[];
  for(let i=0;i<att.regionUVs.length;i+=2)uvs.push((att.regionUVs[i]*binding.width-x0)/(x1-x0),(att.regionUVs[i+1]*binding.height-y0)/(y1-y0));
  meshes[att.name]={uvs,indices:att.triangles};
 }
 const clips:any={};
 for(const anim of data.animations){
  const state=new AnimationState(new AnimationStateData(data));
  sk.setupPose(); state.setAnimation(0,anim.name,false);
  const frames:number[][][]=[],meshFrames:any={},fps=30,count=Math.ceil(anim.duration*fps)+1;
  for(const name of Object.keys(meshes))meshFrames[name]=[];
  for(let i=0;i<count;i++){
   if(i){state.update(1/fps);sk.update(1/fps);}
   sk.setupPose();state.apply(sk);sk.updateWorldTransform(Physics.update);
   frames.push(json.slots.map((slot:any)=>{
    const attachment=sk.findSlot(slot.name)!.getAppliedPose().getAttachment();
    const att=skin[slot.name][slot.attachment].type==='mesh'?binding:skin[slot.name][slot.attachment], p=sk.findBone(slot.bone)!.getAppliedPose();
    if(attachment instanceof MeshAttachment){
     const vertices=new Float32Array(attachment.worldVerticesLength);
     attachment.computeWorldVertices(sk,sk.findSlot(slot.name)!,0,vertices.length,vertices,0,2);
     meshFrames[slot.attachment].push(Array.from(vertices,(v,j)=>Math.round((j%2?-v:v)*10000)/10000));
    }
    const rr=(att.rotation??0)*Math.PI/180, cr=Math.cos(rr),sr=Math.sin(rr);
    const m00=(p.a*cr+p.b*sr)*(att.scaleX??1),m01=(-p.a*sr+p.b*cr)*(att.scaleY??1);
    const m10=(p.c*cr+p.d*sr)*(att.scaleX??1),m11=(-p.c*sr+p.d*cr)*(att.scaleY??1);
    const qx=p.worldX+p.a*(att.x??0)+p.b*(att.y??0),qy=p.worldY+p.c*(att.x??0)+p.d*(att.y??0);
    const ex=qx-m00*att.width/2+m01*att.height/2,ey=qy-m10*att.width/2+m11*att.height/2;
    const [x,y]=crops[slot.attachment];
    return [m00,-m10,-m01,m11,ex+m00*x-m01*y,-ey-m10*x+m11*y].map(n=>Math.round(n*10000)/10000);
   }));
  }
  clips[anim.name]={duration:anim.duration,fps,frames,meshFrames};
 }
 const out=join(root,'..','src','game',`sumoMotion_${cast}.json`);
 writeFileSync(out,JSON.stringify({source:`spine-motion-kit / Spine ${json.skeleton.spine} / weighted shoulder`,height:1400,names,meshes,clips}));
 console.log(out);
}
