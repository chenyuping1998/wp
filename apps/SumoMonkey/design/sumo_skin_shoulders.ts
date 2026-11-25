/** Add weighted shoulder attachments to the official kit's existing rig.
 * Bones, constraints, animations, source pixels and draw order are preserved.
 */
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {Skeleton,Physics} from '/Users/stone/tools/spine-generator/node_modules/@esotericsoftware/spine-core/dist/index.js';
import {parseSkeleton} from '/Users/stone/tools/spine-generator/src/spineJson.ts';

export function skinShoulder(base:string, output:string, cast:string){
 const spec=JSON.parse(readFileSync(join(base,'shoulder-mesh-spec.json'),'utf8'));
 const path=join(output,`${cast}.json`),json=JSON.parse(readFileSync(path,'utf8'));
 const source=JSON.stringify({bones:json.bones,constraints:json.constraints,animations:json.animations,slots:json.slots});
 const skeleton=new Skeleton(parseSkeleton(json));skeleton.setupPose();skeleton.updateWorldTransform(Physics.none);
 const slot=json.slots.find((s:any)=>s.name===spec.name);
 const torsoSlot=json.slots.find((s:any)=>s.name===spec.torso);
 const attachments=json.skins.find((s:any)=>s.name==='default').attachments;
 const region=attachments[slot.name][slot.attachment];
 if(region.type==='mesh')throw new Error('Generate from the official region rig before applying shoulder skinning');
 const arm=skeleton.findBone(slot.bone)!.getAppliedPose();
 const rr=(region.rotation??0)*Math.PI/180,cr=Math.cos(rr),sr=Math.sin(rr);
 const a=(arm.a*cr+arm.b*sr)*(region.scaleX??1),b=(-arm.a*sr+arm.b*cr)*(region.scaleY??1);
 const c=(arm.c*cr+arm.d*sr)*(region.scaleX??1),d=(-arm.c*sr+arm.d*cr)*(region.scaleY??1);
 const x=arm.worldX+arm.a*(region.x??0)+arm.b*(region.y??0)-a*region.width/2+b*region.height/2;
 const y=arm.worldY+arm.c*(region.x??0)+arm.d*(region.y??0)-c*region.width/2+d*region.height/2;
 const bones=[slot.bone,torsoSlot.bone];
 const vertices:number[]=[],uvs:number[]=[];
 for(let i=0;i<spec.points.length;i++){
  const [px,py]=spec.points[i],wx=x+a*px-b*py,wy=y+c*px-d*py;
  const own=spec.ownWeights[i];
  const influences=[[bones[0],own],[bones[1],1-own]].filter(([,w])=>(w as number)>1e-8);
  vertices.push(influences.length);
  for(const [boneName,weight] of influences){
   const index=json.bones.findIndex((bone:any)=>bone.name===boneName);
   const pose=skeleton.bones[index].getAppliedPose(),det=pose.a*pose.d-pose.b*pose.c;
   const dx=wx-pose.worldX,dy=wy-pose.worldY;
   vertices.push(index,(pose.d*dx-pose.b*dy)/det,(-pose.c*dx+pose.a*dy)/det,weight as number);
  }
  uvs.push(px/region.width,py/region.height);
 }
 attachments[slot.name][slot.attachment]={type:'mesh',path:slot.attachment,uvs,triangles:spec.triangles,
  vertices,hull:spec.hull,width:region.width,height:region.height};
 if(JSON.stringify({bones:json.bones,constraints:json.constraints,animations:json.animations,slots:json.slots})!==source)
  throw new Error('Shoulder skinning changed motion or skeleton');
 writeFileSync(join(base,'shoulder-region-binding.json'),JSON.stringify(region));
 writeFileSync(path,JSON.stringify(json,null,2));
 console.log(cast,'weighted shoulder installed; official bones/motions unchanged');
}
