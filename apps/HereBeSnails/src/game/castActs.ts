import type { AnimationState, TrackEntry } from '../vendor/spine-core-4.3.13/index.js';

/**
 * What the lead does at each cue of the show (`cast()` in stateGame.svelte.ts). The clips are the rigs' own; every one-shot
 * ends on the rest pose, except `win_big`, which goes on into its loop. The knight is there in the main game, the scribe in
 * both features; a clip one of them does not have falls back to the nearest one both have.
 */
export type CastWho = 'knight' | 'scribe';
export type CastCue =
	| 'idle'
	/** the board is off: the figure coils, and uncoils at `settle` */
	| 'ready'
	| 'settle'
	/** a group is thrown at its beast (`hitIn` seconds from now it leaves the hand): the knight's arm over and under in turn */
	| 'throw'
	/** a beast has fallen */
	| 'fallen'
	/** the quill comes down; the multiplier is stamped; a page is gilded */
	| 'strike'
	| 'stamp'
	| 'gild'
	/** the quill looked in and went away again */
	| 'dud'
	| 'scared'
	| 'trigger'
	| 'winBig'
	/** on a full-screen moment: up again; done */
	| 'cheer'
	| 'cheerEnd';

/** when the thrown thing leaves the hand, in the clips `throw`, `toss` and `flick`; the knight's two say so themselves */
export const THROW_AT = 0.24;
export const THROWN = 'throw_off';
/** what the knight holds until then: the bone it hangs on, and its size in units of the rig */
export const HELD = { bone: 'prop', size: 250 } as const;
/** seconds without a cue before the figure finds something to do by itself */
const FIDGET = [8, 14] as const;

/**
 * Every clip but the loops begins with the arms as they hang. One that comes while they are up skips that beginning, up to
 * this many seconds of it: it goes on from the pose there is, and the arms never drop for a frame in between.
 */
const SKIP = 0.2;
/**
 * ... two of them further in than they have to: on its way up the quill points at the board, and the arm in a fright at the
 * page's edge, while the body still leans that way
 */
const UP_AT: Partial<Record<string, number>> = { stamp: 0.15, scared: 0.08 };
const ARM = /^(arm_|fore_|hand_|fist$)/;
/** the big win goes up a title while the arms are up already: off the ground again with them, from here in `win_big` */
export const HOP_AT: Record<CastWho, number> = { knight: 0.32, scribe: 0.37 };

const once = (name: string) => [name, 'idle'];
const clipsFor = (cue: CastCue, now: string | null, who: CastWho): string[] | null => {
	const coiled = now === 'ready_in' || now === 'ready';
	const scribe = who === 'scribe';
	switch (cue) {
		case 'ready':
			return coiled ? null : ['ready_in', 'ready'];
		case 'throw':
			return once(scribe ? 'flick' : 'throw');
		case 'fallen':
			return once(scribe ? 'slash' : 'cheer_ko');
		// the big quill does the crossing out: the scribe only knocks her own up against the plate over her head
		case 'strike':
			return once(scribe ? 'stamp' : 'cheer_ko');
		case 'stamp':
			return once(scribe ? 'stamp' : 'cheer_ko');
		case 'gild':
			return once(scribe ? 'gild' : 'cheer_ko');
		case 'dud':
			return once('dud');
		case 'scared':
			return once(scribe ? 'dud' : 'scared');
		case 'winBig':
			return now === 'win_big' || now === 'win_big_loop' ? null : ['win_big', 'win_big_loop'];
		case 'cheer':
			return ['win_big', 'win_big_loop'];
		case 'cheerEnd':
			return once('win_big_end');
		case 'trigger':
			return once('feature_start');
		case 'settle':
			if (coiled) return once('ready_up');
			return now === 'win_big' || now === 'win_big_loop' ? once('win_big_end') : null;
		default:
			return null;
	}
};

export const createActs = (state: AnimationState, who: CastWho) => {
	const now = () => state.getTrack(0)?.animation?.name ?? null;
	const { slots } = state.data.skeletonData;
	type Lines = { slotIndex: number; frames: ArrayLike<number>; attachmentNames: (string | null)[] }[];
	const armsOf = (name: string) => (state.data.skeletonData.findAnimation(name)?.timelines ?? []).filter((line) => 'attachmentNames' in line && ARM.test(slots[(line as unknown as Lines[number]).slotIndex].name)) as unknown as Lines;
	/** which arms a clip draws at that time */
	const armsAt = (name: string, time: number) =>
		armsOf(name)
			.map(({ slotIndex, frames, attachmentNames }) => `${slotIndex}:${attachmentNames.findLast((_, i) => frames[i] <= time + 1e-3) ?? ''}`)
			.sort()
			.join();
	/** where a clip that comes now begins */
	const beginOf = (name: string) => {
		const entry = state.getTrack(0);
		const hang = armsAt(name, 0);
		if (!entry?.animation || armsAt(entry.animation.name, entry.getAnimationTime()) === hang) return 0;
		const keys = armsOf(name).flatMap(({ frames }) => Array.from(frames)).filter((time) => time <= SKIP);
		return UP_AT[name] ?? keys.sort((a, b) => a - b).find((time) => armsAt(name, time) !== hang) ?? 0;
	};
	/** the first thing a clip says: the moment it is timed by */
	const saysAt = (name: string) => {
		const line = state.data.skeletonData.findAnimation(name)?.timelines.find((one) => 'events' in one) as { frames: ArrayLike<number> } | undefined;
		return line?.frames[0] ?? 0;
	};
	let clock = 0;
	let waiting: { at: number; thing: string | null } | null = null;
	let fidgetAt: number = FIDGET[0];
	let turns = 0;
	let throws = 0;
	let held: string | null = null;
	/** a clip that runs at a pace of its own up to a moment of it, and the pace it goes on at: a swing until the thing has left
	 *  the hand; one that has skipped its beginning, so that its blow falls when it always does */
	let timed: { entry: TrackEntry; until: number; pace: number } | null = null;

	/** the last clip goes round if it is one that does */
	const play = (names: string[], pace: number, from = beginOf(names[0])) => {
		timed = null;
		names.forEach((name, i) => {
			const loops = name === 'idle' || name === 'ready' || name === 'win_big_loop';
			const entry = i ? state.addAnimation(0, name, loops, 0) : state.setAnimation(0, name, loops);
			entry.timeScale = loops ? 1 : pace;
			if (i || !from) return;
			entry.trackTime = from;
			const until = saysAt(name);
			if (from >= until || from === HOP_AT[who]) return;
			entry.timeScale = (pace * (until - from)) / until;
			timed = { entry, until, pace };
		});
		fidgetAt = clock + FIDGET[0] + ((turns++ * 7) % 5) * ((FIDGET[1] - FIDGET[0]) / 4);
	};
	/** it leaves the hand `hitIn` seconds from now, at the clip's own speed or faster */
	const swing = (hitIn: number, pace: number, thing: string | null) => {
		play(who === 'knight' && throws++ % 2 ? once('toss') : (clipsFor('throw', null, who) as string[]), pace);
		held = who === 'knight' ? thing : null;
		const entry = state.getTrack(0);
		if (!entry) return;
		entry.timeScale = hitIn > 0 ? (THROW_AT - entry.trackTime) / hitIn : pace;
		timed = { entry, until: THROW_AT, pace: Math.max(1, Math.min(entry.timeScale, pace)) };
	};

	return {
		now,
		/** seconds into the clip */
		time: () => state.getTrack(0)?.trackTime ?? 0,
		/** what is in its hand */
		held: () => held,
		/** the clip has reached one of its events */
		heard: (event: string) => {
			if (event === THROWN) held = null;
		},
		cue: (cue: CastCue, { hitIn = THROW_AT, pace = 1, thing = null }: { hitIn?: number; pace?: number; thing?: string | null } = {}) => {
			waiting = null;
			if (cue === 'throw') {
				if (hitIn > THROW_AT + 0.02) waiting = { at: clock + hitIn - THROW_AT, thing };
				else swing(hitIn, pace, thing);
				return;
			}
			const names = clipsFor(cue, now(), who);
			if (!names) return;
			held = null;
			const up = cue === 'cheer' && ['win_big', 'win_big_loop'].includes(now() ?? '');
			play(names, pace, up ? HOP_AT[who] : undefined);
		},
		tick: (seconds: number) => {
			clock += seconds;
			if (timed && timed.entry.trackTime >= timed.until) {
				timed.entry.timeScale = timed.pace;
				timed = null;
			}
			if (waiting && clock >= waiting.at) {
				const { thing } = waiting;
				waiting = null;
				swing(THROW_AT, 1, thing);
			}
			if (now() !== 'idle') fidgetAt = Math.max(fidgetAt, clock + FIDGET[0]);
			else if (clock >= fidgetAt) play(once('idle_fidget'), 1);
		},
	};
};
