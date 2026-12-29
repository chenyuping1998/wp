// Gate: a replay and a resumed round must show the same boards as the round itself (self-check 2026-12-22, [171]).
//
// game/bookOrder.ts finds an event's neighbours in the list being played. This plays the three shapes that list can have
// (normal bet; replay = snapshot + everything; resumed = snapshot + everything from event k, for every reveal k) and asks,
// for every reveal and every wildTransfer, whether it finds the same neighbour as the book does. It also fails if the
// handlers go back to using `bookEvent.index` as a position.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { eventAfter, revealOf } = await import(path.join(root, 'src/game/bookOrder.ts'));
const problems = [];

const handlers = fs.readFileSync(path.join(root, 'src/game/bookEventHandlerMap.ts'), 'utf8');
for (const [i, line] of handlers.split('\n').entries())
	if (/bookEvents\s*\[[^\]]*\bindex\b|bookEvents\.slice\([^)]*\bindex\b/.test(line)) problems.push(`bookEventHandlerMap.ts:${i + 1} uses a book index as a list position: ${line.trim()}`);

// a round with conversions in the base game and in the feature, a dead spin between them, a retrigger
const types = ['reveal', 'wildTransfer', 'winInfo', 'setWin', 'setTotalWin', 'freeSpinTrigger', 'updateGlobalMult'];
for (let spin = 0; spin < 6; spin++) types.push('updateFreeSpin', 'reveal', ...(spin % 3 === 1 ? [] : ['wildTransfer', 'rallyPoints', ...(spin % 2 ? ['freeSpinRetrigger'] : []), 'winInfo', 'setWin']), 'setTotalWin');
types.push('freeSpinEnd', 'finalWin');
const book = types.map((type, index) => ({ index, type }));
const own = (event) => book.slice(0, event.index).findLast((other) => other.type === 'reveal');

const shapes = { 'normal bet': book };
for (const k of [0, ...book.filter((event) => event.type === 'reveal').map((event) => event.index)])
	shapes[k ? `resumed at ${k}` : 'replay'] = [{ index: 0, type: 'createBonusSnapshot' }, ...book.slice(k)];
let checked = 0;
for (const [shape, list] of Object.entries(shapes))
	for (const event of list) {
		if (event.type === 'reveal' && ++checked && eventAfter(list, event) !== book[event.index + 1]) problems.push(`${shape}: the event after reveal ${event.index} is ${eventAfter(list, event)?.type}, the book has ${book[event.index + 1].type}`);
		if (event.type === 'wildTransfer' && ++checked && revealOf(list, event) !== own(event)) problems.push(`${shape}: spike ${event.index} belongs to reveal ${own(event).index}, found ${revealOf(list, event)?.index}`);
	}
if (problems.length) {
	console.error(`check_replay_order: ${problems.length} problem(s)`);
	for (const problem of problems.slice(0, 12)) console.error('  ' + problem);
	process.exit(1);
}
console.log(`OK: replay and resumed rounds find their own boards (${checked} neighbours, ${Object.keys(shapes).length} list shapes)`);
