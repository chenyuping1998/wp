// Plays the drivers' animations the way Hostess.svelte does (same order, same mixes) on the game's spine-core at 60 fps
// and reports, for the points that carry the eye, the biggest one-frame jump in speed around each hand-over.
// usage: node design/check_cast_motion.mjs [rig folder] [--old]     --old: the mixes used before 2026-12-27
import fs from 'node:fs';
import assert from 'node:assert/strict';
import { driverMix, prepareDriverFrame, throwDuration, throwPose } from '../src/game/driverMotion.ts';
import { fileURLToPath, pathToFileURL } from 'node:url';
const core = await import(pathToFileURL('E:/stake/wp/node_modules/.pnpm/@esotericsoftware+spine-core@4.2.74/node_modules/@esotericsoftware/spine-core/dist/index.js').href);
const args = process.argv.slice(2), old = args.includes('--old'), dir = args.find((a) => a[0] !== '-') ?? fileURLToPath(new URL('../static/assets/spines/hostess', import.meta.url));
const MIX = old ? { idle: .35, idle2: .35, win: .12, cast: .12, bigIn: .12, bigwin: 0, bigOut: .12 } : driverMix;
for (const pace of [1,.55,.58,.55*.58]) for (const count of [1,2,3,8]) {
	const plan = { at:0, speed:1/pace, volleyMs:(count-1)*190*(pace < .55 ? .55 : pace) };
	const release = 460*pace, end = throwDuration(plan);
	assert.ok(Math.abs(throwPose(release,plan)-460)<.001);
	assert.ok(throwPose(release+plan.volleyMs,plan)<=660.001);
	assert.ok(Math.abs(throwPose(end,plan)-1250)<.001);
	for (const t of [release,release+plan.volleyMs]) {
		const dv = throwPose(t+.1,plan)+throwPose(t-.1,plan)-2*throwPose(t,plan);
		assert.ok(Math.abs(dv)<.0001);
	}
	for (const hz of [30,60,120]) {
		const entry={animation:{name:'cast'},mixTime:0,mixingFrom:true,trackTime:0};
		for (let i=1; i<=end*hz/1000; i++) {
			prepareDriverFrame(entry,1/hz,i*1000/hz,plan);
			assert.ok(entry.timeScale > 0 && entry.timeScale <= plan.speed+.00001);
			entry.trackTime += entry.timeScale/hz;
			entry.mixTime += 1/hz;
			assert.ok(Math.abs(entry.trackTime*1000-throwPose(i*1000/hz,plan))<.001);
		}
	}
}
const LIMIT = 3.2, limit = (k) => (k === 'idle>bigIn' ? 3.5 : LIMIT); // skeleton px per frame, per frame; the leap into a big win is meant to be quick
let bad = 0;
for (const who of ['roxyHostess', 'jadeHostess']) {
	const atlas = new core.TextureAtlas(fs.readFileSync(`${dir}/${who}/${who}.atlas`, 'utf8'));
	for (const p of atlas.pages) p.setTexture({ setFilters() {}, setWraps() {}, getImage: () => ({ width: p.width, height: p.height }) });
	const data = new core.SkeletonJson(new core.AtlasAttachmentLoader(atlas)).readSkeletonData(fs.readFileSync(`${dir}/${who}/${who}.json`, 'utf8'));
	const dur = (n) => data.findAnimation(n).duration, rows = {};
	for (const phase of [0, .13, .29, .41, .55, .68, .83]) for (const seq of [['win'], ['cast'], ['idle2'], ['bigIn', 'bigwin', 'bigOut']]) {
		const sk = new core.Skeleton(data), st = new core.AnimationState(new core.AnimationStateData(data));
		const set = (n, loop) => { if (!MIX[n]) st.setEmptyAnimation(0, 0); st.setAnimation(0, n, loop).mixDuration = MIX[n]; };
		set('idle', true);
		const plan = [['idle', seq[0] === 'idle2' ? dur('idle') : dur('idle') * (1 + phase)], ...seq.map((n) => [n, n === 'bigwin' ? 2.4 * (1 + phase) : dur(n)]), ['idle', 1.2]];
		const pts = ['chest', 'head', 'handL', 'hips'].map((n) => sk.findBone(n)); let hist = [], prev = '';
		for (const [k, [n, len]] of plan.entries()) {
			if (k) set(n, n === 'idle' || n === 'bigwin');
			for (let f = 0; f < Math.round(len * 60); f++) {
				if (!old) prepareDriverFrame(st.tracks[0], 1/60, (f+1)*1000/60, {at:0,speed:1,volleyMs:0});
				st.update(1 / 60); st.apply(sk); sk.updateWorldTransform(core.Physics.update);
				hist.push(pts.map((b) => [b.worldX, b.worldY])); if (hist.length > 3) hist.shift();
				if (hist.length < 3 || !k || f > 24) continue;
				const j = Math.max(...pts.map((_, i) => (i === 2 && n !== 'idle' ? 0 : 1) * Math.hypot(hist[2][i][0] - 2 * hist[1][i][0] + hist[0][i][0], hist[2][i][1] - 2 * hist[1][i][1] + hist[0][i][1])));
				const key = `${prev}>${n}`; rows[key] = Math.max(rows[key] ?? 0, j);
			}
			prev = n;
		}
	}
	bad += Object.entries(rows).filter(([k, v]) => v > limit(k)).length;
	console.log(who, Object.entries(rows).map(([k, v]) => `${k} ${v.toFixed(2)}${v > limit(k) ? '!' : ''}`).join('  '));
}
console.log(bad ? `cast motion: ${bad} hand-over(s) above the limit` : 'cast motion: every hand-over is smooth'); process.exit(bad ? 1 : 0);
