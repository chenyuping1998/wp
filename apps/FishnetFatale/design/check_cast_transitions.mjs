// Exercise the real Dragon Tide 4.3 cast scene (src/game/dragonCastScene.ts): act → idle,
// a cast never drops the feature wind-up, big-win silhouette on/off, reduced motion, QA hold,
// and the chip release beats (animationTimeline) fall on the hand-drawn cast's beat.
// Fishnet 12-13 (SPEC 6.2 method A): the cast is drawn (castDrawn.ts) and nothing leaves the hand — the chips ride
// their columns in — so Delft's "the staff is raised 40 px and the pearl leaves while it is up" became: the release beat
// shows one of the drawings from the beat at the microphone / lips (f3) to the release (f5), never the wind-up or the
// follow-through.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {Texture} from 'pixi.js';
import {medusaAnimations} from '../src/game/animationTimeline.ts';
const {build}=createRequire(import.meta.resolve('vite'))('esbuild');
const game=fileURLToPath(new URL('../src/game/',import.meta.url));
const result=await build({stdin:{contents:"export {createDragonCastScene} from './dragonCastScene.ts'; export {castDrawn, drawnAt} from './castDrawn.ts';",resolveDir:game,loader:'ts'},bundle:true,platform:'node',format:'esm',packages:'external',write:false,define:{'import.meta.env.DEV':'true'}});
let code=result.outputFiles[0].text;
for(const name of ['pixi.js','@esotericsoftware/spine-core'])code=code.replaceAll(JSON.stringify(name),JSON.stringify(import.meta.resolve(name)));
const {createDragonCastScene,castDrawn,drawnAt}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
const track=s=>s.state.tracks[0]?.animation?.name;
const run=(s,seconds,step=1/60)=>{for(let t=0;t<seconds-1e-9;t+=step)s.update(Math.min(step,seconds-t));};
const windows={};
// 12-18: the headliner's f3 / f4 were redrawn as k18_3 / k18_4 (the old f3-f4 flipped the kissing elbow), and the
// singer's f4 -> f5 got the in-betweens c18_a, c18_5 (export_game.py): the same beat under the new names
const BEAT=/_cast_(?:f3|k18_3|m_f3_f4|f4|k18_4|c18_a|m_f4_f5|c18_5|f5)$/;
for(const kind of ['mg','fg']){
 // Fishnet 12-13 (method A): the acts are hand-drawn (castDrawn.ts), so hand the scene a stand-in texture for every
 // drawing, as the game's loader does; the release point is then the drawn hand, which is what the effects leave from
 const s=createDragonCastScene(Texture.EMPTY,kind,{devHandle:false,drawnTexture:()=>Texture.WHITE});
 assert.equal(track(s),'idle');
 // release window: the time the drawn cast shows f3 .. f5 (the clip plays at 1x: Medusa.svelte's rate is not passed on)
 assert.equal(s.play('gaze'),true);assert.equal(track(s),'cast');
 const clip=castDrawn(kind).cast;assert.ok(clip,`${kind}: the cast is hand-drawn`);
 const beat=[];for(let ms=0;ms<=850;ms++)if(BEAT.test(drawnAt(clip,ms/1000).key))beat.push(ms);
 assert.ok(beat.length>100,`${kind}: the drawn cast holds its beat (${beat.length} ms)`);
 windows[kind]={fromMs:Math.min(...beat),toMs:Math.max(...beat)};
 run(s,1.2);assert.equal(track(s),'idle','a cast settles back into idle');
 // feature wind-up is never dropped by a refill cast
 assert.equal(s.play('fg_end'),true);run(s,.1);const wind=track(s);assert.ok(wind==='ready'||wind==='ready_loop');
 assert.equal(s.play('gaze'),false);assert.equal(track(s),wind,'a cast mid wind-up must not drop the ready pose');
 run(s,1.5);assert.equal(track(s),'ready_loop');
 assert.equal(s.play('transform'),true);run(s,3);assert.equal(track(s),'idle','transform ends in idle');
 // big win: silhouette while the win shows, off on reset; reset mid-cast lets the act finish
 assert.equal(s.play('win_big'),true);assert.ok(Math.abs(s.root.children[0].alpha-.45)<1e-6);
 s.play('gaze');s.reset();assert.equal(s.root.children[0].alpha,1);assert.equal(track(s),'cast','reset lets a running cast finish');
 run(s,1.2);assert.equal(track(s),'idle');
 // reduced motion: no acts, idle pose held
 s.setReducedMotion(true);assert.equal(s.play('gaze'),false);s.setReducedMotion(false);
 // QA hold ignores game cues until resumed
 s.inspect('cast',.3);assert.equal(s.play('transform'),false);s.resume();assert.equal(track(s),'idle');
 s.destroy();s.destroy();
}
for(const name of ['gaze','gaze_turbo','fg_gaze','fg_gaze_turbo']){
 const w=windows[name.startsWith('fg_')?'fg':'mg'],at=medusaAnimations[name].releaseAtMs;
 assert.ok(at>=w.fromMs-1e-6&&at<=w.toMs+1e-6,`${name}: chips leave at ${at} ms, outside the drawn beat f3–f5 ${w.fromMs.toFixed(0)}–${w.toMs.toFixed(0)} ms`);
}
console.log(`Cast transitions passed: cast→idle, wind-up kept, silhouette on/off, reduced motion, QA hold; chip beats inside the drawn f3–f5 (MG ${windows.mg.fromMs.toFixed(0)}–${windows.mg.toMs.toFixed(0)} ms, FG ${windows.fg.fromMs.toFixed(0)}–${windows.fg.toMs.toFixed(0)} ms).`);
