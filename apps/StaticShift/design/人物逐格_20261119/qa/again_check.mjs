// a win_big asked for while the way out plays (a big win closing straight into the wipe's mascotThrow):
// the way out must finish on rest, then the run starts again, with no frozen drawing in between
import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import { readFileSync } from 'node:fs';
const preload = readFileSync('/Users/stone/stake-engine/dist/staticshift-reelstart1119/stub-data.js', 'utf8') + ';\n' + readFileSync('/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/playtest_stub.js', 'utf8');
const p = await open({ size: '1280x720', out: '/tmp/ss_again', preload, query: 'rgs_url=stub.local&sessionID=playtest&currency=USD&device=desktop&forceBook=12' });
await p.waitFor('!!window.__PIXI_APP__', 240);
await sleep(9000); await p.click(640, 360); await sleep(4000);
await p.evaluate(`(() => { const f = window.__ssCast['ss-cast-dj']; const app = window.__PIXI_APP__; const Q = window.__ag = { log: [], t0: performance.now() };
	app.ticker.add(() => { const k = f.current() + '/' + f.bigDrawing(); if (Q.last !== k) { Q.last = k; Q.log.push((performance.now() - Q.t0).toFixed(0) + ':' + k); }
		if (!Q.fired && f.current() === 'win_big_end' && f.bigDrawing() === 11) { Q.fired = true; f.play('win_big', ['win_big_end', 'idle']); Q.log.push('FIRE'); } }, null, -50);
	f.play('win_big', ['win_big_end', 'idle']); return true; })()`);
await sleep(6000);
console.log((await p.evaluate('window.__ag.log')).join(' '));
p.cleanup(); process.exit(0);
