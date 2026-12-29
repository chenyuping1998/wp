// Build gate (2026-12-28): the cast's in-between warps (static/assets/castSpine43/<who>/warp.json, design/人物逐格_20261209/
// warp_table.py) come from the atlases this build ships and hold every pair of neighbouring drawings, both ways. A stale
// table would push the wrong drawing.
import fs from 'node:fs';
import crypto from 'node:crypto';
const root = new URL('../static/assets/castSpine43/', import.meta.url);
const src = fs.readFileSync(new URL('../src/game/castBigWin.ts', import.meta.url), 'utf8');
const NAMES = 'REST M_R2 F2 M_23 F3 M_34 F4 M_45 F5 M_56 F6 M_67 F7 M_7R'.split(' ');
const order = (text) => [...text.matchAll(/\[(\w+), \d+\]/g)].map((m) => NAMES.indexOf(m[1]));
const track = { win_big: ['IN', 'LOOP', 'OUT'].flatMap((k) => order(src.match(new RegExp(`BIG_${k}: readonly Step\\[\\] = \\[(.*)\\];`))[1])).concat(0) };
for (const m of ['pump', 'trigger', 'collect']) track[m] = [0, ...order(src.match(new RegExp(`${m}: \\[(.*)\\],\\n`))[1])];
let n = 0, cut = 0;
for (const who of ['dj', 'host']) {
	const table = JSON.parse(fs.readFileSync(new URL(`${who}/warp.json`, root)));
	for (const [move, seq] of Object.entries(track)) {
		const e = table[move], sha = crypto.createHash('sha256').update(fs.readFileSync(new URL(`${who}/ss_${who}_${move}.webp`, root))).digest('hex').slice(0, 16);
		if (e?.atlas !== sha) throw Error(`${who} ${move}: warp table built from another atlas — re-run design/人物逐格_20261209/warp_table.py`);
		for (let i = 0; i + 1 < seq.length; i++) {
			const [a, b] = [seq[i], seq[i + 1]];
			if (a === b) continue;
			if (e.dropped.includes(`${Math.min(a, b)}>${Math.max(a, b)}`)) { cut++; continue; }
			for (const k of [`${a}>${b}`, `${b}>${a}`]) {
				if (Buffer.from(e.pairs[k] ?? '', 'base64').length !== e.grid[0] * e.grid[1] * 2) throw Error(`${who} ${move}: no warp ${k} — re-run warp_table.py`);
				n++;
			}
		}
	}
}
console.log(`check_cast_warp: ${n} warps match the atlases, ${cut} swaps cut on purpose`);
