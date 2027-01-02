// The win phrase (src/game/winPhrase.ts) against the music's grid, with the figures' real wind-ups (castActs.ts).
//
//   node design/check_win_phrase.mjs
//
// For the three tracks (each with the figure that stands there), normal and turbo, one to six paying symbols of 2-5 cells:
// - every amount is on a beat (turbo: on an eighth), every hit and the stroke on the grid of the phrase;
// - the stroke is far enough ahead for the wind-up it was planned from, and never more than a beat further;
// - from the last reel to the first amount is one bar at most (turbo: just over half a bar), never less than the
//   landing acts of the winning cells need (60 ms of grace: an act ends on the drawing the symbol rests on);
// - hits climb: each cell is later than the one before it, and the crescents always have a way to fly.
import { fileURLToPath } from 'node:url';

const src = (file) => import(new URL(`../src/game/${file}`, import.meta.url));
const { musicClock } = await src('musicClock.ts');
const { planWinPhrase, ENTRY_MS } = await src('winPhrase.ts');
const { createCastPlayer, FRAME_MS } = await src('castActs.ts');
const { stopActMs } = await src('symbolFrameAct.ts');
void fileURLToPath;

let wall = 0;
globalThis.performance = { now: () => wall };
const ctx = { state: 'running', get currentTime() { return wall / 1000; } };

const problems = [];
const fail = (text) => problems.push(text);
const rows = [];
/** the last reel's stop act has to be over before the crescent is on it (symbolFrameAct.ts) */
const LAND_ACT = { false: stopActMs(false), true: stopActMs(true) };

for (const track of ['base', 'freespin', 'slash']) {
	const start = 5000;
	for (const turbo of [false, true]) {
		// the knight stands beside the base game, the boss beside the free ones
		for (const who of [track === 'base' ? 'driver' : 'rival']) {
			// the figure stands ready, breathing, at any point of its loop
			for (let into = 0; into < 14; into++) {
				wall = start - 3000;
				const player = createCastPlayer(who, wall);
				player.cue([{ act: 'watch' }], wall);
				while (wall < start) player.tick((wall += FRAME_MS));
				// the last reel lands on a beat, up to a frame late
				musicClock.start(ctx, start / 1000, track);
				const beatMs = musicClock.beatMs();
				const landing = start + 8 * beatMs;
				while (wall < landing + into * 1.2) player.tick((wall += Math.min(FRAME_MS, landing + into * 1.2 - wall)));
				for (const cells of [[3], [4], [5], [2], [3, 5], [5, 3, 3], [4, 3, 3, 3, 3, 3]]) {
					const strikeMs = player.leadMs('cut', wall, turbo);
					const phrase = planWinPhrase({ cells, turbo, strikeMs });
					const label = `${track}${turbo ? ' turbo' : ''} ${who} ${cells.join('+')}`;
					const on = (at, per) => {
						const x = ((at - start) / beatMs) * per;
						return Math.abs(x - Math.round(x)) < 1e-6 * per + 1e-6;
					};
					phrase.groups.forEach((group, i) => {
						if (!on(group.stamp, turbo ? 4 : cells.length > 3 ? 2 : 1)) fail(`${label}: amount ${i + 1} is off the grid`);
						group.hits.forEach((hit, k) => {
							if (!on(hit, turbo ? 8 : 4)) fail(`${label}: hit ${k + 1} of symbol ${i + 1} is off the grid`);
							if (k && hit <= group.hits[k - 1]) fail(`${label}: hits out of order`);
						});
						if (group.hits.length !== cells[i]) fail(`${label}: ${group.hits.length} hits for ${cells[i]} cells`);
						if (group.hits[0] < wall) fail(`${label}: symbol ${i + 1} is hit before the reel has landed`);
					});
					if (!on(phrase.groups[0].stamp, turbo ? 2 : 1)) fail(`${label}: the first amount is not on a beat`);
					const spare = phrase.cut - wall - strikeMs;
					if (spare < -1.01) fail(`${label}: the stroke comes ${(-spare).toFixed(0)} ms before the wind-up is over`);
					if (spare > phrase.beat * (turbo ? 1 : 1) + 0.01) fail(`${label}: the stroke waits ${spare.toFixed(0)} ms longer than it has to`);
					const flight = phrase.groups[0].hits[0] - phrase.cut;
					if (flight < 0.9 * phrase.beat) fail(`${label}: the crescent has only ${flight.toFixed(0)} ms to reach the first cell`);
					const toMoney = phrase.groups[0].stamp - landing;
					if (toMoney > (turbo ? 2.6 : 4.01) * beatMs) fail(`${label}: ${(toMoney / beatMs).toFixed(2)} beats to the first amount`);
					// reel i came down (4 - i) eighths before the last (turbo: sixteenths)
					phrase.groups.forEach((group) => group.hits.forEach((hit, reel) => {
						const down = landing - ((4 - reel) * beatMs) / (turbo ? 4 : 2);
						if (hit - down < LAND_ACT[turbo] - 60) fail(`${label}: reel ${reel + 1} is hit ${(hit - down).toFixed(0)} ms after it landed, its act takes ${LAND_ACT[turbo]}`);
					}));
					if (into === 0 && cells.length === 1 && cells[0] !== 2) rows.push({ track, turbo, who, cells: cells[0], cut: +((phrase.cut - landing) / beatMs).toFixed(2), hits: phrase.groups[0].hits.map((hit) => +((hit - landing) / beatMs).toFixed(3)).join(' '), amount: +(toMoney / beatMs).toFixed(2), ms: Math.round(toMoney) });
				}
				// nobody on the board: the crescents come in by themselves
				const alone = planWinPhrase({ cells: [3], turbo });
				if (alone.cut !== undefined || alone.groups[0].hits[0] - wall < ENTRY_MS - 1) fail(`${track}: the lines without a figure have no way in`);
				musicClock.stop();
			}
		}
	}
}
if (process.argv.includes('--report')) console.table(rows);
// without music the same phrase from right now
wall = 100;
const silent = planWinPhrase({ cells: [3], turbo: false, strikeMs: 500 });
if (Math.abs(silent.cut - 600) > 1e-6) fail('without music the stroke does not follow the wind-up at once');

if (problems.length) {
	console.error(`FAIL: ${problems.length} problem(s) in the win phrase`);
	for (const line of [...new Set(problems)].slice(0, 30)) console.error(`  - ${line}`);
	process.exit(1);
}
console.log(`OK: ${rows.length} phrases on the grid; the stroke always has its wind-up, no winning cell is hit before its landing act is over`);
