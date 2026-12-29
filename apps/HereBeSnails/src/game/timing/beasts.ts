import type { Beat, Beats } from './beat';

/** Hits, falls, the quill, rewards, the snail's shell, the bosses. No runtime imports: plain node loads this file. */

/** run beside the board, nobody waits for these */
export const HIT = {
	bar: [0.24, 0.18, 0.15],
	react: [0.5, 0.4, 0.35],
	/** the number of health cells lost stays up */
	count: [0.6, 0.45, 0.4],
} as const satisfies Beats;

export const KILL = {
	/** everything stands still; the second, third and fourth beast of a spin add a step each */
	freeze: [0.08, 0.06, 0.05],
	freezeStep: [0.06, 0.045, 0.036],
	fall: [0.48, 0.32, 0.29],
	/** the reward rises over the end of the fall (not waited for) */
	token: [0.24, 0.18, 0.15],
} as const satisfies Beats;

/** the quill. `peek` takes the place of CLEAR.hitLead and is as long whether it strikes or not */
export const STRIKE = {
	peek: [0.4, 0.25, 0.24],
	hush: [0.2, 0.16, 0.14],
	hold: [0.3, 0.24, 0.21],
	stroke: [0.26, 0.2, 0.18],
	read: [0.34, 0.26, 0.22],
	/** it did not strike: it goes while the board falls (not waited for) */
	quillBack: [0.2, 0.15, 0.13],
} as const satisfies Beats;

export const REWARD = {
	call: [0.2, 0.15, 0.13],
	wildJump: [0.45, 0.27, 0.27],
	wildGap: [0.15, 0.09, 0.09],
	land: [0.2, 0.14, 0.12],
	bigRise: [0.4, 0.26, 0.24],
	bigJump: [0.8, 0.48, 0.48],
	symJump: [0.4, 0.3, 0.24],
	/** all of them have left after this, however many there are */
	symSpread: [0.2, 0.12, 0.12],
	prizeRead: [0.35, 0.25, 0.21],
	prizeFly: [0.55, 0.33, 0.33],
	addRead: [0.5, 0.35, 0.3],
	addFly: [0.6, 0.36, 0.36],
} as const satisfies Beats;

/** the paid SNAIL: the same picture, length and sound up to the crack, whatever is inside */
export const SNAIL = {
	shell: [0.45, 0.33, 0.28],
	shake: [0.6, 0.42, 0.36],
	crack: [0.2, 0.15, 0.13],
	badge: [0.45, 0.3, 0.27],
	badgeHold: [0.95, 0.7, 0.57],
} as const satisfies Beats;

export const BOSS = {
	call: [0.2, 0.15, 0.13],
	hold1: [0.6, 0.42, 0.36],
	hold2: [1, 0.7, 0.6],
	hold3: [1.5, 1.05, 0.9],
	hold4: [2.6, 1.82, 1.56],
	fly: [0.5, 0.33, 0.3],
	/** a boss passes a mark (not waited for). At the third it loses its crown, which has to be on the floor before the board
	 *  calls on it again: no longer than a clearing leaves (design/check_show_timing.mjs) */
	mark: [0.7, 0.55, 0.48],
} as const satisfies Beats;

/** not waited for: the next beast walks in; everybody is healthy again when a new spin starts */
export const BEAST = {
	in: [0.333, 0.25, 0.2],
	refill: [0.25, 0.2, 0.16],
	/** after a spin without a win, at the normal speed only */
	taunt: [1.2, 1.2, 1.2],
} as const satisfies Beats;

export const BEAST_SUSPENSE = {
	'a beast falls, the freeze': KILL.freeze,
	'... one step longer': KILL.freezeStep,
	'a beast falls': KILL.fall,
	'the quill looks in': STRIKE.peek,
	'the quill, hush': STRIKE.hush,
	'the quill, hold': STRIKE.hold,
	'the quill, stroke': STRIKE.stroke,
	'STRUCK OUT is read': STRIKE.read,
	'a WILD jumps': REWARD.wildJump,
	'... the next one': REWARD.wildGap,
	'a reward lands': REWARD.land,
	'the big WILD rises': REWARD.bigRise,
	'the big WILD jumps': REWARD.bigJump,
	'symbols jump': REWARD.symJump,
	'symbols spread': REWARD.symSpread,
	'more spins, read': REWARD.addRead,
	'more spins, fly': REWARD.addFly,
	'the shell closes': SNAIL.shell,
	'the shell shakes': SNAIL.shake,
	'the shell cracks': SNAIL.crack,
	'the badge': SNAIL.badge,
	'the badge is read': SNAIL.badgeHold,
	'boss, second mark': BOSS.hold2,
	'boss, third mark': BOSS.hold3,
	'boss, fourth mark': BOSS.hold4,
} satisfies Record<string, Beat>;
