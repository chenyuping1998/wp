import { AnimationState, AnimationStateData, Skeleton, SkeletonJson, Physics, RegionAttachment, MeshAttachment, BoundingBoxAttachment, PathAttachment, PointAttachment, ClippingAttachment, type AttachmentLoader } from '../vendor/spine43/index.js';
import mgRig from '../../design/sumo_cast/mg/mg_spine/mg.json';
import fgRig from '../../design/sumo_cast/fg/fg_spine/fg.json';
import mgCrops from '../../design/sumo_cast/mg/crops.json';
import fgCrops from '../../design/sumo_cast/fg/crops.json';
import mgBinding from '../../design/sumo_cast/mg/shoulder-region-binding.json';
import fgBinding from '../../design/sumo_cast/fg/shoulder-region-binding.json';

export type SumoCast = 'mg' | 'fg';
const casts = { mg: { rig: mgRig, crops: mgCrops, binding: mgBinding }, fg: { rig: fgRig, crops: fgCrops, binding: fgBinding } };
const loader: AttachmentLoader = {
 newRegionAttachment: (_skin, _placeholder, name, _path, sequence) => {
  const a = new RegionAttachment(name, sequence); a.updateSequence = () => {}; return a;
 },
 newMeshAttachment: (_skin, _placeholder, name, _path, sequence) => {
  const a = new MeshAttachment(name, sequence); a.updateSequence = () => {}; return a;
 },
 newBoundingBoxAttachment: (_skin, name) => new BoundingBoxAttachment(name),
 newPathAttachment: (_skin, name) => new PathAttachment(name),
 newPointAttachment: (_skin, name) => new PointAttachment(name),
 newClippingAttachment: (_skin, name) => new ClippingAttachment(name),
};

/** Same official 4.3 rig as the source project and acceptance bake. Mix bones
 * and IK targets before solving joints, without shrinking/shearing independent
 * world matrices. The shared 4.2 runtime remains untouched. */
export function createSumoMotionScene(cast: SumoCast) {
 const { rig, crops, binding } = casts[cast];
 const data = new SkeletonJson(loader).readSkeletonData(rig);
 const skeleton = new Skeleton(data);
 const mixing = new AnimationStateData(data); mixing.defaultMix = .12;
 for (const animation of data.animations) {
  mixing.setMix(animation.name, 'idle', .24);
  mixing.setMix(animation.name, 'celebrate', .3);
 }
 // 11-24 (Stone 「右邊角色平常動作銜接再順一點」): the small-win sway came in over 0.12 s — 5x the idle's speed for
 // seven frames and then nearly still (design/qa/review_1124b, probe_mg) — and left over 0.24 s. Per pair, not
 // defaultMix: the cued punch must stay at 0.12 (the medallion leaves on the transition's clock).
 // the spin crouch (design/sumo_add_ready.py): the idle -> ready mix IS the crouch-in; out of the crouch into a punch or a
 // sway a little slower than the default, so 42 units of drop are not undone in 0.12 s
 if (data.findAnimation('ready') && data.findAnimation('ready_up')) {
  mixing.setMix('idle', 'ready', .18);
  mixing.setMix('ready', 'ready_up', .06);
  mixing.setMix('ready_up', 'ready', .15);
  mixing.setMix('ready', 'punch', .18);
  mixing.setMix('ready_up', 'punch', .15);
  mixing.setMix('ready', 'idle_weave', .3);
 }
 if (data.findAnimation('idle_weave')) {
  mixing.setMix('idle', 'idle_weave', .32);
  mixing.setMix('idle_weave', 'idle', .4);
 }
 const state = new AnimationState(mixing);
 let name = 'idle', loop = true, clock = 0, idleClock = 0, limit = Infinity;
 let entry = state.setAnimation(0, name, true), inspected = false;
 type Region = { x?: number; y?: number; rotation?: number; scaleX?: number; scaleY?: number; width: number; height: number };
 const skin = rig.skins[0].attachments as unknown as Record<string, Record<string, Region>>;
 // 2026-12-02 punch arm swap (design/sumo_add_punch_arm.py): the *_ext slots have no setup attachment (hidden) and
 // their one region is shown only while 'punch' has the elbow open; the original front arm is hidden meanwhile.
 const parts = rig.slots.map(slot => {
  const runtimeSlot = skeleton.findSlot(slot.name)!;
  const attachment = runtimeSlot.getAppliedPose().getAttachment();
  const name = ('attachment' in slot && slot.attachment) || Object.keys(skin[slot.name])[0];
  const crop = crops[name as keyof typeof crops];
  const region: Region = attachment instanceof MeshAttachment ? binding : skin[slot.name][name];
  const mesh = attachment instanceof MeshAttachment ? attachment : undefined;
  const uvs: number[] = [];
  if (mesh) for (let i = 0; i < mesh.regionUVs.length; i += 2)
   uvs.push((mesh.regionUVs[i] * binding.width - crop[0]) / (crop[2] - crop[0]), (mesh.regionUVs[i + 1] * binding.height - crop[1]) / (crop[3] - crop[1]));
  return { name, slot: runtimeSlot, region, crop, mesh, uvs, visible: !!attachment,
   indices: mesh?.triangles ?? [], matrix: new Float32Array(6),
   vertices: new Float32Array(mesh?.worldVerticesLength ?? 0) };
 });
 function evaluate(physics = Physics.update) {
  skeleton.setupPose(); state.apply(skeleton); skeleton.updateWorldTransform(physics);
  for (const part of parts) {
   part.visible = !!part.slot.getAppliedPose().getAttachment();
   if (part.mesh) {
    part.mesh.computeWorldVertices(skeleton, part.slot, 0, part.vertices.length, part.vertices, 0, 2);
    for (let i = 1; i < part.vertices.length; i += 2) part.vertices[i] = -part.vertices[i];
   }
   const p = part.slot.bone.getAppliedPose(), att = part.region;
   const r = (att.rotation ?? 0) * Math.PI / 180, cr = Math.cos(r), sr = Math.sin(r);
   const a = (p.a * cr + p.b * sr) * (att.scaleX ?? 1), c = (-p.a * sr + p.b * cr) * (att.scaleY ?? 1);
   const b = (p.c * cr + p.d * sr) * (att.scaleX ?? 1), d = (-p.c * sr + p.d * cr) * (att.scaleY ?? 1);
   const ex = p.worldX + p.a * (att.x ?? 0) + p.b * (att.y ?? 0) - a * att.width / 2 + c * att.height / 2;
   const ey = p.worldY + p.c * (att.x ?? 0) + p.d * (att.y ?? 0) - b * att.width / 2 + d * att.height / 2;
   part.matrix.set([a, -b, -c, d, ex + a * part.crop[0] - c * part.crop[1], -ey - b * part.crop[0] + d * part.crop[1]]);
  }
 }
 function play(animation: string, repeat = true, duration?: number) {
  name = data.findAnimation(animation) ? animation : 'idle'; loop = repeat;
  clock = 0; limit = duration ?? data.findAnimation(name)!.duration;
  entry = state.setAnimation(0, name, repeat);
  // a punch cut while the punching arm is on show keeps it for the first half of the mix (kit docs: 0.5), instead of
  // dropping straight back to the bent drawing on the still-open elbow
  entry.mixAttachmentThreshold = .5;
  if (name === 'idle') entry.trackTime = idleClock % entry.animation!.duration;
  inspected = false;
 }
 function update(seconds: number) {
  const dt = Math.max(0, Math.min(seconds, .1));
  idleClock += dt; clock += dt; state.update(dt); skeleton.update(dt); evaluate();
 }
 /** The hand-over to and from the drawn moves (2026-11-23): their rest drawing IS the idle's first frame, so
  * the skeleton goes there before a drawing fades in over it (`mix` seconds, then held: `freeze`) and is put
  * back there, exactly (`mix` 0), as the last drawing fades out; the idle then runs on from 0. */
 function toRest(mix: number, freeze: boolean) {
  name = 'idle'; loop = true; clock = 0; idleClock = 0; limit = data.findAnimation('idle')!.duration;
  entry = state.setAnimation(0, 'idle', true); entry.trackTime = 0; entry.mixDuration = mix; entry.timeScale = freeze ? 0 : 1;
  inspected = false;
  if (mix === 0) evaluate();
 }
 /** Exact no-mix clock for the authored cut-in and frame acceptance tools. */
 function seek(animation: string, seconds: number, repeat: boolean) {
  if (!inspected || animation !== name) { state.clearTracks(); play(animation, repeat); entry.mixDuration = 0; inspected = true; }
  clock = Math.max(0, seconds); entry.trackTime = repeat ? clock % entry.animation!.duration : Math.min(clock, entry.animation!.duration);
  evaluate(Physics.none);
 }
 evaluate();
 return { parts, play, update, seek, toRest, get animation() { return name; }, get time() { return clock; },
  get finished() { return !loop && clock >= limit; } };
}
