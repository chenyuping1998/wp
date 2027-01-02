// THE SYMBOLS PLAY WITH THE BAND (2026-11-06).
//
// The H1–H4 instruments (and the W / S leaps) were authored on their own
// ~107 bpm grid — hits 280 ms apart, JAZZ_HITS in meshWin/phrase.ts — and each
// win played a whole pre-mixed phrase file over a 154 bpm bed. Now the act is
// re-timed onto the band's swung grid: the authored hits are kept as the
// act's keyframes, and a continuous-speed time warp moves each one onto a
// beat position of the running music (JAZZ_BEATS below). The notes the
// instrument plays are scheduled on the SAME context times and pitched to
// the chord the band is on at that moment, so the sax honks a chord tone on
// the beat and the bass walks the bar it is in.
//
// One copy per symbol is heard per win presentation (claimPhrase): the first
// cell to start its act; the others play visibly, in time, in silence.
//
// Turbo, or no music running: the act keeps its authored timing (at the bet
// speed), and the notes go at the authored hits.

import { JAZZ_HITS } from './meshWin/phrase';
import { motionSegments, sampleMotion } from './motionCurve';
import {
	beatAtOrAfter,
	chordAt,
	chordRootRate,
	chordToneRate,
	ctxNow,
	heardPerf,
	musicBpm,
	musicLive,
	musicSwing,
} from './musicClock';

/** Where each authored hit sits in the band's time, in beats from the first. */
export const jazzBeats = (symbol: string, sw: number): number[] | null => {
	switch (symbol) {
		case 'H1': return [0, 1]; // two honks a beat apart
		case 'H2': return [0, sw, 1, 1 + sw]; // the bass walks swung eighths
		case 'H3': return [0, 1 / 3, 2 / 3, 1, 4 / 3, 4 / 3 + 0.1]; // triplets, ending on a flam
		case 'H4': return [0, sw, 1, 1 + sw]; // strum, down-up, down-up
		case 'W': return [0, sw]; // the two swing beats in the air
		case 'S': return [0, 1];
		default: return null;
	}
};

export type JazzNote = {
	name: 'inst_sax' | 'inst_bass' | 'inst_snare' | 'inst_banjo_maj6' | 'inst_banjo_dom7' | 'inst_banjo_min7';
	rate: number;
	gain: number;
	/** context time on the band's clock, when there is one */
	at: number | null;
	/** fallback: ms from now */
	delayMs: number;
};

export type PhrasePlan = {
	/** real ms since the act started → the act's authored ms */
	authored: (realMs: number) => number;
	/** real length of the act */
	totalMs: number;
	notes: JazzNote[];
	/** real ms since the act started at which each hit is heard */
	hits: number[];
	/** the hits stand on the running music's beats (false: the authored timing, at the bet speed) */
	onBand: boolean;
};

// ─── one heard copy per symbol, and one downbeat, per presentation ─────────
let phrasesOpen = false;
const claimed = new Set<string>();
/** context time of the beat every winning symbol comes in on */
let downbeat: number | null = null;
/** performance.now() at which the last act of the presentation is back at rest */
let actsEnd = 0;
/**
 * WinWays, as a presentation starts: audible for the first showing, not for idle replays. `leadMs` is the wake: the
 * reels light one after another, a pick-up, and the whole board comes in TOGETHER on the first beat after it
 * (2026-12-26). Each symbol used to look for a beat of its own from the moment its reel lit, so one win hit on two.
 */
export const openPhrases = (audible: boolean, leadMs?: number) => {
	phrasesOpen = audible;
	claimed.clear();
	actsEnd = 0;
	downbeat = null;
	if (leadMs === undefined || !musicLive()) return;
	const now = ctxNow();
	const hearing = heardPerf(now) - performance.now();
	downbeat = beatAtOrAfter(now + (leadMs - hearing) / 1000);
};
export const claimActEnd = (perf: number) => {
	actsEnd = Math.max(actsEnd, perf);
};
/** ms until every act of this presentation has finished */
export const msToActsEnd = () => Math.max(0, actsEnd - performance.now());
export const claimPhrase = (symbol: string) => {
	if (!phrasesOpen || claimed.has(symbol)) return false;
	claimed.add(symbol);
	return true;
};

const notesFor = (symbol: string, at: (number | null)[], delays: number[]): JazzNote[] => {
	const note = (i: number, name: JazzNote['name'], rate: number, gain: number): JazzNote => ({
		name, rate, gain, at: at[i], delayMs: delays[i],
	});
	return delays.map((_, i) => {
		const when = at[i] ?? undefined;
		switch (symbol) {
			case 'H1': return note(i, 'inst_sax', chordToneRate(i === 0 ? 1 : 3, when), 0.5);
			case 'H2': return note(i, 'inst_bass', chordToneRate(i, when), i === 0 ? 0.7 : 0.58);
			case 'H3': return note(i, 'inst_snare', 1, [0.75, 0.42, 0.5, 0.8, 0.6, 0.45][i] ?? 0.5);
			default: {
				const q = chordAt(when).quality;
				const name = q === 'maj6' ? 'inst_banjo_maj6' : q === 'dom7' ? 'inst_banjo_dom7' : 'inst_banjo_min7';
				return note(i, name, chordRootRate(when), i % 2 ? 0.36 : 0.5);
			}
		}
	});
};

export const INSTRUMENTS = ['H1', 'H2', 'H3', 'H4'];

/**
 * Plan one act. `startedPerf` is the act's performance.now() start, `speed`
 * the bet speed it would otherwise run at.
 */
export const planPhrase = (
	symbol: string, durationMs: number, speed: number, startedPerf: number,
	/** a score of its own (the royals' steps: SwingLetterAct), instead of the symbol's */
	own?: { hits: number[]; beats: (swing: number) => number[] },
): PhrasePlan => {
	const hits = own?.hits ?? JAZZ_HITS[symbol] ?? [];
	const beats = own ? own.beats(musicSwing()) : jazzBeats(symbol, musicSwing());
	const plain = (): PhrasePlan => ({
		authored: (r) => Math.min(durationMs, r * speed),
		totalMs: durationMs / speed,
		hits: hits.map((h) => h / speed),
		onBand: false,
		notes: INSTRUMENTS.includes(symbol)
			? notesFor(symbol, hits.map(() => null), hits.map((h) => Math.max(0, startedPerf + h / speed - performance.now())))
			: [],
	});
	if (!musicLive() || speed > 1.05 || !beats || beats.length !== hits.length || !hits.length) return plain();

	const nowCtx = ctxNow();
	const nowPerf = performance.now();
	const heardOffset = heardPerf(nowCtx) - nowPerf; // ms between scheduling and hearing
	// the board's downbeat (openPhrases); a cell that lights after it comes in on the next one. On its own, a symbol
	// waits no less than 60% of its authored lead-in, then for the beat
	const beat = 60 / musicBpm();
	const shared = downbeat !== null && heardPerf(downbeat) - startedPerf > -60;
	const earliestPerf = startedPerf + 0.6 * hits[0];
	const g0 = shared ? downbeat : beatAtOrAfter(nowCtx + (earliestPerf - nowPerf - heardOffset) / 1000);
	if (g0 === null) return plain();
	const hitsCtx = beats.map((b) => g0 + b * beat);
	const hitsReal = hitsCtx.map((t) => heardPerf(t) - startedPerf);

	// anchors (real ms, authored ms), strictly increasing in both; the last reel may light ON the downbeat, and its act
	// then opens on its first hit
	const anchors: [number, number][] = hitsReal[0] > 40 ? [[0, 0]] : [];
	hits.forEach((h, i) => anchors.push([hitsReal[i], h]));
	const last = anchors[anchors.length - 1];
	anchors.push([last[0] + (durationMs - last[1]), durationMs]);
	const segments = motionSegments(anchors);
	return {
		authored: (r) => sampleMotion(segments, r),
		totalMs: anchors[anchors.length - 1][0],
		hits: hitsReal,
		onBand: true,
		notes: INSTRUMENTS.includes(symbol)
			? notesFor(symbol, hitsCtx, hitsCtx.map((t) => Math.max(0, heardPerf(t) - performance.now())))
			: [],
	};
};

// ─── the room hears the notes: lights and props answer each one ─────────────
/** performance.now() times the room should answer, from a soundJazzNotes event */
export const notesHeardAt = (notes: JazzNote[]) => {
	const now = performance.now();
	return notes.map((n) => now + n.delayMs);
};
/** 0..1: a soft attack and a decaying tail after each heard note */
export const noteEnergy = (now: number, heard: number[], life = 260) => {
	let energy = 0;
	for (const at of heard) {
		const age = (now - at) / life;
		if (age <= 0 || age >= 1) continue;
		energy += Math.min(1, age * 7) * (1 - age) ** 2;
	}
	return Math.min(1, energy);
};
