import assert from 'node:assert/strict';
import { INTRO_REVEAL_MS, INTRO_LOOP_DELAY, INTRO_LOOP_MS, BAT_AT, BAT_SPIN_MS, MOON_AT, MOON_SPIN_MS, BAT_STRIP, introPoseAt, revealAt, curtainOffset, mod } from '../src/game/introMotion.ts';
const start = INTRO_REVEAL_MS + INTRO_LOOP_DELAY;
const at = (cycle, phase) => introPoseAt(start + cycle * INTRO_LOOP_MS + phase);
for (let c = 0; c < 12; c++) {
 const landed = at(c, BAT_AT + BAT_SPIN_MS);
 assert.equal(BAT_STRIP[mod(Math.round(landed.batPosition), BAT_STRIP.length)], landed.batShown, 'selected tile must match shown multiplier');
 let previous = at(c, BAT_AT).batPosition;
 for (let t = BAT_AT; t <= BAT_AT + BAT_SPIN_MS; t += 16) {
  const p = at(c,t); assert.ok(p.batPosition >= previous); previous = p.batPosition;
 }
 const before = at(c, MOON_AT), after = at(c, MOON_AT + MOON_SPIN_MS);
 assert.ok(after.moonRotation - before.moonRotation > Math.PI * 4, 'moon needle makes at least two forward turns');
 const target = mod(after.moonRotation, Math.PI * 2);
 assert.ok(Math.abs(target - (c % 4 === 3 ? Math.PI : 0)) < 1e-8 || Math.abs(target - Math.PI * 2) < 1e-8);
 assert.equal(at(c, MOON_AT + MOON_SPIN_MS + 400).moonDiscLevel, c % 4 < 3 ? c % 4 + 2 : 4);
}
for (let t=0;t<120000;t+=32) for (const v of Object.values(introPoseAt(t))) if(typeof v==='number') assert.ok(Number.isFinite(v));
for (let i=0;i<3;i++) assert.equal(revealAt(INTRO_REVEAL_MS,i).text,1);
for (let t=0;t<20;t+=.1) for(const side of [-1,1]) {
 assert.ok(Math.abs(curtainOffset(.5,0,t,side)) === 0,'support rail remains fixed');
 assert.ok(Math.abs(curtainOffset(.5,1,t,side))<=.0231);
}
assert.equal(introPoseAt(10000,true).flap,0);
assert.equal(introPoseAt(10000,true).batSpinning,false);
console.log('OK: 12 demo cycles, wheel landings, finite motion, fixed curtain rails, reduced motion');
