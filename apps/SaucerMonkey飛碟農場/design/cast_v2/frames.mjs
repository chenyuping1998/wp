// contact sheet of clips as the game plays them:  node frames.mjs mg|fg out.png "clip clip:n clip@t1,t2" [cols] [scale]
import fs from 'fs';
import path from 'path';
import { Player, dirOf, draws, parse, readPng, sheet } from './stage42.mjs';
const [cast, out, list, cols = '10', scale = '0.25', view] = process.argv.slice(2);
const D = dirOf(cast), data = parse(JSON.parse(fs.readFileSync(path.join(D, 'monkey.json'))), fs.readFileSync(path.join(D, 'monkey.atlas'), 'utf8'));
const page = readPng(path.join(D, 'monkey.png')), frames = [];
for (const it of list.split(' ')) {
	const [name, at] = it.split('@'), [clip, n] = name.split(':'), a = data.findAnimation(clip), T = a.duration;
	const N = Number(n ?? cols), times = at ? at.split(',').map(Number) : Array.from({ length: N }, (_, i) => (T * i) / N);
	const p = new Player(data); p.play(clip, ['idle', 'dance', 'control', 'anticipation'].includes(clip));
	p.step(0); let t = 0;
	for (const g of times) { while (t < g - 1e-6) { const h = Math.min(1 / 60, g - t); p.step(h); t += h; } frames.push({ draws: draws(p.sk) }); }
}
console.log(sheet(out, frames, page, { cols: Number(cols), scale: Number(scale), ...(view ? { view: view.split(',').map(Number) } : {}) }));
