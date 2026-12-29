// Build gate (2026-12-29): the cooks' in-between warps (static/assets/pickle/castDrawn/warp.json, design/人物逐格_20261209/
// warp_table.py) come from the drawings this build ships and hold every pair of neighbouring drawings, both ways. A stale
// table would push the wrong drawing.
import fs from 'node:fs';
import crypto from 'node:crypto';
const root = new URL('../static/assets/pickle/castDrawn/', import.meta.url);
const src = fs.readFileSync(new URL('../src/game/castDrawnData.ts', import.meta.url), 'utf8');
const data = JSON.parse(src.slice(src.indexOf('= {', src.indexOf('CAST_DRAWN_DATA')) + 2).trim().replace(/;$/, '').replace(/,(\s*[}\]])/g, '$1'));
const table = JSON.parse(fs.readFileSync(new URL('warp.json', root)));
const redo = 're-run design/人物逐格_20261209/warp_table.py';
let n = 0, cut = 0;
for (const [who, clips] of Object.entries(data))
	for (const clip of Object.values(clips)) {
		const sheet = clip.frames.map((f) => f.key.match(/_(bigwin|trigger|levelup)_/)?.[1]).find(Boolean);
		const e = table[who]?.[sheet];
		if (!e) throw Error(`${who} ${sheet}: no warps — ${redo}`);
		for (const { name } of clip.frames) {
			const art = fs.readFileSync(new URL(`${who}/${name === 'r' ? 'rest' : `${sheet}_${name}`}.webp`, root));
			if (e.art[name] !== crypto.createHash('sha256').update(art).digest('hex').slice(0, 16)) throw Error(`${who} ${sheet} ${name}: warps built from another drawing — ${redo}`);
		}
		for (let i = 0; i + 1 < clip.frames.length; i++) {
			const [a, b] = [clip.frames[i].name, clip.frames[i + 1].name];
			if (a === b) continue;
			if (e.dropped.includes([a, b].sort().join('>'))) { cut++; continue; }
			for (const k of [`${a}>${b}`, `${b}>${a}`]) {
				if (Buffer.from(e.pairs[k] ?? '', 'base64').length !== e.grid[0] * e.grid[1] * 2) throw Error(`${who} ${sheet}: no warp ${k} — ${redo}`);
				n++;
			}
		}
	}
console.log(`check_cast_warp: ${n} warps match the drawings, ${cut} swaps cut on purpose`);
