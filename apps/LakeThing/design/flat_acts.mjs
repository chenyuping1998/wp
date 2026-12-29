/**
 * Writes src/game/flowWarpSymbols.ts: the pieces of the drawn acts (src/game/flowWarp.ts), packed.
 *
 *   node design/flat_acts.mjs            packs design/acts/rigs.json (made by design/acts/cut_acts.py from the drawings)
 *   node design/flat_acts.mjs --check    is it packed from that, was that cut from the drawings that are here now, and do the pieces hold?
 *   node design/flat_acts.mjs --prove    does the check see what it is there for?
 *
 * The check moves every piece through its whole act, 40 steps a drawing, with the game's own formula: no triangle turns over or gets
 * pressed flat, nothing leaves the canvas by more than its see-through margin, what must not move does not, the act begins and ends as the
 * resting picture, and the outline does not jump where the picture changes.
 */
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

import { packBytes, place, unpackSymbol } from '../src/game/flowWarp.ts';

const FILE = new URL('../src/game/flowWarpSymbols.ts', import.meta.url);
const RIGS = new URL('./acts/rigs.json', import.meta.url);
const ART = new URL('../static/assets/sprites/lake/', import.meta.url);

const pack = ({ name, at, put, skins, show, on, tri, sets }) => {
	const bytes = [];
	for (const set of sets) {
		for (const [x, y] of set) {
			const [px, py] = [x + 256, y + 256];
			if (Math.min(px, py) < 0 || Math.max(px, py) > 4095) throw new Error(`${name}: a corner at ${x / 4}, ${y / 4}`);
			bytes.push(px & 255, (px >> 8) | ((py & 15) << 4), py >> 4);
		}
	}
	bytes.push(...tri.flat());
	const wears = skins.map(({ from, tex, cut }) => `{ from: ${from}, tex: ${tex}, cut: ${cut} }`).join(', ');
	return `\t\t\t{ name: ${name.includes("'") ? `"${name}"` : `'${name}'`}, n: [${sets[0].length}, ${tri.length}, ${sets.length}], at: [${at.join(', ')}], put: [${put.join(', ')}], skins: [${wears}],${show ? ` show: [${show.join(', ')}],` : ''}${on === undefined ? '' : ` on: ${on},`} d: '${packBytes(bytes)}' },`;
};
const textOf = ({ size, rest, symbols }) => `// GENERATED: node design/flat_acts.mjs, from design/acts/rigs.json. The pieces of the drawn acts; format and formula: flowWarp.ts.
import type { PackedSymbol } from './flowWarp';

export const FLOW_WARP_SYMBOLS: Record<string, PackedSymbol> = {
${Object.entries(symbols)
	.map(([name, { parts }]) => `\t${name}: {\n\t\tsize: ${size},\n\t\trest: ${rest},\n\t\tparts: [\n${parts.map(pack).join('\n')}\n\t\t],\n\t},`)
	.join('\n')}
};
`;
export const packedOf = ({ size, rest, symbols }) =>
	Object.fromEntries(
		Object.entries(symbols).map(([name, { parts }]) => [
			name,
			{
				size,
				rest,
				parts: parts.map((p) => {
					const d = /d: '([^']*)'/.exec(pack(p))[1];
					return { name: p.name, n: [p.sets[0].length, p.tri.length, p.sets.length], at: p.at, put: p.put, skins: p.skins, show: p.show, on: p.on, d };
				}),
			},
		]),
	);

/** what is wrong with the pieces; an empty list = nothing */
const STEPS = 40;
// px2 a triangle may be turned over: a sliver in the outline is not seen. More only where a piece lies under another: the board's corners under their fold,
// the bag at the corners of its label
const TURNED = 3;
const COVERED = { 'b board': 16, 'b corner, top right': 5, 'j bag': 13 };
const wrong = (rigs) => {
	const bad = [];
	for (const [symbol, packed] of Object.entries(packedOf(rigs))) {
		const { parts, size } = unpackSymbol(packed);
		const still = new Set(rigs.symbols[symbol].still);
		for (const piece of parts) {
			const say = (what) => bad.push(`${symbol} ${piece.name}: ${what}`);
			const under = parts[rigs.symbols[symbol].parts[parts.indexOf(piece)].on];
			if (under && under.at.join() !== piece.at.join()) say(`is painted on ${under.name}, which is stored at other positions`);
			const [xy, before] = [new Float32Array(piece.count * 2), new Float32Array(piece.count * 2)];
			let [turned, where, last, first] = [0, 0, -2, null];
			const area = (v, i) => {
				const [a, b, c] = [0, 1, 2].map((k) => piece.index[i + k] * 2);
				return ((v[b] - v[a]) * (v[c + 1] - v[a + 1]) - (v[b + 1] - v[a + 1]) * (v[c] - v[a])) / 2;
			};
			// the drawings lie at whole positions; an act goes up from 1 to 5 and on from 5 to 8
			for (let step = STEPS; step <= 8 * STEPS; step++) {
				const p = step / STEPS;
				const skin = place(piece, { p, from: 1, to: 8 }, xy);
				if (skin < 0) {
					last = -2;
					continue;
				}
				first ??= xy.slice();
				for (let i = 0; i < piece.index.length; i += 3) {
					const now = area(xy, i);
					if (now < Math.min(-(COVERED[`${symbol} ${piece.name}`] ?? TURNED), turned)) {
						turned = now;
						where = p;
					}
				}
				if (xy.some((v) => v < -12 || v > size + 12)) say(`leaves the canvas at ${p}`);
				if (last >= 0 && last !== skin) {
					let jump = 0;
					for (let i = 0; i < xy.length; i++) jump = Math.max(jump, Math.abs(xy[i] - before[i]));
					if (jump > 24) say(`jumps ${jump.toFixed(1)} px where its picture changes, at ${p}`);
				}
				before.set(xy);
				last = skin;
			}
			if (turned < 0) say(`a triangle turns over, ${(-turned).toFixed(1)} px2 at ${where}`);
			if (still.has(piece.name) && (piece.at.length > 1 || piece.skins.length > 1)) say('must not move, and has more than one place or picture');
			// (the bag of screws is only seen on the way to its burst: it need not be its resting picture to the last pixel)
			if ((!piece.show || piece.show[0] <= 1) && symbol !== 'j') {
				if (piece.skins[0].tex !== 0) say('does not begin as the resting picture');
				if (piece.at[0] > 1) say('does not begin at 1');
			}
			if ((!piece.show || piece.show[1] > 8) && symbol !== 'j') {
				const [a, b] = [new Float32Array(piece.count * 2), new Float32Array(piece.count * 2)];
				place(piece, { p: 1, from: 1, to: 8 }, a);
				const end = place(piece, { p: 8, from: 1, to: 8 }, b);
				const begins = !piece.show || piece.show[0] <= 1;
				if (piece.skins[end].tex !== 0) say('does not end as the resting picture');
				if (begins && a.some((v, i) => Math.abs(v - b[i]) > 0.01)) say('does not end where it began');
			}
		}
		for (const name of still) if (!parts.some((piece) => piece.name === name)) bad.push(`${symbol}: no piece "${name}"`);
	}
	return bad;
};
const sum = (path) => createHash('sha256').update(readFileSync(new URL(path, ART))).digest('hex').slice(0, 16);

const rigs = JSON.parse(readFileSync(RIGS, 'utf8'));
if (process.argv[1] !== fileURLToPath(import.meta.url)) {
	// only read from: design/acts/lay.mjs
} else if (process.argv.includes('--prove')) {
	const cases = {
		'a corner dragged across its piece': (r) => (r.symbols.h3.parts.at(-1).sets[1][0] = [1500, 1500]),
		'a still piece that moves': (r) => {
			const label = r.symbols.j.parts.find(({ name }) => name === r.symbols.j.still[0]);
			label.at = [1, 5];
			label.put = [0, 0];
		},
		'an act that does not end as it began': (r) => (r.symbols.h2.parts[0].put[r.symbols.h2.parts[0].put.length - 1] = 1),
		'a piece outside the canvas': (r) => r.symbols.h5.parts[0].sets.forEach((set) => set.forEach((corner) => (corner[0] += 1400))),
	};
	for (const [name, spoil] of Object.entries(cases)) {
		const copy = structuredClone(rigs);
		spoil(copy);
		if (!wrong(copy).length) throw new Error(`the check does not see: ${name}`);
		console.log(`sees: ${name}`);
	}
} else if (process.argv.includes('--check')) {
	const bad = wrong(rigs);
	if (readFileSync(FILE, 'utf8') !== textOf(rigs)) bad.push('src/game/flowWarpSymbols.ts is not what design/flat_acts.mjs writes');
	const cut = createHash('sha256');
	for (const name of ['cut_acts.py', 'cutlib.py']) cut.update(readFileSync(new URL(`./acts/${name}`, import.meta.url)));
	if (rigs.by !== cut.digest('hex').slice(0, 16)) bad.push('the pieces were cut before design/acts/cut_acts.py or cutlib.py changed: run cut_acts.py without a name');
	for (const [path, was] of Object.entries(rigs.art)) if (sum(path) !== was) bad.push(`${path} has changed since the pieces were cut: run design/acts/cut_acts.py`);
	if (bad.length) throw new Error(`drawn acts:\n  ${bad.join('\n  ')}`);
	const parts = Object.values(rigs.symbols).flatMap((s) => s.parts);
	console.log(`drawn acts: ${Object.keys(rigs.symbols).length} symbols, ${parts.length} pieces, ${Object.keys(rigs.art).length} drawings, ${7 * STEPS + 1} positions each`);
} else writeFileSync(FILE, textOf(rigs));
