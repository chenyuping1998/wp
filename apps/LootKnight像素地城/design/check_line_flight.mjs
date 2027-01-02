// The win lines' crescent (src/game/lineFlight.ts), flown frame by frame.
//
//   node design/check_line_flight.mjs
//
// From the knight's hand and from the boss's staff, to every first row, for lines of 2-5 cells in normal and turbo time:
// - it is on every cell when the phrase says it is;
// - it never jumps and never stands still: each display frame moves it on, and from the first cell at the line's pace;
// - it never turns on the spot: at most a sixth of a turn a frame (turbo: a quarter);
// - it always has a drawing (crescentAt): one of 7 headings, the crescent itself gone with its flight, its wake only behind it.
const src = (file) => import(new URL(`../src/game/${file}`, import.meta.url));
const { throwFrom, comeIn, flightAt, crescentAt, burstsWith, OUT_MS } = await src('lineFlight.ts');

const [W, H, FRAME] = [224, 147, 1000 / 60];
const problems = [];
let flown = 0;
for (const turbo of [false, true]) {
	for (const beat of [454.5, 405, 382]) {
		const b = turbo ? beat / 2 : beat;
		for (const hand of [{ x: 1380, y: 610 }, { x: 1400, y: 400 }, { x: 560, y: 1150 }]) {
			for (let first = 1; first <= 5; first++) {
				for (const n of [2, 3, 4, 5]) {
					for (const drift of [-1, 0, 1]) {
						const rows = Array.from({ length: n }, (_, i) => Math.min(5, Math.max(1, first + drift * i)));
						const hop = (n <= 3 ? 0.5 : 0.25) * b;
						const from = 1000;
						const start = from + (2 - ((n - 1) * hop) / b) * b;
						const line = { points: rows.map((row, i) => ({ x: W * (i + 0.5), y: (row - 0.5) * H })), hits: rows.map((_, i) => start + i * hop) };
						for (const thrown of [true, false]) {
							line.way = thrown ? throwFrom(hand, line, from, H) : comeIn(line);
							flown += 1;
							const label = `${turbo ? 'turbo ' : ''}${n} cells from row ${first}${thrown ? ` from ${hand.x},${hand.y}` : ', nobody throwing'}`;
							const fail = (text) => problems.push(`${label}: ${text}`);
							line.hits.forEach((hit, i) => {
								const p = flightAt(line, hit);
								if (!p || Math.hypot(p.x - line.points[i].x, p.y - line.points[i].y) > 1) fail(`is not on cell ${i + 1} at its hit`);
							});
							let last;
							let heading;
							for (let t = line.way.from; t < line.hits.at(-1) + OUT_MS; t += FRAME) {
								const p = flightAt(line, t);
								if (!p) fail('is gone in mid-flight');
								if (last && p) {
									const step = Math.hypot(p.x - last.x, p.y - last.y);
									if (step < 4) fail(`stands still ${Math.round(t - line.way.from)} ms in`);
									if (step > (turbo ? 290 : 145)) fail(`jumps ${Math.round(step)} units in one frame`);
									const now = Math.atan2(p.y - last.y, p.x - last.x);
									if (heading !== undefined && t < line.hits[0]) {
										const turn = Math.abs(((now - heading + 3 * Math.PI) % (2 * Math.PI)) - Math.PI);
										if (turn > (turbo ? Math.PI / 2 : Math.PI / 3)) fail(`turns ${Math.round((turn * 180) / Math.PI)} degrees in one frame`);
									}
									heading = now;
								}
								last = p;
								for (let wake = 0; wake < 4; wake++) {
									const cel = crescentAt(line, t, wake)?.cel;
									const ending = t > line.hits.at(-1);
									if (!cel) {
										if (!(wake && ending)) fail(wake ? 'its wake is gone in mid-flight' : 'has no drawing in mid-flight');
									} else if (!/^([0-6][0-2]|w[0-6][1-3]|x[0-6][0-3])$/.test(cel)) fail(`asks for the drawing ${cel}`);
									else if (wake === 0 && cel.startsWith('x') !== ending) fail(ending ? 'does not break up past the last cell' : 'breaks up on the way');
								}
							}
							if (crescentAt(line, line.way.from - 1) || crescentAt(line, line.hits.at(-1) + OUT_MS + 1)) fail('is drawn before it flies or after it is gone');
						}
					}
				}
			}
		}
	}
}
// ── lines that cross take a cell at the same moment: it bursts once, and no two bursts share a name (WinLines keys them) ──
{
	const cell = (reel, row, at) => ({ x: W * (reel + 0.5), y: (row - 0.5) * H, at });
	let bursts = [];
	// five lines in step over five reels, all meeting on the middle row of every other reel
	for (let reel = 0; reel < 5; reel++) for (const row of [1, 2, 3, 4, 5]) bursts = burstsWith(bursts, [cell(reel, reel % 2 ? row : 3, 1000 + reel * 114)], 1000 + reel * 114);
	if (new Set(bursts.map((burst) => burst.id)).size !== bursts.length) problems.push('two bursts share a name');
	if (bursts.length !== 13) problems.push(`crossing lines gave ${bursts.length} bursts on 13 cells`);
	if (burstsWith(bursts, [cell(4, 3, 2000)], 2000).filter((burst) => burst.x === W * 4.5).length !== 2) problems.push('a later line does not burst on a cell taken before');
	if (burstsWith(bursts, [], 9000).length) problems.push('bursts that are long over stay on the board');
}
if (problems.length) {
	console.error(`FAIL: ${problems.length} problem(s) in the crescent's flight`);
	for (const line of [...new Set(problems)].slice(0, 20)) console.error(`  - ${line}`);
	process.exit(1);
}
console.log(`OK: ${flown} crescents flown, each on its cells on time, never still, never turning on the spot; crossing lines burst a cell once`);
