// Every clip as the game plays it (flutter on top, physics running), frame by frame: node audit.mjs [mg|fg] [--ship]
//   broken art: a triangle turned over against its winding at rest, or stretched past 2.2x its longest side
//   reach: nothing of him over the board (x < -300; what he holds -340), nothing past the screen's edge (342)
import fs from 'fs';
import path from 'path';
import { APP, Player, core, dirOf, draws, parse } from './stage42.mjs';
const ship = process.argv.includes('--ship'), only = process.argv.slice(2).filter((a) => a === 'mg' || a === 'fg');
// Turned-over area (skeleton units²) a slot may show. The insides of a folded elbow lie under the forearm (looked at
// zoomed in on 2026-12-26: clean); everything else is a sliver of outline. More than this is new and must be looked at.
const ROOM = { mg: { foreR: 900, upperR: 600, upperL: 260, foreL: 160, antenna: 220, cape: 160 }, fg: {} }, SLIVER = 95;
// what has to stay: the runtime asks for these by name
const NEED = 'idle glance lookout weightShift headBob peek stretch nodOff nod alert flinch sigh shakeHead ping zap throwit hopHop wiggle fistPump cheer taDa bow chestbeat anticipation control dance flutter'.split(' ');
const OWN = { mg: 'salute checkRemote tapHelmet heroPose floaty capeSwirl'.split(' '), fg: 'wave scratchHead potSlip skySearch shiver netSwing'.split(' ') };
const LOOPS = ['idle', 'dance', 'control', 'anticipation'];
let bad = 0;
for (const cast of only.length ? only : ['mg', 'fg']) {
	const D = ship ? path.join(APP, 'static/assets/spines', cast === 'mg' ? 'sushiMaster' : 'sushiApprentice') : dirOf(cast);
	const data = parse(JSON.parse(fs.readFileSync(path.join(D, 'monkey.json'), 'utf8')), fs.readFileSync(path.join(D, 'monkey.atlas'), 'utf8'));
	const area = (v, a, b, c) => (v[b * 2] - v[a * 2]) * (v[c * 2 + 1] - v[a * 2 + 1]) - (v[c * 2] - v[a * 2]) * (v[b * 2 + 1] - v[a * 2 + 1]);
	const props = new Set(cast === 'mg' ? ['foreL', 'aerial', 'handL', 'signalL', 'lightL'] : ['foreL', 'lightL', 'cuffL', 'signalA']);
	const skip = new Set(['signalL', 'signalA', 'lightA', 'lightL']);
	const rest = {};
	{ const p = new Player(data); p.sk.setToSetupPose(); p.sk.updateWorldTransform(core.Physics.none); for (const d of draws(p.sk)) rest[d.att] = [...d.xy]; }
	const len = (v, a, b) => Math.hypot(v[a * 2] - v[b * 2], v[a * 2 + 1] - v[b * 2 + 1]);
	const rows = [];
	for (const n of [...NEED, ...OWN[cast]]) if (!data.findAnimation(n)) { bad++; rows.push(`${n} is missing`); }
	for (const a of data.animations) {
		if (a.name === 'flutter') continue;
		const p = new Player(data), flips = {}, stretch = {}; let minX = 0, minP = 0, top = 0, maxX = 0, tip = '', late = 0;
		p.play(a.name, LOOPS.includes(a.name)); p.step(0);
		const T = a.duration * (LOOPS.includes(a.name) ? 2 : 1) + 0.3;
		for (let t = 0; t < T; t += 1 / 60) {
			p.step(1 / 60);
			for (const d of draws(p.sk)) {
				if (skip.has(d.slot)) continue;
				const v = d.xy, r = rest[d.att];
				for (let i = 0; i < v.length; i += 2) { if (props.has(d.slot)) minP = Math.min(minP, v[i]); else minX = Math.min(minX, v[i]); top = Math.max(top, v[i + 1]); }
				for (let i = 0; i < v.length; i += 2) if (v[i] > maxX) { maxX = v[i]; tip = d.slot; late = +t.toFixed(2); }
				if (!r || r.length !== v.length) continue;
				let n = 0, s = 0;
				for (let i = 0; i < d.tri.length; i += 3) {
					const [x, y, z] = [d.tri[i], d.tri[i + 1], d.tri[i + 2]], a0 = area(r, x, y, z), a1 = area(v, x, y, z);
					if (Math.abs(a0) > 4 && a0 * a1 < 0 && Math.abs(a1) > 4) n += Math.abs(a1) / 2;
					if (len(v, x, y) > 2.2 * len(r, x, y) + 6) s++;
				}
				if (n && n > (flips[d.slot]?.[0] ?? 0)) flips[d.slot] = [Math.round(n), +t.toFixed(2)];
				if (s && s > (stretch[d.slot]?.[0] ?? 0)) stretch[d.slot] = [s, +t.toFixed(2)];
			}
		}
		const f = Object.entries(flips).filter(([k, v]) => v[0] > (ROOM[cast][k] ?? SLIVER)).map(([k, v]) => `${k} ${v[0]}@${v[1]}`), g = Object.entries(stretch).filter(([, v]) => v[0] > 2).map(([k, v]) => `${k} ${v[0]}@${v[1]}`);
		const reach = minX < -300 || minP < -340 || maxX > 342;
		if (f.length || g.length || reach) { bad++; rows.push(`${a.name.padEnd(13)} ${f.length ? 'FLIP ' + f.join(' ') : ''} ${g.length ? 'STRETCH ' + g.join(' ') : ''} ${reach ? `REACH ${minX.toFixed(0)}/${minP.toFixed(0)}/${maxX.toFixed(0)} ${tip}@${late}` : ''}`); }
		if (process.env.V) rows.push(`  ${a.name} x ${minX.toFixed(0)}/${minP.toFixed(0)} right ${maxX.toFixed(0)} ${tip}@${late} top ${top.toFixed(0)}`);
	}
	console.log(cast, data.animations.length, 'clips'); console.log(rows.join('\n') || '  clean');
}
process.exit(bad ? 1 : 0);
