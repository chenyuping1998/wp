/**
 * Where every piece lies at the positions told, with the game's own formula: for design/acts/look.py.
 *   node design/acts/lay.mjs <symbol> <position>[/from/to] ...        JSON to stdout
 */
import { readFileSync } from 'node:fs';

import { place, unpackSymbol } from '../../src/game/flowWarp.ts';
import { packedOf } from '../flat_acts.mjs';

const rigs = JSON.parse(readFileSync(new URL('./rigs.json', import.meta.url), 'utf8'));
const [symbol, ...positions] = process.argv.slice(2);
const { parts } = unpackSymbol(packedOf(rigs)[symbol]);
const looks = positions.map((text) => {
	const [p, from = 1, to = 8] = text.split('/').map(Number);
	return parts.map((piece) => {
		const xy = new Float32Array(piece.count * 2);
		const skin = place(piece, { p, from, to }, xy);
		return { skin, xy: skin < 0 ? [] : Array.from(xy, (v) => +v.toFixed(3)) };
	});
});
console.log(JSON.stringify({ parts: parts.map(({ name, index, skins }) => ({ name, index: [...index], skins: skins.map(({ tex, uv }) => ({ tex, uv: [...uv] })) })), looks }));
