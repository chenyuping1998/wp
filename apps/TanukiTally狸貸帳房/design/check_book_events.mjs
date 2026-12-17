// Every event the maths writes must have a handler.
//
// The runner plays book events in order; an event with no handler is skipped
// with a console error, and a hold-and-win round that skips its events shows a
// board that disagrees with the win (stake-submission-rules trap 3). The event
// list comes from the maths itself (library/configs/event_config_<mode>.json,
// one key per event type it can emit) plus the dev catalogue books, and is
// checked against the handler map and the BOOK_EVENT_TYPES list.
// Usage: node design/check_book_events.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const appRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
import { mathGameDir } from '../../../tools/math_game_dir.mjs';
const configs = path.join(mathGameDir('TanukiTally'), 'library/configs');
const types = new Set();
for (const mode of ['base', 'buy_coin', 'bonus', 'bonus_plus']) {
	const file = path.join(configs, `event_config_${mode}.json`);
	if (!fs.existsSync(file)) {
		console.error(`missing ${file}`);
		process.exit(1);
	}
	for (const t of Object.keys(JSON.parse(fs.readFileSync(file, 'utf8')))) types.add(t);
}
const dev = path.join(appRoot, 'src/dev/devBooks.json');
const actions = new Set();
if (fs.existsSync(dev)) {
	for (const book of Object.values(JSON.parse(fs.readFileSync(dev, 'utf8'))))
		for (const e of book.events) {
			types.add(e.type);
			if (e.action) actions.add(`${e.type}/${e.action}`);
		}
}
const map = fs.readFileSync(path.join(appRoot, 'src/game/bookEventHandlerMap.ts'), 'utf8');
const body = map.slice(map.indexOf('export const bookEventHandlerMap'));
const handled = new Set([...body.matchAll(/^\t(\w+): async/gm)].map((m) => m[1]));
const listed = fs.readFileSync(path.join(appRoot, 'src/game/typesBookEvent.ts'), 'utf8');
let problems = 0;
for (const t of [...types].sort()) {
	if (!handled.has(t)) (problems++, console.log(`  !! no handler for '${t}'`));
	if (!listed.includes(`'${t}'`)) (problems++, console.log(`  !! '${t}' is not in typesBookEvent.ts`));
}
for (const a of [...actions].sort()) {
	const [, action] = a.split('/');
	if (!map.includes(`'${action}'`)) (problems++, console.log(`  !! ${a}: the handler never tests action '${action}'`));
}
console.log(problems ? `${problems} book event problem(s)` : `OK: ${types.size} event types (${[...actions].join(', ')}) all handled`);
process.exit(problems ? 1 : 0);
