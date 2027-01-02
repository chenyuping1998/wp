import type { CastCueSpec } from './castActs';

/** The card's reaction cue. Changing seq restarts it. */
export type CardClip = 'idle' | 'win_big' | 'watch' | 'enter';
export type CardAct = {
	clip: CardClip;
	seq: number;
	/**
	 * performance.now() of the big reaction's key (the landing, the levelled staff), on the music's grid; more than one
	 * for more than one leap. With `watch`: the figure watches until it is time for them. Without: at once.
	 */
	at?: number[];
	quick?: boolean;
};

/** the acts (castActs.ts) of a card's cue */
export const cardActs = ({ clip, seq, at = [], quick }: CardAct): CastCueSpec[] => {
	// the two big reactions in turn, so that no two levels look the same
	const leaps = at.map((moment, i) => ({ act: (i + seq) % 2 ? ('boast' as const) : ('jump' as const), at: moment, quick }));
	if (clip === 'watch') return [{ act: 'watch', quick }, ...leaps];
	if (clip === 'enter') return [{ act: 'show' }];
	if (clip === 'win_big') return leaps.length ? leaps : [{ act: 'jump', quick }];
	return [{ act: 'rest' }];
};
