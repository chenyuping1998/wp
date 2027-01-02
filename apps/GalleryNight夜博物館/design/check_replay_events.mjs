/**
 * A bet replay and a resumed round must find the same neighbours as the first play (2026-12-25).
 *
 * They play a list that opens with a snapshot event and may start mid-book (utils.ts convertTorResumableBet), so an event
 * must be looked up by its place in the list (src/game/bookPlace.ts), never by its `index`. With `index` a replayed
 * conversion swapped in the board of the spin before it.
 *
 *   node --experimental-strip-types design/check_replay_events.mjs
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const { neighbour, lastBefore } = await import(pathToFileURL(path.join(root, 'src/game/bookPlace.ts')).href);
const errors = [];

// 1. nobody walks the list by `index`
for (const file of ['src/game/bookEventHandlerMap.ts', 'src/game/utils.ts', 'src/game/actor.ts']) {
	const lines = fs.readFileSync(path.join(root, file), 'utf8').split(/\r?\n/);
	lines.forEach((line, i) => {
		if (/bookEvents\s*\[[^\]]*\.index|bookEvents\.slice\([^)]*index|\bbookEvent\.index\s*[+-]/.test(line))
			errors.push(`${file}:${i + 1} looks an event up by its index: ${line.trim()}`);
	});
}

// 2. the same neighbours in the first play, in a replay, and in a round resumed at each of its reveals
const books = JSON.parse(fs.readFileSync(path.join(root, 'src/dev/devBooks.json'), 'utf8'));
let events = 0;
let lists = 0;
for (const [key, samples] of Object.entries(books))
	for (const book of samples) {
		const play = book.state;
		if (play.some((e, i) => e.index !== i)) errors.push(`${key}: the book's own indices are not in order`);
		const starts = play.flatMap((e, i) => (i === 0 || e.type === 'reveal' ? [i] : []));
		for (const at of starts) {
			lists += 1;
			const list = [{ type: 'createBonusSnapshot', index: 0, bookEvents: play.slice(0, at) }, ...play.slice(at)];
			for (const e of play.slice(at)) {
				events += 1;
				const i = play.indexOf(e);
				if (neighbour(list, e, 1) !== play[i + 1]) errors.push(`${key} event ${i} resumed at ${at}: another next event`);
				if (i > at && neighbour(list, e, -1) !== play[i - 1]) errors.push(`${key} event ${i} resumed at ${at}: another event before`);
				const reveal = play.slice(at, i).findLast((x) => x.type === 'reveal');
				if (lastBefore(list, e, 'reveal') !== reveal) errors.push(`${key} event ${i} resumed at ${at}: another reveal`);
			}
		}
	}

if (errors.length) {
	console.error(errors.slice(0, 12).join('\n'));
	console.error(`FAIL: ${errors.length} problem(s)`);
	process.exit(1);
}
console.log(`OK: ${events} events in ${lists} replayed or resumed lists find the same neighbours as the first play`);
