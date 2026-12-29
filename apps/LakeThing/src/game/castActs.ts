import type { AnimationState } from '../vendor/spine-core-4.3.13/index.js';

/**
 * What the lead does at each cue of the show (`cast()` in stateGame.svelte.ts). `host` puts the thing together and is there in the
 * main game, `neighbour` from downstairs has the part that was missing and is there in both features. Every one-shot ends on the rest pose, except
 * `win_big`, which goes on into its loop, and `lean`, which goes on holding its breath until it is known what has come.
 */
export type CastWho = 'host' | 'neighbour';
export type CastCue =
	| 'idle'
	/** the board is off / it has come to rest */
	| 'ready'
	| 'settle'
	/** something is waited for: looks up, and holds. The same whether something comes or not */
	| 'lean'
	/** ... one more scatter has landed, and everybody sees it: a start, and on with the wait. Heard only while he waits */
	| 'spot'
	/** ... a part came, it is a cabinet; ... nothing came */
	| 'join'
	| 'miss'
	/** a stool has paid, a dowel is home: one short nod */
	| 'nod'
	/** all six are up: a step back, to see it whole */
	| 'stepBack'
	/** a win that has no banner */
	| 'cheerS'
	/** a bag of screws bursts over the board */
	| 'jam'
	/** TALLER THAN THE DOOR: the cabinet has grown */
	| 'measure'
	| 'trigger'
	| 'dud'
	| 'winBig'
	/** on a full-screen moment: up again; done */
	| 'cheer'
	| 'cheerEnd';

/** seconds without a cue before the figure finds something to do by itself */
const FIDGET = [8, 14] as const;
const LOOPS = ['idle', 'ready', 'win_big_loop', 'lean_hold', 'doze'];
/** the clips a rig brings, by cue. One that is missing is passed over: the figure keeps breathing */
export const CLIPS: Record<CastCue, string[]> = {
	idle: ['idle'],
	ready: ['ready_in', 'ready'],
	settle: ['ready_up', 'idle'],
	lean: ['lean', 'lean_hold'],
	spot: ['lean_see', 'lean_hold'],
	join: ['gasp', 'idle'],
	miss: ['miss', 'idle'],
	nod: ['nod', 'idle'],
	stepBack: ['step_back', 'idle'],
	cheerS: ['cheer_s', 'idle'],
	jam: ['jam', 'idle'],
	measure: ['measure', 'idle'],
	trigger: ['feature_start', 'idle'],
	dud: ['dud', 'idle'],
	winBig: ['win_big', 'win_big_loop'],
	cheer: ['win_big', 'win_big_loop'],
	cheerEnd: ['win_big_end', 'idle'],
};

/**
 * Every clip but the loops begins with the arms as they hang. One that raises them itself and comes while they are up skips that beginning, up to
 * this many seconds of it: it goes on from the very drawing there is, and the arms never drop for a frame in between.
 */
const SKIP = 0.27;
/**
 * The drawings of a raise take a frame each, and change half-way between two frames. A clip that is come into at one of them begins half a frame
 * past its change: right on it, a frame a hair short would hold one drawing for two and leave out the next.
 */
const MIDWAY = 1 / 120;
/**
 * One that does not raise them: the arm comes down over it, from the drawing there is and through all those on the way. A clip with nothing
 * in it but that arm, on a track of its own; a rig that has none cuts.
 */
export const DROP = 'arm_drop';
const ARM = /^(arm_|fore_|hand_|fist$)/;
/** the big win goes up a title while the arms are up already: off the ground again with them, from here in `win_big` */
export const HOP_AT: Record<CastWho, number> = { host: 0.32, neighbour: 0.45 };
/**
 * `win_big_end` begins with his wrench up and her mask over her eyes. A big win that is over before that, this far into `win_big`, has no end of
 * its own: the figure goes straight back to rest, or her mask would come down after it was all over, only to be pushed up again.
 */
export const RAISED_AT: Record<CastWho, number> = { host: 0.2, neighbour: 0.45 };

/**
 * In a feature on an upright page the neighbour nods as her board comes down on the rail, and the first spin begins right after it: she is told
 * `ready` while she still nods. That waits until the nod is done, this many seconds at the most. The round does not wait.
 */
export const NOD_FIRST = 0.35;

/**
 * What has to be seen before a nod: a nod that comes earlier waits until the clip is this far, seconds into it. He steps back from the six and in
 * again: on their way his feet would slide home. And nothing has come where all were looking: the stools beside the gap pay in the same moment.
 */
export const BEFORE_NOD: Record<string, number> = { step_back: 0.6, miss: 0.5 };

/**
 * The sixth section often comes with the wrench: it goes up for the part that was missing, and in the same breath he steps back from all six. The wrench
 * is let come up first, and stays up for as long as it would have; it is put down out there. Taken down at once it was up for two frames, a twitch.
 */
export const KEEPS_UP: Partial<Record<CastCue, string>> = { stepBack: 'gasp' };

/** `rests`: what the figure does when nothing is asked of it, now */
export const createActs = (state: AnimationState, who: CastWho, rests: () => 'idle' | 'doze' = () => 'idle') => {
	const now = () => state.getTrack(0)?.animation?.name ?? null;
	const { slots } = state.data.skeletonData;
	const has = (name: string) => !!state.data.skeletonData.findAnimation(name);
	type Lines = { slotIndex: number; frames: ArrayLike<number>; attachmentNames: (string | null)[] }[];
	const armsOf = (name: string) => (state.data.skeletonData.findAnimation(name)?.timelines ?? []).filter((line) => 'attachmentNames' in line && ARM.test(slots[(line as unknown as Lines[number]).slotIndex].name)) as unknown as Lines;
	type Arms = Map<number, string>;
	/** which arms a clip draws at that time: slot -> drawing */
	const armsAt = (name: string, time: number): Arms => new Map(armsOf(name).map(({ slotIndex, frames, attachmentNames }) => [slotIndex, attachmentNames.findLast((_, i) => frames[i] <= time + 1e-3) ?? '']));
	const alike = (a: Arms, b: Arms) => [...a].every(([slot, drawing]) => b.get(slot) === drawing);
	/** ... and which are on show now */
	const armsNow = (): Arms => new Map([0, 1].flatMap((track) => {
		const entry = state.getTrack(track);
		return entry?.animation ? [...armsAt(entry.animation.name, entry.getAnimationTime())] : [];
	}));
	/** where a clip that comes now begins */
	const beginOf = (name: string, held: Arms) => {
		const hang = armsAt(name, 0);
		if (!held.size || alike(hang, held)) return 0;
		const keys = armsOf(name).flatMap(({ frames }) => Array.from(frames)).filter((time) => time <= SKIP).sort((a, b) => a - b);
		const key = keys.find((time) => alike(armsAt(name, time), held)) ?? keys.findLast((time) => !alike(armsAt(name, time), hang));
		return key === undefined ? 0 : key + MIDWAY;
	};
	/** seconds of a clip its arm is up for: from the first frame it is all the way up, until it begins to come down */
	const upIn = (name: string) => {
		const [line] = armsOf(name);
		const { frames } = line;
		// the drawings on the way take a frame each: it is the one that stays
		const lasts = Array.from(frames, (time, i) => (i && i + 1 < frames.length ? frames[i + 1] - time : 0));
		const at = lasts.indexOf(Math.max(...lasts));
		return { from: frames[at], to: frames[at + 1] };
	};
	/** the arm that is kept up while the rest of him does something else: seconds left, and how fast it comes down then */
	let keeps: { left: number; pace: number } | null = null;
	const letDown = () => {
		const drop = state.getTrack(1);
		if (keeps && drop) drop.timeScale = keeps.pace;
		keeps = null;
	};
	/** a cue that waits for the arm to be up, seconds into the clip that raises it */
	let later: { cue: CastCue; pace: number; at: number } | null = null;
	/** `begins`: the arms the new clip has from the start; `stays`: seconds the arm is kept up before it comes down */
	const comeDown = (held: Arms, begins: Arms, pace: number, stays = 0) => {
		if (!has(DROP)) return;
		const [line] = armsOf(DROP);
		const { slotIndex, frames, attachmentNames } = line;
		const hangs = attachmentNames.at(-1);
		if (begins.get(slotIndex) !== hangs) state.clearTrack(1);
		else if (!state.getTrack(1) && held.has(slotIndex) && held.get(slotIndex) !== hangs) {
			// one that is not among these begins with the highest of them
			const from = Math.max(0, attachmentNames.indexOf(held.get(slotIndex)!));
			const drop = state.setAnimation(1, DROP, false);
			drop.trackTime = frames[from] + MIDWAY;
			drop.trackEnd = drop.animation!.duration;
			drop.timeScale = stays > 0 ? 0 : pace;
			keeps = stays > 0 ? { left: stays / pace, pace } : null;
		}
	};
	let clock = 0;
	let fidgetAt: number = FIDGET[0];
	let turns = 0;
	/** `from`: seconds of the first clip that are left out */
	const brought = (wanted: string[]) => wanted.map((name) => (name === 'idle' && has(rests()) ? rests() : name)).filter(has);
	/** once `entry` is so far into its clip, seconds; 0: when it is through */
	const after = (entry: NonNullable<ReturnType<typeof state.getTrack>>, at: number, wanted: string[], pace: number) => {
		state.clearNext(entry);
		brought(wanted).forEach((name, i) => {
			const loops = LOOPS.includes(name);
			state.addAnimation(0, name, loops, i ? 0 : at).timeScale = loops ? 1 : pace;
		});
	};
	const play = (wanted: string[], pace: number, from?: number, stays = 0) => {
		const names = brought(wanted);
		if (!names.length) return;
		const held = armsNow();
		const start = from ?? beginOf(names[0], held);
		letDown();
		comeDown(held, armsAt(names[0], start), pace, stays);
		names.forEach((name, i) => {
			const loops = LOOPS.includes(name);
			const entry = i ? state.addAnimation(0, name, loops, 0) : state.setAnimation(0, name, loops);
			entry.timeScale = loops ? 1 : pace;
			if (!i && start) entry.trackTime = start;
		});
		fidgetAt = clock + FIDGET[0] + ((turns++ * 7) % 5) * ((FIDGET[1] - FIDGET[0]) / 4);
	};
	const acts = {
		now,
		/** seconds into the clip */
		time: () => state.getTrack(0)?.trackTime ?? 0,
		cue: (cue: CastCue, pace = 1) => {
			const doing = now() ?? '';
			const entry = state.getTrack(0);
			later = null;
			const up = doing === 'win_big' || doing === 'win_big_loop';
			const coiled = doing === 'ready_in' || doing === 'ready';
			const waits = doing === 'lean' || doing === 'lean_hold' || doing === 'lean_see';
			if (cue === 'lean' && waits) return;
			if (cue === 'spot' && !(waits && has(CLIPS.spot[0]))) return;
			if (cue === 'ready' && coiled) return;
			if (entry && doing === 'nod' && cue === 'ready' && has(CLIPS.ready[0])) return after(entry, Math.min(entry.animation!.duration, entry.trackTime + NOD_FIRST * entry.timeScale), CLIPS.ready, pace);
			if (entry && BEFORE_NOD[doing] && cue === 'nod' && has(CLIPS.nod[0])) return after(entry, Math.max(BEFORE_NOD[doing], entry.trackTime), CLIPS.nod, pace);
			if (entry && doing && KEEPS_UP[cue] === doing && has(CLIPS[cue][0]) && has(DROP)) {
				const { from, to } = upIn(doing);
				if (entry.trackTime < from + MIDWAY) return void (later = { cue, pace, at: from + MIDWAY });
				if (entry.trackTime < to) return play(CLIPS[cue], pace, undefined, to - entry.trackTime);
			}
			// a count that is done in no time: the jump is seen through, and its end comes after it
			if (entry && doing === 'win_big' && cue === 'cheerEnd') return after(entry, 0, CLIPS.cheerEnd, pace);
			if (cue === 'settle' && !coiled) {
				if (up) play(doing === 'win_big' && entry!.trackTime < RAISED_AT[who] - 1e-3 ? CLIPS.idle : CLIPS.cheerEnd, pace);
				// it was waited for, and there is nothing more to wait for
				else if (doing === 'lean' || doing === 'lean_hold') play(CLIPS.idle, pace);
				else if (entry && (doing === 'nod' || doing === 'lean_see')) after(entry, 0, CLIPS.idle, pace);
				return;
			}
			if (cue === 'winBig' && up) return;
			// not off the ground yet for the title before this one: he is on his way up, and has nothing to come down from
			if ((cue === 'cheer' && doing === 'win_big' && entry!.trackTime < HOP_AT[who]) || (cue === 'cheerEnd' && !up)) return;
			// the arms are up already: off the ground with them, not down first
			play(CLIPS[cue], pace, cue === 'cheer' && up ? HOP_AT[who] : undefined);
		},
		tick: (seconds: number) => {
			clock += seconds;
			if (later && (state.getTrack(0)?.trackTime ?? 0) >= later.at) acts.cue(later.cue, later.pace);
			if (keeps && (keeps.left -= seconds) <= 0) letDown();
			const doing = now();
			if (doing !== 'idle' && doing !== 'doze') fidgetAt = Math.max(fidgetAt, clock + FIDGET[0]);
			else if (doing !== rests() && has(rests())) play(CLIPS.idle, 1);
			// asleep there is nothing to find: `doze` goes round by itself, from its last frame into its first
			else if (doing === 'idle' && clock >= fidgetAt) play(['idle_fidget', 'idle'], 1);
		},
	};
	return acts;
};
