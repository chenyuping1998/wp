import { Application, Assets, Container, Graphics, Mesh, MeshGeometry, Sprite } from 'pixi.js';
import { MESH_WINS, IDLES } from '../src/game/meshWin';
import { buildRig, skin } from '../src/game/meshWin/meshRig';
import { drawInkFx } from '../src/game/meshWin/inkFx';
import { mascotMix } from '../src/game/mascotMotion';
import { Spine } from '@review/spine';

const labels = [
  ['H1', '風車', '反向蓄勢 → 連轉兩圈 → 急煞回彈'],
  ['H2', '恐龍', '前衝大咬 → 再補一口 → 冒出小汗珠'],
  ['H3', '球袋', '兩拍甩動 → 球桿回彈 → 毛巾跟隨'],
  ['H4', '檸檬飲料', '碰杯搖晃 → 水滴飛濺 → 氣泡冒出'],
  ['W', '高爾夫球手', '扭身躍起 → 俏皮致意 → 星芒接力'],
  ['S', '金旗', '左右迎風 → 旗面波動 → 三拍小星芒'],
  ['idle:H1', '風車待機', '風帆完整旋轉 → 柔和減速 → 回到原位'],
  ['idle:P', '球體待機', '輕輕滾動 → 重心回復'],
];
const seek = document.querySelector<HTMLInputElement>('#time')!;
const play = document.querySelector<HTMLButtonElement>('#play')!;
const speed = document.querySelector<HTMLSelectElement>('#speed')!;
const status = document.querySelector('#status')!;
let playing = true, time = 0, last = performance.now();
let steppedTime = 0;
let castReplayId = 0;
document.querySelector<HTMLButtonElement>('#castReplay')!.onclick = () => { castReplayId++; };
document.querySelector<HTMLButtonElement>('#step')!.onclick = () => {
  playing = false; play.textContent = '播放'; time = Math.min(2600, time + 1000 / 60); steppedTime += 1000 / 60;
};
play.onclick = () => { playing = !playing; play.textContent = playing ? '暫停' : '播放'; };
seek.oninput = () => { time = Number(seek.value); playing = false; play.textContent = '播放'; };
const renderers: ((t: number) => void)[] = [];

for (const [name, label, description] of labels) {
  const article = document.createElement('article');
  const title = document.createElement('h2'); title.textContent = label;
  const text = document.createElement('p'); text.textContent = description;
  article.append(title, text); document.querySelector('#symbols')!.append(article);
  const app = new Application();
  await app.init({ width: 300, height: 280, backgroundAlpha: 0, antialias: true, resolution: devicePixelRatio, autoDensity: true });
  article.prepend(app.canvas);
  const spec = name.startsWith('idle:') ? IDLES[name.slice(5)] : MESH_WINS[name], rig = buildRig(spec.rig);
  const positions = new Float32Array(rig.rest);
  const geometry = new MeshGeometry({ positions, uvs: rig.uvs, indices: rig.indices });
  const tex = await Assets.load(`/assets/sprites/${spec.art}`);
  const mesh = new Mesh({ geometry, texture: tex });
  const holder = new Container(); holder.position.set(22, 12); app.stage.addChild(holder);
  holder.addChild(mesh);
  let sails: Sprite | undefined;
  if (spec.spinner) {
    sails = new Sprite(await Assets.load('/assets/sprites/sushiSymbols/h1_sails.png'));
    sails.anchor.set(spec.spinner.hub[0] / 256, spec.spinner.hub[1] / 256);
    holder.addChild(sails);
  }
  const ink = new Graphics(); holder.addChild(ink);
  renderers.push(t => {
    const pose = spec.pose(rig, t);
    skin(rig, pose, spec.feetY, positions); geometry.getBuffer('aPosition').update();
    if (!name.startsWith('idle:')) drawInkFx(ink, name, spec.effectTime?.(t) ?? t, spec.feetY, pose.rigid);
    if (sails && spec.spinner) {
      const [hx, hy] = spec.spinner.hub;
      let v = 0, best = Infinity;
      for (let i = 0; i < rig.rest.length; i += 2) {
        const d = Math.hypot(rig.rest[i] - hx, rig.rest[i + 1] - hy);
        if (d < best) { best = d; v = i; }
      }
      sails.position.set(positions[v] + hx - rig.rest[v], positions[v + 1] + hy - rig.rest[v + 1]);
      sails.rotation = (spec.spinner.turn(t) + pose.rigid.rot) * Math.PI / 180;
      sails.width = sails.height = 256 * pose.rigid.pop * Math.sqrt(Math.abs(pose.rigid.sx * pose.rigid.sy));
    }
  });
}
function frame(now: number) {
  if (playing) time = (time + Math.min(now - last, 60) * Number(speed.value)) % 3000;
  last = now;
  const t = Math.min(time, 2600);
  seek.value = String(t); status.textContent = `${Math.round(t)} ms`;
  for (const render of renderers) render(t);
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

const castApp = new Application();
await castApp.init({ width: 700, height: 450, backgroundAlpha: 0, antialias: true, resolution: devicePixelRatio, autoDensity: true });
document.querySelector('#cast')!.append(castApp.canvas);
castApp.canvas.style.width = '100%'; castApp.canvas.style.height = 'auto';
for (const [i, dir] of ['sushiMaster', 'sushiApprentice'].entries()) {
  const skeleton = `review-${dir}`, atlas = `${skeleton}-atlas`;
  Assets.add({ alias: skeleton, src: `/assets/spines/${dir}/monkey.json` });
  Assets.add({ alias: atlas, src: `/assets/spines/${dir}/monkey.atlas` });
  await Assets.load([skeleton, atlas]);
  const actor = Spine.from({ skeleton, atlas, autoUpdate: false });
  actor.position.set(175 + i * 350, 435); actor.scale.set(0.44);
  castApp.stage.addChild(actor);
  actor.state.setAnimation(0, 'idle', true);
  const clips = ['idle', 'anticipation', 'cheer', 'idle'];
  let elapsed = 0, previous = 0, selected = 'auto', lastStep = steppedTime, replayId = castReplayId;
  const chooser = document.querySelector<HTMLSelectElement>('#castClip')!;
  const setClip = (name: string) => {
    const entry = actor.state.setAnimation(0, name, name === 'idle' || name === 'anticipation');
    entry.mixDuration = mascotMix(name);
  };
  actor.state.addListener({ complete: entry => {
    if (!entry.loop && actor.state.getCurrent(0) === entry) setClip('idle');
  }});
  castApp.ticker.add(ticker => {
    const delta = (playing ? ticker.deltaMS * Number(speed.value) : 0) + steppedTime - lastStep;
    lastStep = steppedTime;
	if (chooser.value !== selected || replayId !== castReplayId) {
      replayId = castReplayId;
      selected = chooser.value; elapsed = 0; previous = 0;
      setClip(selected === 'auto' ? 'idle' : selected);
    }
    elapsed += delta;
    if (selected === 'auto') {
      const cheerEnd = 6600 + actor.skeleton.data.findAnimation('cheer').duration * 1000 + 50;
      const phase = elapsed % (cheerEnd + 1200);
      const next = phase < 1800 ? 0 : phase < 6600 ? 1 : phase < cheerEnd ? 2 : 3;
      if (next !== previous) { previous = next; setClip(clips[next]); }
    }
    actor.update(delta / 1000);
  });
}
