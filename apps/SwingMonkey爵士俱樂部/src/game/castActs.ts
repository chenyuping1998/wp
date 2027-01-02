/**
 * The bandleader's acts, as scores over his hand drawings (2026-12-26, 「人物動態更流暢自然、關節要做好」).
 *
 * His rig swings each arm as one rod, so everything he does beyond standing there is now played from the twenty drawings
 * of the two December reactions (c2..c11 the cheer, f2..f11 the finale) plus the rig's own rest pose. A score says which
 * drawing he has reached on which beat of the running band; castMoves.json (design/逐格_20261205/export_cast_moves.py)
 * says how the paint travels from one to the next, and components/CastDrawn.svelte plays it at the screen's full rate:
 * wind-up against the move, arrival at full tilt on the beat, past the pose and back.
 */
import { beatAtOrAfter, beatMs, ctxNow, heardPerf, musicSwing } from './musicClock';
import laugh from './laughTiming.json';

/** hit: winds up, lands hard, overshoots. soft: eases both ways. up / down: the two halves of a jump */
export type Travel = 'hit' | 'soft' | 'up' | 'down';
/** he has arrived at `d` at `at` (performance.now()), having left the drawing before it `travel` ms earlier */
export type CastStep = { at: number; d: string; travel: number; kind: Travel };
/** a push from the drawing he holds toward another and back: a laugh's shake, a hat catching a record */
export type CastPulse = { at: number; toward: string; amp: number };
/** end: when he hands back to the rig; null holds the last drawing until something else is played */
export type CastScore = { steps: CastStep[]; pulses: CastPulse[]; end: number | null };

type Line = readonly [beat: number, drawing: string, travel: number, kind: Travel];
/** beats counted from the act's downbeat; `s` is the swung off-beat */
const SCORES: Record<string, (s: number) => Line[]> = {
	// a hand to the brim
	nod: () => [[0, 'f11', 150, 'hit'], [2, 'rest', 260, 'soft']],
	// thumb up, a wink, and again
	jazzGroove: (s) => [[-1 + s, 'c11', 130, 'soft'], [0, 'c9', 150, 'hit'], [1, 'c10', 150, 'hit'], [1 + s, 'c9', 120, 'soft'], [2, 'c10', 150, 'hit'], [3 + s, 'c11', 170, 'soft'], [4 + s, 'rest', 220, 'soft']],
	// two jumps for joy: he lands on the beats
	cheer: (s) => [[-1 + s, 'c2', 170, 'soft'], [0, 'c3', 130, 'hit'],
		[0.36, 'c4', 110, 'up'], [0.9, 'c6', 170, 'up'], [1.6, 'c7', 130, 'down'], [2, 'c3', 130, 'hit'],
		[2.36, 'c4', 110, 'up'], [2.9, 'c6', 170, 'up'], [3.6, 'c7', 130, 'down'], [4, 'c8', 130, 'hit'],
		[5, 'c9', 170, 'hit'], [6, 'c10', 150, 'hit'], [6 + s, 'c9', 120, 'soft'], [7 + s, 'c11', 170, 'soft'], [8.5, 'rest', 220, 'soft']],
	// hat off to one side, to the other, once round, and down on a knee on the third beat
	jazzFinale: (s) => [[-1 + s, 'f2', 170, 'soft'], [0, 'f3', 150, 'hit'], [1, 'f4', 160, 'hit'], [1 + s, 'f5', 120, 'soft'], [2, 'f6', 130, 'down'],
		[3, 'f7', 150, 'hit'], [4, 'f8', 170, 'hit'], [5, 'f7', 150, 'soft'], [6, 'f8', 150, 'hit'], [7, 'f9', 220, 'soft'], [8, 'f10', 200, 'soft'], [9.5, 'f11', 200, 'hit'], [10.5, 'rest', 240, 'soft']],
};
/** the step before the downbeat needs this long after he lets go of the rig */
const FROM_RIG_MS = 120;

const heardBeat = (from: number) => {
	const now = ctxNow();
	const beat = beatAtOrAfter(now + (from - heardPerf(now)) / 1000);
	return beat === null ? from : heardPerf(beat);
};
const onBeats = (lines: Line[], downbeat: number): CastStep[] =>
	lines.map(([beat, d, travel, kind]) => ({ at: downbeat + beat * beatMs(), d, travel, kind }));

export const DRAWN_ACTS = ['nod', 'jazzGroove', 'cheer', 'jazzFinale', 'bow', 'jazzListen', 'listenEnd', 'chestbeat', 'conduct'];

export const castScore = (name: string, start: number, cue?: { catches: number[]; stamp: number | null; done: number }): CastScore => {
	const step = (at: number, d: string, travel: number, kind: Travel): CastStep => ({ at, d, travel, kind });
	if (name === 'conduct' && cue) {
		// THE COLLECTION. Hat to the chest, then held out to the board while the records come in, one dip of it for each;
		// on the last figure he goes down on a knee with both arms up
		const first = Math.max(start + 480, cue.catches[0] ?? start + 600);
		const tada = cue.stamp ?? heardBeat((cue.catches[cue.catches.length - 1] ?? first) + 200);
		const steps = [step(first - 330, 'f2', 170, 'soft'), step(first - 70, 'f3', 170, 'hit'),
			step(Math.max(tada, first + 260), 'f7', 160, 'hit')];
		const up = steps[2].at, rise = Math.max(cue.done, up + 2 * beatMs());
		steps.push(step(up + beatMs(), 'f8', 170, 'soft'), step(rise, 'f9', 240, 'soft'), step(rise + beatMs(), 'f10', 200, 'soft'), step(rise + 2 * beatMs(), 'f11', 200, 'hit'), step(rise + 3 * beatMs(), 'rest', 240, 'soft'));
		return { steps, pulses: cue.catches.map((at) => ({ at, toward: 'f2', amp: 0.26 })), end: rise + 3 * beatMs() + 60 };
	}
	if (name === 'bow') {
		// the curtain falls on it (TransitionAnimation BOW_*): down by 0.6 s, held to the end
		return { steps: [step(start + 330, 'f2', 190, 'hit'), step(start + 720, 'f10', 260, 'soft'), step(start + 3000, 'f11', 240, 'hit'), step(start + 3700, 'rest', 240, 'soft')], pulses: [], end: start + 3760 };
	}
	if (name === 'jazzListen') {
		// the reels tease: both hands to the hat, and a little lower on every beat
		const at = start + 420, pulses = Array.from({ length: 24 }, (_, i) => ({ at: heardBeat(at + 60) + i * beatMs(), toward: 'c3', amp: 0.34 }));
		return { steps: [step(at, 'c2', 260, 'hit')], pulses, end: null };
	}
	if (name === 'listenEnd') return { steps: [step(start + 280, 'rest', 260, 'soft')], pulses: [], end: start + 340 };
	if (name === 'chestbeat') {
		// the laugh: doubled up on the first syllable, shaken by every one (the recording's own times)
		const beats = Array.from({ length: laugh.beats }, (_, i) => start + laugh.startMs + i * laugh.gapMs);
		const last = beats[beats.length - 1];
		return { steps: [step(beats[0] - 130, 'c2', 150, 'soft'), step(beats[0], 'c3', 110, 'hit'), step(last + 520, 'c2', 220, 'soft'), step(last + 860, 'rest', 260, 'soft')],
			pulses: beats.slice(1).map((at) => ({ at, toward: 'c2', amp: 0.8 })), end: last + 920 };
	}
	const lines = (SCORES[name] ?? SCORES.nod)(musicSwing());
	const lead = FROM_RIG_MS + lines[0][2] - Math.min(0, lines[0][0]) * beatMs();
	const downbeat = heardBeat(start + lead);
	const steps = onBeats(lines, downbeat);
	const last = steps[steps.length - 1].at;
	// a pose held for more than a beat keeps the time: a small dip on each beat it stands through
	const pulses: CastPulse[] = [];
	steps.forEach((s, i) => {
		const next = steps[i + 1];
		if (!next || s.d === 'rest') return;
		for (let at = s.at + beatMs(); at < next.at - next.travel - 90; at += beatMs()) pulses.push({ at, toward: next.d, amp: 0.14 });
	});
	return { steps, pulses, end: last + 60 };
};
