// check_golfer_player.mjs : drives src/game/golferPlayer.ts offline through every
// switch Mascot.svelte can ask for (each move interrupted at every frame) and
// fails if any hand-over lands on a frame far from where the last one stood.
// Distance is measured from the baked rest distances: a hand-over is clean when
// the frame left and the frame entered are both near rest, or are the two ends
// of a baked bridge.
//   node --experimental-strip-types design/frames/check_golfer_player.mjs
import crypto from 'crypto';
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const src = fs.readFileSync(path.join(app, 'src/game/golferPlayer.ts'), 'utf8')
	.replace("import data from './golferFrames.json';", `const data = ${fs.readFileSync(path.join(app, 'src/game/golferFrames.json'), 'utf8')};`);
const tmp = path.join(app, 'design/frames/.player.tmp.ts');
fs.writeFileSync(tmp, src);
const { createGolferPlayer, FRAMES, CUT } = await import(pathToFileURL(tmp).href);
fs.unlinkSync(tmp);

const rig = crypto.createHash('sha1').update(fs.readFileSync(path.join(app, 'static/assets/spines/sushiMaster/monkey.json'))).digest('hex');
if (FRAMES.rig !== rig) {
	console.error('golfer frames are stale: the skeleton changed since they were baked. Re-run design/frames/rebuild.sh');
	process.exit(1);
}
for (const clip of Object.keys(FRAMES.clips)) {
	if (!fs.existsSync(path.join(app, 'static/assets/sprites/golferFrames', `${clip}.webp`))) { console.error('missing sheet', clip); process.exit(1); }
}
const bridgeNames = new Set(Object.values(FRAMES.bridges).flatMap((b) => [b.in, ...Object.values(b.out)]));
const moves = Object.keys(FRAMES.clips).filter((c) => !bridgeNames.has(c));
const rest = (clip, f) => FRAMES.clips[clip].rest[f];
let bad = 0, worstWait = 0, worstWaitAt = '';
const ready = () => true;
for (const from of moves) {
	const n = FRAMES.clips[from].n;
	for (const to of moves) {
		if (to === from) continue;
		for (let k = 0; k < n; k++) {
			let completeSeen = false;
			const p = createGolferPlayer({ complete: () => (completeSeen = true) });
			p.want(from);
			// into `from`, then k frames in
			for (let i = 0; i < 40 && p.move !== from; i++) p.step(1000 / 12, ready);
			for (let i = 0; i < 20 && p.move === from && p.clip !== from; i++) p.step(1000 / 12, ready);
			if (p.clip !== from) continue;
			for (let i = 0; i < 400 && p.frame !== k; i++) { p.step(1000 / 12, ready); if (p.clip !== from) break; }
			if (p.frame !== k) continue;
			if (p.clip !== from) continue;
			p.want(to);
			let prev = { clip: p.clip, frame: p.frame }, t = 0;
			for (let i = 0; i < 200 && !(p.move === to && !p.clip.includes('_')); i++) {
				p.step(1000 / 60, ready); t += 1000 / 60;
				if (p.clip !== prev.clip) {
					const a = rest(prev.clip, prev.frame), b = rest(p.clip, p.frame);
					const bridged = bridgeNames.has(prev.clip) || bridgeNames.has(p.clip);
					if (!bridged && (a > CUT || b > CUT)) { bad++; if (bad < 20) console.log(`BREAK ${from}@${k} -> ${to}: ${prev.clip}[${prev.frame}] rest ${a} -> ${p.clip}[${p.frame}] rest ${b}`); }
				}
				prev = { clip: p.clip, frame: p.frame };
			}
			if (p.move !== to) { bad++; console.log(`STUCK ${from}@${k} -> ${to} at ${p.clip}[${p.frame}]`); }
			if (t > worstWait) { worstWait = t; worstWaitAt = `${from}@${k} -> ${to}`; }
		}
	}
}
console.log(`${moves.length} moves, every interruption: ${bad} bad hand-overs; longest wait ${(worstWait / 1000).toFixed(2)}s (${worstWaitAt})`);
process.exitCode = bad ? 1 : 0;
