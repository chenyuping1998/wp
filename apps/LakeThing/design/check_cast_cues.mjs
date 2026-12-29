#!/usr/bin/env node
/**
 * Two things a lead once did between two cues, played by the game's own player (castSpine43.ts, castActs.ts), 60 frames a second, at the three speeds of the show:
 *
 *   a leap     two cues in the same frame, as when the page of a big win goes and the next spin begins (`settle`, `ready`): from one frame to the next it moves no
 *              further than when the second one comes a frame later
 *   a twitch   the sixth section comes with the wrench, and he steps back from all six: the wrench that has just come up stays up to be seen
 *
 *   node design/check_cast_cues.mjs [--prove]     part of check:design; --prove: both as they were
 */
import { readFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import path from 'node:path';

registerHooks({
	resolve: (specifier, context, next) => {
		try {
			return next(specifier, context);
		} catch (error) {
			if (!specifier.startsWith('.')) throw error;
			return next(`${specifier}.ts`, context);
		}
	},
});
const ROOT = path.resolve(import.meta.dirname, '..');
const { RigFigure, readRig } = await import(path.join(ROOT, 'src/game/castSpine43.ts'));
const { CLIPS, createActs, KEEPS_UP } = await import(path.join(ROOT, 'src/game/castActs.ts'));
const { Rectangle, Texture, TextureSource } = await import('pixi.js');
const blank = new Texture({ source: new TextureSource({ width: 16, height: 16 }), frame: new Rectangle(0, 0, 16, 16) });

const STEP = 1 / 60;
const PACES = [1, 1.2, 1.5];
/** px of a lead on the page of a big win at 1440 x 900; seconds the wrench is up at least, at the show's own speed */
const TALL = 605;
/** what it may move further in a frame than with the cues apart: the mask slides down 30 px a frame at the fastest speed, and a frame sooner or later is worth 10 of them. The leap was 40 to 70 */
const MORE = 12;
const SEEN = 0.4;
const rigs = Object.fromEntries(['host', 'neighbour'].map((who) => {
	const file = JSON.parse(readFileSync(path.join(ROOT, `static/assets/castSpine43/${who}/cast.json`), 'utf8'));
	return [who, { data: readRig(file), px: TALL / file.height }];
}));

/** every frame of a figure that is told `cues` ([frame, cue]): what is drawn in each slot, and where */
const play = (who, cues, frames, pace) => {
	const figure = new RigFigure(rigs[who].data, () => blank);
	const acts = createActs(figure.state, who);
	const seen = [];
	for (let n = 0, next = 0; n < frames; n++) {
		while (cues[next]?.[0] === n) acts.cue(cues[next++][1], pace);
		acts.tick(STEP);
		figure.update(STEP);
		seen.push(new Map(figure.drawn().map(({ slot, name, positions }) => [slot, { name, x: positions[0], y: positions[1] }])));
	}
	return seen;
};
/** the furthest that a drawing goes in one frame, from frame `from` on, px; a drawing that takes the place of another one is not counted */
const furthest = (who, seen, from) => {
	let far = { px: 0, slot: '', at: 0 };
	for (let n = from; n < seen.length; n++) for (const [slot, { name, x, y }] of seen[n]) {
		const was = seen[n - 1].get(slot);
		const px = was?.name === name ? Math.hypot(x - was.x, y - was.y) * rigs[who].px : 0;
		if (px > far.px) far = { px, slot, at: n - from };
	}
	return far;
};

const check = () => {
	const problems = [];
	const cues = Object.keys(CLIPS);
	const AT = 90;
	let pairs = 0;
	// what it was doing: at rest, waiting, and on the page of a big win
	for (const who of ['host', 'neighbour']) for (const before of [[], [[10, 'lean']], [[4, 'winBig'], [6, 'cheer']]]) for (const pace of PACES) for (const one of cues) for (const two of cues) {
		if (one === two) continue;
		const [together, apart] = [0, 1].map((late) => furthest(who, play(who, [...before, [AT, one], [AT + late, two]], AT + 14, pace), AT));
		pairs++;
		if (together.px > apart.px + MORE) problems.push(`${who}, ${before.at(-1)?.[1] ?? 'at rest'}, told ${one} and ${two} in the same frame, at ${pace} times the speed: ${together.slot} leaps ${together.px.toFixed(0)} px, ${together.at} frames later (${apart.px.toFixed(0)} px when the second one comes a frame later)`);
	}
	const up = [];
	for (const pace of PACES) {
		// the times are the show's: the step back comes 17 frames after the wrench began to go up
		const seen = play('host', [[6, 'join'], [6 + Math.round(17 / pace), 'stepBack'], [6 + Math.round(44 / pace), 'nod']], 130, pace).map((slots) => slots.get('arm_far').name);
		const held = 'arm_far_half';
		const frames = seen.filter((name) => name === held).length;
		up.push(frames);
		if (frames * STEP * pace < SEEN) problems.push(`the wrench is up for ${frames} frames before the step back takes it down, at ${pace} times the speed`);
		if (seen.lastIndexOf(held) - seen.indexOf(held) + 1 !== frames) problems.push(`the wrench comes down and goes up again, at ${pace} times the speed`);
		if (seen.at(-1) !== seen[0]) problems.push(`the wrench never comes down again, at ${pace} times the speed`);
	}
	return { problems, pairs, up };
};

if (process.argv.includes('--prove')) {
	const { alone } = RigFigure.prototype;
	const kept = { ...KEEPS_UP };
	const CASES = [
		['the player mixes three clips in a row', () => (RigFigure.prototype.alone = () => {}), /neighbour, .*told settle and ready in the same frame.* leaps/],
		['the step back takes the wrench down at once', () => Object.keys(KEEPS_UP).forEach((cue) => delete KEEPS_UP[cue]), /the wrench is up for \d+ frames/],
	];
	let missed = 0;
	for (const [what, wrong, says] of CASES) {
		wrong();
		const found = check().problems.find((text) => says.test(text));
		RigFigure.prototype.alone = alone;
		Object.assign(KEEPS_UP, kept);
		if (!found) missed++;
		console.log(`${found ? 'noticed' : 'MISSED '}  ${what}${found ? `: ${found}` : ''}`);
	}
	process.exit(missed ? 1 : 0);
}
const { problems, pairs, up } = check();
if (problems.length) {
	console.error(`check_cast_cues: ${problems.length} problem(s)\n  ${problems.slice(0, 40).join('\n  ')}`);
	process.exit(1);
}
console.log(`check_cast_cues: ${pairs} times two cues in one frame, nothing leaps; the wrench is up for ${up.join(', ')} frames before he puts it down. OK`);
