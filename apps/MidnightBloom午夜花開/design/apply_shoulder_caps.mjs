// SHOULDER CAPS: the seam where the arm meets the body opened when the Count raised his arms: the round top of the
// arm turns about the shoulder joint and the torso's shoulder line under it is exposed. This adds, per side, a disc
// of the sleeve's own painting centred on the shoulder joint, bound rigidly to the clavicle, drawn above the torso
// and below the arm. At rest the arm covers it; however far the arm turns, cloth is under its root.
//
//   node design/apply_shoulder_caps.mjs        (idempotent; run again after reinstalling fangCount)
//
// The disc is cut from the sleeve just below the joint (fully inside the arm art) and shaded by a soft edge.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { core42 } from '../../../tools/mascot-rig/lib/kit.ts';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dir = path.join(app, 'static/assets/spines/fangCount');
const layers = path.join(app, 'design/source/fang_delivery/mascot/layers');
const joints = JSON.parse(fs.readFileSync(path.join(app, 'design/source/fang_delivery/mascot/joints.json'), 'utf8'));
const GROUND = joints.ground, SCALE = 0.5, R = 36;             // canvas px; the sleeve is about 56 px wide at the shoulder

// 1. the two disc textures, at runtime scale
const py = `
import sys
from PIL import Image, ImageDraw, ImageFilter
layers, out, R, jl, jr = sys.argv[1], sys.argv[2], int(sys.argv[3]), eval(sys.argv[4]), eval(sys.argv[5])
for side, (jx, jy) in (('l', jl), ('r', jr)):
    arm = Image.open(f'{layers}/arm_{side}.png').convert('RGBA')
    # sample the sleeve a little below the joint, where the art is solid all round
    src = arm.crop((jx - R, jy + 18 - R, jx + R, jy + 18 + R))
    mask = Image.new('L', (2 * R, 2 * R), 0); ImageDraw.Draw(mask).ellipse((2, 2, 2 * R - 2, 2 * R - 2), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2.2))
    a = Image.composite(src, Image.new('RGBA', src.size), mask)
    a.putalpha(Image.fromarray(__import__('numpy').minimum(__import__('numpy').asarray(a.getchannel('A')), __import__('numpy').asarray(mask))))
    a = a.resize((round(2 * R * ${SCALE}), round(2 * R * ${SCALE})), Image.LANCZOS)
    a.save(f'{out}/shoulder_cap_{side}.png')
print('caps')
`;
const r = spawnSync(process.env.PYTHON ?? 'python', ['-c', py, layers, dir, String(R), JSON.stringify(joints.shoulderL), JSON.stringify(joints.shoulderR)], { encoding: 'utf8' });
if (r.status) throw new Error(r.stderr);

// 2. atlas pages
let atlasText = fs.readFileSync(path.join(dir, 'fangCount.atlas'), 'utf8');
const size = Math.round(2 * R * SCALE);
for (const side of ['l', 'r']) {
  const name = `shoulder_cap_${side}`;
  if (atlasText.includes(`\n${name}.png`)) continue;
  atlasText += `\n${name}.png\nsize:${size},${size}\nformat:RGBA8888\nfilter:Linear,Linear\nrepeat:none\npma:false\n${name}\nbounds:0,0,${size},${size}\n`;
}
fs.writeFileSync(path.join(dir, 'fangCount.atlas'), atlasText);

// 3. slots and region attachments on the clavicles, placed at the shoulder joints
const json = JSON.parse(fs.readFileSync(path.join(dir, 'fangCount.json'), 'utf8'));
json.slots = json.slots.filter((s) => !s.name.startsWith('shoulder_cap'));
for (const k of Object.keys(json.skins[0].attachments)) if (k.startsWith('shoulder_cap')) delete json.skins[0].attachments[k];
const c = await core42();
const atlas = new c.TextureAtlas(atlasText);
const data = new c.SkeletonJson(new c.AtlasAttachmentLoader(atlas)).readSkeletonData(json);
const sk = new c.Skeleton(data); sk.setToSetupPose(); sk.updateWorldTransform(c.Physics.update);
const torsoAt = json.slots.findIndex((s) => s.name === 'torso');
const caps = [];
for (const [side, bone, joint] of [['l', 'clavL', joints.shoulderL], ['r', 'clavR', joints.shoulderR]]) {
  const b = sk.findBone(bone);
  const p = b.worldToLocal(new c.Vector2((joint[0] - GROUND[0]) * SCALE, (GROUND[1] - joint[1]) * SCALE));
  const name = `shoulder_cap_${side}`;
  caps.push({ name, bone, attachment: name });
  json.skins[0].attachments[name] = { [name]: { type: 'region', x: +p.x.toFixed(3), y: +p.y.toFixed(3), width: size, height: size, rotation: +(-b.getWorldRotationX()).toFixed(3) } };
}
json.slots.splice(torsoAt + 1, 0, ...caps);            // above the torso, below both arms
fs.writeFileSync(path.join(dir, 'fangCount.json'), JSON.stringify(json));

// 4. replay every animation on the game runtime: the caps must stay on the joints (they ride the clavicle, which
// is the arm's parent, so the joint is the clavicle's tip at every frame)
const final = new c.SkeletonJson(new c.AtlasAttachmentLoader(new c.TextureAtlas(atlasText))).readSkeletonData(json);
const s2 = new c.Skeleton(final); let worst = 0;
for (const anim of final.animations) for (let t = 0; t <= anim.duration; t += 1 / 30) {
  s2.setToSetupPose(); anim.apply(s2, 0, t, false, [], 1, c.MixBlend.setup, c.MixDirection.mixIn); s2.updateWorldTransform(c.Physics.update);
  for (const [side, arm] of [['l', 'upperArmL'], ['r', 'upperArmR']]) {
    const slot = s2.findSlot(`shoulder_cap_${side}`), att = slot.getAttachment(), v = new Float32Array(8);
    att.computeWorldVertices(slot, v, 0, 2);
    const cx = (v[0] + v[4]) / 2, cy = (v[1] + v[5]) / 2, a = s2.findBone(arm);
    worst = Math.max(worst, Math.hypot(cx - a.worldX, cy - a.worldY));
  }
}
console.log(JSON.stringify({ caps: caps.map((x) => x.name), radiusPx: R, worstDriftFromJoint: +worst.toFixed(2), animations: final.animations.length }));
