import type { CastWho } from './castRig43';
import type { DrawnMove } from './castBigTimeline';

/**
 * 12-26 (Stone: 重做成完整 Spine, 保留還原空間): which set of drawings a side figure uses.
 *   true   one Spine 4.3 rig plays every move (static/assets/castSpine, packed by design/build_cast_spine.py)
 *   false  the v25 set: the stand34 rig (static/assets/cast43) + the drawn win / trigger / big sheets (castbig/)
 * THE SWITCH: set a figure to false and it is v25 again, side band, cards, duel and lap reels alike; nothing of the
 * v25 set was changed. Dev build only: `?cast=v25` shows the v25 set for a side-by-side.
 */
const ON: Record<CastWho, boolean> = { driver: true, rival: true };
const v25 = import.meta.env.DEV && typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('cast') === 'v25';
export const castSpineOn = (who: CastWho) => ON[who] && !v25;

/** The rig's clip for each big move. `low` stays at the height of his own cap (a ceiling right above him, a card, a reel). */
export const SPINE_MOVES: Record<DrawnMove, { high: string; low?: string; short?: string }> = {
	win: { high: 'win', short: 'win_short' },
	trigger: { high: 'trigger', low: 'trigger_low' },
	big: { high: 'big', low: 'big_low' },
};
/** the scatter tease: the hand goes to the goggles (in), holds there (hold), comes back down (miss) … */
export const SPINE_TEASE = { in: 'tease', hold: 'tease_loop', miss: 'tease_miss' } as const;
/**
 * … or goes on into the trigger move from the frame that has the same arm drawings and the same grip as the hold (s), blended
 * in over `mix` s: done before the goggles start to move, so an arm drawing never changes in the middle of a blend.
 */
export const SPINE_CONTINUE = { at: 0.28, mix: 0.08 } as const;
/** blend from the hold into its release: over before the arm's drawing changes (0.193 s) */
export const SPINE_MISS_MIX = 0.08;
/** the rig's event on the move's high point */
export const SPINE_PEAK = 'peak';
