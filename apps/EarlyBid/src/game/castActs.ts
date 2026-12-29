import type { AnimationState } from '../vendor/spine-core-4.3.13/index.js';

/**
 * What a figure does at each cue of the show (`cast()` in stateGame.svelte.ts). Clips and what they start and end on are the
 * rig's (new-games/early-bid/art/cast/<who>/motion.mjs): every one-shot ends on the rest pose, except `gaze`, which stays
 * leaning towards seat 1 until the swan has answered, and `win_big`, which goes on into its loop.
 */
export type CastWho = 'auctioneer' | 'swan';
export type CastCue =
	| 'idle'
	/** the reels are off: the figure coils, and uncoils at `settle` */
	| 'ready'
	/** a paddle goes up; a line pays; the sale counts */
	| 'paddle'
	| 'winSmall'
	/** all eyes on one paddle, held until the next cue */
	| 'gaze'
	/** ... and it was nothing */
	| 'dud'
	/** GOING...: the paddle goes up as high as it will and stays there, whatever else happens, until the gavel */
	| 'going'
	/** the gavel goes up (`hitIn` seconds from now it comes down) */
	| 'gavel'
	/** it is down: the word SOLD is on the screen */
	| 'struck'
	| 'winBig'
	| 'trigger'
	| 'settle'
	/** on a full-screen moment only (components/Host.svelte): the wings go up, and up again; the blow, then the wings; done */
	| 'cheer'
	| 'cheerStrike'
	| 'cheerEnd';

/** the moment of the blow in gavel_slam / sold (event gavel_hit) */
export const STRIKE_AT = 0.46;
/** ... and where in it the arm is all the way up: a figure that holds its paddle up strikes from there */
const STRIKE_UP = 0.32;
/** seconds without a cue before the figure finds something to do by itself */
const FIDGET = [8, 14] as const;

const once = (name: string) => [name, 'idle'];
const clipsFor = (cue: CastCue, now: string | null, strike: string): string[] | null => {
	const coiled = now === 'ready_in' || now === 'ready';
	if ((now === 'bid_up' || now === 'bid_hold') && !['idle', 'winBig', 'cheer', 'cheerStrike', 'cheerEnd', 'trigger', 'dud'].includes(cue)) return null;
	switch (cue) {
		case 'ready':
			return coiled ? null : ['ready_in', 'ready'];
		case 'going':
			// only she has a paddle to hold up; the auctioneer leans in
			return strike === 'sold' ? ['bid_up', 'bid_hold'] : coiled ? null : ['ready_in', 'ready'];
		case 'paddle':
		case 'winSmall':
			return once('react_small');
		case 'gaze':
			return now === 'gaze' ? null : ['gaze'];
		case 'dud':
			return once('gaze_dud');
		case 'gavel':
		case 'struck':
			return once(strike);
		case 'winBig':
			return now === 'win_big' || now === 'win_big_loop' ? null : ['win_big', 'win_big_loop'];
		case 'cheer':
			return ['win_big', 'win_big_loop'];
		case 'cheerStrike':
			return [strike, 'win_big_loop'];
		case 'cheerEnd':
			return once('win_big_end');
		case 'trigger':
			return once('feature_start');
		case 'settle':
			if (coiled) return once('ready_up');
			if (now === 'win_big' || now === 'win_big_loop') return once('win_big_end');
			// from the lean it straightens up; anything else finishes by itself
			return now === 'gaze' ? once('settle') : null;
		default:
			return null;
	}
};

export const createActs = (state: AnimationState, who: CastWho) => {
	const strike = who === 'auctioneer' ? 'gavel_slam' : 'sold';
	const now = () => state.getTrack(0)?.animation?.name ?? null;
	let clock = 0;
	let waiting: { at: number; hitIn: number } | null = null;
	let fidgetAt: number = FIDGET[0];
	let turns = 0;

	/** the last clip goes round if it is one that does; `gaze` holds its last frame */
	const play = (names: string[], pace: number) => {
		names.forEach((name, i) => {
			const loops = name === 'idle' || name === 'ready' || name === 'win_big_loop' || name === 'bid_hold';
			const entry = i ? state.addAnimation(0, name, loops, 0) : state.setAnimation(0, name, loops);
			entry.timeScale = loops ? 1 : pace;
		});
		fidgetAt = clock + FIDGET[0] + ((turns++ * 7) % 5) * ((FIDGET[1] - FIDGET[0]) / 4);
	};
	/** how much of the strike there is before the blow: all of it, or only the way down for a paddle that is up already */
	const lead = () => (now() === 'bid_up' || now() === 'bid_hold' ? STRIKE_AT - STRIKE_UP : STRIKE_AT);
	/** the blow falls `hitIn` seconds from now, at the clip's own speed or faster */
	const swing = (hitIn: number, pace: number) => {
		const from = lead();
		play(once(strike), pace);
		const entry = state.getTrack(0);
		if (!entry) return;
		entry.trackTime = hitIn > 0 ? STRIKE_AT - from : STRIKE_AT;
		entry.timeScale = hitIn > 0 ? from / hitIn : pace;
	};

	return {
		now,
		/** seconds into the clip */
		time: () => state.getTrack(0)?.trackTime ?? 0,
		cue: (cue: CastCue, { hitIn = STRIKE_AT, pace = 1 }: { hitIn?: number; pace?: number } = {}) => {
			if (cue === 'struck') {
				// The card and the figure strike together. Skipped ahead, or no swing under way: it lands now.
				const entry = state.getTrack(0);
				if (now() !== strike) swing(0, pace);
				else if (entry && entry.trackTime < STRIKE_AT) entry.trackTime = STRIKE_AT;
				const struck = state.getTrack(0);
				if (struck) struck.timeScale = pace;
				waiting = null;
				return;
			}
			waiting = null;
			if (cue === 'gavel') {
				if (hitIn > lead() + 0.02) waiting = { at: clock + hitIn - lead(), hitIn: lead() };
				else swing(hitIn, pace);
				return;
			}
			const names = clipsFor(cue, now(), strike);
			if (names) play(names, pace);
		},
		tick: (seconds: number) => {
			clock += seconds;
			if (waiting && clock >= waiting.at) {
				const { hitIn } = waiting;
				waiting = null;
				swing(hitIn, 1);
			}
			if (now() !== 'idle') fidgetAt = Math.max(fidgetAt, clock + FIDGET[0]);
			else if (clock >= fidgetAt) play(once('idle_fidget'), 1);
		},
	};
};
