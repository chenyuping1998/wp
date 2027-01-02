// The side figures' acting (src/game/castActs.ts), played frame by frame in plain node.
//
//   node design/check_cast_acts.mjs [--report]      (each figure in a process of its own; --who driver|rival for one)
//
// - every cel names a drawing its sheet has;
// - from EVERY drawing of every sheet, every act can be asked for: its key is on its appointment (within half a display
//   frame), no cel lasts less than two frames, and at a steady 60 fps every cel is shown for exactly the frames it has;
// - the stroke followed by the leap lands on the second appointment, normal and quick;
// - an act on its way to an appointment can be cut off for the next one at any moment (12-25: that threw, and the figure
//   on the free games' card stood still for good);
// - a sound that is tied to the key is scheduled on the appointment itself;
// - nothing moves the figure more than a few art px between two display frames (the leap is one curve).
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const FIGURES = process.argv.includes('--who') ? [process.argv[process.argv.indexOf('--who') + 1]] : ['driver', 'rival'];
if (FIGURES.length > 1) {
	const play = (who) =>
		new Promise((done) => spawn(process.execPath, ['--no-warnings', fileURLToPath(import.meta.url), ...process.argv.slice(2), '--who', who], { stdio: 'inherit' }).on('close', done));
	process.exit(Math.max(...(await Promise.all(FIGURES.map(play)))));
}

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { createCastPlayer, CAST_ACTS, CAST_EXITS, FRAME_MS, CAST_HAND } = await import(new URL('../src/game/castActs.ts', import.meta.url));

const FILES = { small: 'small', celebrate: 'win_big', watch: 'watch', lose: 'lose', getup: 'getup', flourish: 'flourish' };
const LETTER = { small: 'S', celebrate: 'B', watch: 'W', lose: 'L', getup: 'G', flourish: 'F' };
const problems = [];
const fail = (message) => problems.push(message);
const drawings = {};
for (const who of FIGURES) {
	drawings[who] = { idle: Object.keys(JSON.parse(fs.readFileSync(path.join(app, `static/assets/sprites/lootKnight/people/${who}_idle.json`), 'utf8')).frames).length };
	for (const [sheet, file] of Object.entries(FILES)) {
		const json = JSON.parse(fs.readFileSync(path.join(app, `static/assets/sprites/lootKnight/castbig/${who}_${file}.json`), 'utf8'));
		drawings[who][sheet] = Object.keys(json.frames).length;
	}
}

/** a figure standing on one drawing: an act interrupted exactly there */
const standOn = (who, sheet, drawing, t0) => {
	const player = createCastPlayer(who, t0);
	if (sheet === 'idle') return { player, now: t0 + 40 };
	// the act that shows this drawing soonest
	const table = Object.entries(CAST_ACTS[who]).filter(([, act]) => new RegExp(`\\b${LETTER[sheet]}${drawing}:`).test(`${act.lead} ${act.tail}`));
	if (!table.length) return null;
	player.cue([{ act: table[0][0] }], t0);
	for (let k = 0; k < 900; k++) {
		const now = t0 + k * FRAME_MS;
		const view = player.tick(now);
		if (view.sheet === sheet && view.drawing === drawing) return { player, now };
	}
	return null;
};

let runs = 0;
let latest = 0;
let steepest = 0;
for (const who of FIGURES) {
	for (const [sheet, table] of Object.entries(CAST_EXITS[who]))
		for (const key of Object.keys(table)) if (Number(key) >= drawings[who][sheet]) fail(`${who} ${sheet} has no drawing ${key} (EXITS)`);
	for (const sheet of Object.keys(drawings[who])) {
		for (let drawing = 0; drawing < drawings[who][sheet]; drawing++) {
			for (const act of [...Object.keys(CAST_ACTS[who]), 'rest']) {
				for (const quick of [false, true]) {
					for (const wait of act === 'rest' || act === 'watch' ? [undefined] : [undefined, 1400, 700]) {
						const stand = standOn(who, sheet, drawing, 1000 + drawing * 1.7);
						if (!stand) continue;
						const { player, now: t0 } = stand;
						const before = player.tick(t0);
						const earlier = player.inspect().serial;
						const at = wait === undefined ? undefined : t0 + wait;
						player.cue([{ act, at, quick }], t0);
						runs += 1;
						const label = `${who} ${act}${quick ? ' quick' : ''} from ${sheet} ${drawing}${wait ? ` in ${wait} ms` : ''}`;
						// play it at 60 fps and compare what is shown with what was laid out
						let last = before;
						let keyShown;
						let ours = null;
						let looked;
						const counts = [];
						for (let k = 1; k < 420; k++) {
							const now = t0 + k * FRAME_MS + (k % 3) * 0.4;
							const view = player.tick(now);
							const { run, runEnd, keyIndex, serial } = player.inspect();
							if (run !== looked) for (const cel of run) {
								if (cel.drawing >= drawings[who][cel.sheet]) fail(`${label}: ${cel.sheet} has no drawing ${cel.drawing}`);
								if (cel.frames < 2) fail(`${label}: ${cel.sheet} ${cel.drawing} lasts ${cel.frames} frame`);
							}
							looked = run;
							if (serial > earlier && run[0]?.act === act && (ours === null || ours.serial === serial)) {
								ours = { serial, run, begun: ours?.begun ?? now };
								if (now < runEnd) {
									let i = run.length - 1;
									while (i > 0 && run[i].start > now) i--;
									counts[i] = (counts[i] ?? 0) + 1;
									if (i === keyIndex && keyShown === undefined && act !== 'rest') keyShown = now;
								}
							}
							// the body's own movement: the drawing's feet are part of it, so height is what counts
							const step = Math.hypot(view.dx - last.dx, view.height - last.height);
							steepest = Math.max(steepest, step);
							if (step > 12.5) fail(`${label}: the body moves ${step.toFixed(1)} art px in one frame at ${view.sheet} ${view.drawing}`);
							last = view;
						}
						// every cel for exactly its frames (the first may have been begun a frame early, the last is open)
						if (ours) for (let i = 1; i < ours.run.length; i++) {
							if (counts[i] !== undefined && counts[i] !== ours.run[i].frames && i < counts.length - 1)
								fail(`${label}: ${ours.run[i].sheet} ${ours.run[i].drawing} is laid out for ${ours.run[i].frames} frames and shown for ${counts[i]}`);
						}
						if (at !== undefined) {
							if (keyShown === undefined) fail(`${label}: the key was never shown`);
							else {
								const late = keyShown - at;
								if (wait >= 1400) latest = Math.max(latest, Math.abs(late));
								if (wait >= 1400 && Math.abs(late) > FRAME_MS * 0.75) fail(`${label}: the key is ${late.toFixed(1)} ms off its appointment`);
								if (wait === 700 && ['cut', 'jump', 'boast'].includes(act) && late > 190) fail(`${label}: the key is ${late.toFixed(1)} ms late (700 ms given)`);
							}
						}
						if (last.act !== null && act !== 'show' && act !== 'busy') fail(`${label}: still acting after seven seconds (${last.act})`);
					}
				}
			}
		}
	}
	// ── the win: out of the ready pose into the stroke, the leap lands on the amount 2.5 beats later ──
	for (const quick of [false, true]) {
		const beat = quick ? 227.27 : 454.55;
		const player = createCastPlayer(who, 0);
		player.cue([{ act: 'watch' }], 0);
		let now = 0;
		for (let k = 0; k < 120; k++) player.tick((now = k * FRAME_MS));
		const cut = now + player.leadMs('cut', now, quick) + 24;
		const stamp = cut + 2.5 * beat;
		player.cue([{ act: 'cut', at: cut, quick }, { act: 'jump', at: stamp, quick }], now);
		const keys = [];
		const heard = [];
		const cast = [];
		for (let k = 1; k < 260; k++) {
			const t = now + k * FRAME_MS;
			const view = player.tick(t);
			heard.push(...view.sounds);
			cast.push(`${view.sheet[0]}${view.drawing}`);
			const { run, keyIndex } = player.inspect();
			const key = run[keyIndex];
			if (key && view.sheet === key.sheet && view.drawing === key.drawing && !keys.some((item) => item.act === key.act)) keys.push({ act: key.act, t });
		}
		const [first, second] = keys;
		if (!first || Math.abs(first.t - cut) > FRAME_MS) fail(`${who}${quick ? ' quick' : ''}: the stroke is ${first ? (first.t - cut).toFixed(1) : '?'} ms off`);
		if (!second || Math.abs(second.t - stamp) > FRAME_MS) fail(`${who}${quick ? ' quick' : ''}: the landing is ${second ? (second.t - stamp).toFixed(1) : '?'} ms off the amount`);
		const blow = heard.find((sound) => sound.name === (who === 'driver' ? 'cast_swing' : 'cast_staff') && Math.abs(sound.at + (sound.lead ?? 0) * 1000 - cut) < 1);
		if (!blow) fail(`${who}${quick ? ' quick' : ''}: the blow is not scheduled on its beat`);
		// how long each drawing was up, in order
		const holds = [];
		for (const id of cast) holds.at(-1)?.[0] === id ? (holds.at(-1)[1] += 1) : holds.push([id, 1]);
		if (process.argv.includes('--report')) console.log(`${who}${quick ? ' quick' : ''}: ${holds.map(([id, n]) => `${id}:${n}`).join(' ')}`);
	}
	// ── an act on its way to its appointment, cut off for another ──
	for (const first of ['cut', 'jump', 'watch']) for (const second of ['cut', 'boast', 'startle', 'fume', 'rest']) for (const quick of [false, true]) {
		for (let after = 0; after < 84; after += 3) {
			const label = `${who}${quick ? ' quick' : ''}: ${first} cut off after ${after} frames for ${second}`;
			const player = createCastPlayer(who, 0);
			player.cue(first === 'watch' ? [{ act: 'watch', quick }, { act: 'jump', at: 1300, quick }] : [{ act: first, at: 1200, quick }], 0);
			try {
				let now = 0;
				for (let k = 0; k <= after; k++) player.tick((now = k * FRAME_MS));
				const at = second === 'rest' ? undefined : now + 1700;
				const before = player.inspect().serial;
				player.cue([{ act: second, at, quick }], now);
				runs += 1;
				let shown;
				let view;
				for (let k = 1; k < 330; k++) {
					const t = now + k * FRAME_MS;
					view = player.tick(t);
					const { run, keyIndex, serial } = player.inspect();
					const key = run[keyIndex];
					if (shown === undefined && serial > before && key?.act === second && view.sheet === key.sheet && view.drawing === key.drawing && t >= key.start) shown = t;
				}
				if (at !== undefined && (shown === undefined || Math.abs(shown - at) > FRAME_MS)) fail(`${label}: the key is ${shown === undefined ? 'never shown' : `${(shown - at).toFixed(1)} ms off`}`);
				if (view.act !== null) fail(`${label}: still acting after five seconds (${view.act})`);
			} catch (error) {
				fail(`${label}: ${error.message}`);
			}
		}
	}
	if (!CAST_HAND[who]) fail(`${who} has no hand for the lines to leave from`);
}

if (problems.length) {
	console.error(`FAIL: ${problems.length} problem(s) in the cast's acting`);
	for (const line of [...new Set(problems)].slice(0, 40)) console.error(`  - ${line}`);
	process.exit(1);
}
console.log(`OK (${FIGURES[0]}): ${runs} acts played from every drawing; keys within ${latest.toFixed(1)} ms when there is time, body at most ${steepest.toFixed(1)} art px a frame`);
