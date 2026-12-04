// Actual Pixi scene replay: responsiveness, transitions, time cap and reduced motion.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {Texture} from 'pixi.js';
import {BACKGROUND_KEYS} from '../src/game/backgroundMotion.ts';
const {build}=createRequire(import.meta.resolve('vite'))('esbuild');
const compiled=await build({entryPoints:[fileURLToPath(new URL('../src/game/backgroundScene.ts',import.meta.url))],bundle:true,platform:'node',format:'esm',packages:'external',write:false});
const source=compiled.outputFiles[0].text.replaceAll('"pixi.js"',JSON.stringify(import.meta.resolve('pixi.js')));
const {createBackgroundScene}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
const scene=createBackgroundScene(Object.fromEntries(BACKGROUND_KEYS.map(key=>[key,Texture.EMPTY])));
const cases=[];
for(const [width,height,figureHeight,groundY] of [[1792,771,455,600],[1280,720,430,568],[960,540,320,420],[390,844,245,650],[320,568,201,455]]){
 scene.setBounds(width,height,figureHeight,groundY,width*.04);const s=scene.snapshot();
 assert.equal(s.props.length,2);
 for(const prop of s.props){assert.ok(prop.height/figureHeight>=.335&&prop.height/figureHeight<=.361);assert.ok(Math.abs(prop.groundY-groundY)<1e-8);}
 assert.deepEqual(s.architecture,{x:0,y:0,rotation:0});cases.push({width,height,figureHeight,props:s.props});
 // Both cloth meshes retain their physical anchors even during a visible gust.
 const step=.07;for(let i=0;i<12;i++)scene.update(step);
 const moved=scene.snapshot();
 const displacements=(before,after)=>before.map((v,i)=>Math.abs(v-after[i])*scene.root.scale.x);
 assert.ok(Math.max(...displacements(s.bunting,moved.bunting))>2,'Pennant tips must actually travel across the screen');
 assert.ok(Math.max(...displacements(s.balloons,moved.balloons))>2,'Balloon heads must actually travel across the screen');
 assert.deepEqual(s.bunting.slice(0,66),moved.bunting.slice(0,66),'Rope top stays fixed');
 assert.deepEqual(s.balloons.slice(-52),moved.balloons.slice(-52),'Sandbag is grounded');
}
const a=scene.snapshot();scene.update(10);assert.ok(scene.snapshot().elapsed-a.elapsed<=.100001,'Frame hitch is capped');
scene.setNight(true);for(let i=0;i<60;i++)scene.update(1/60);assert.equal(scene.snapshot().nightness,1);
assert.ok(scene.snapshot().lights.every(l=>l.alpha>0));
const stage=scene.snapshot();scene.setFocus(true);for(let i=0;i<60;i++)scene.update(1/60);
const quiet=scene.snapshot();assert.ok(quiet.energy<.23);assert.ok(quiet.lights.every((l,i)=>l.alpha<stage.lights[i].alpha));
scene.setFocus(false);
scene.setNight(false);for(let i=0;i<60;i++)scene.update(1/60);assert.equal(scene.snapshot().nightness,0);
scene.setReducedMotion(true);const still=scene.snapshot();scene.update(.1);assert.equal(scene.snapshot().faceRotation,still.faceRotation);assert.deepEqual(scene.snapshot().balloons,still.balloons);assert.deepEqual(scene.snapshot().bunting,still.bunting);assert.equal(scene.burstProps(),false);
scene.setReducedMotion(false);assert.equal(scene.burstProps(),true);assert.equal(scene.burstProps(),false);
scene.destroy();scene.destroy();
fs.writeFileSync(new URL('./presentation-validation.json',import.meta.url),JSON.stringify({scope:'Actual circus scene, five aspect ratios, cloth movement and anchors, MG/FG fade, focused lighting, delta cap, reduced motion, event response, disposal',cases,passed:true},null,2)+'\n');
console.log('Presentation passed: anchored pennants and balloons, five aspect ratios, focused MG/FG lighting, time cap and reduced motion.');
