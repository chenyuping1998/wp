import type { AnimationState } from '../vendor/spine-core-4.3.13/index.js';

/**
 * What a beast does. The show gives it one act at a time (beastShow.svelte.ts `act`), as long as the beat it belongs to;
 * between two acts it idles. Its rig plays the clip of that name, stretched to the beat. When a wound shows, and when what
 * it hands over is out, is said by the clip itself (its events), never by a clock.
 *
 * No runtime imports: plain node loads this file (design/cast_rig.mjs plays the acts and measures how far they reach).
 */
export type BeastClip = 'enter' | 'shake_off' | 'brace' | 'hit' | 'ko' | 'ko_yield' | 'taunt' | 'shell_in' | 'shell_shake' | 'shell_crack' | 'stage_up' | 'yield' | 'yield_end';
/** what a clip says while it plays: the wounds may change now; the prize, the badge is out */
export type BeastEvent = 'look_swap' | 'prize_out' | 'badge_out';
export type BeastAct = {
	clip: BeastClip;
	/** margin time it began, and how long it takes: the whole clip, or as far as the event `until` */
	at: number;
	seconds: number;
	until?: BeastEvent;
	/** a hit: 1 to 3 (light, 70 and more, 100 and more). A fall: which of the spin's it is. A boss's
	 *  `stage_up` and `ko`: the mark it has passed */
	strength: number;
};

/** the part of a boss's third mark after which the crown it has lost is down (design/check_cast.mjs watches it fall) */
export const CROWN_DOWN = 0.86;
/** s until nothing of it is in the air any more, or until what is waiting for that begins: only then something else may follow */
export const stillBusy = (act: BeastAct | null, now: number) => {
	if (!act) return 0;
	if (act.at > now) return act.at - now;
	return act.clip === 'stage_up' && act.strength === 3 ? Math.max(0, act.at + act.seconds * CROWN_DOWN - now) : 0;
};

/** the wounds, from the health alone: `worn` from here down, where the quill may strike (feature.strikeOutMaxHp) */
export const WORN_HP = 30;
export type BeastLook = 'whole' | 'cracked' | 'worn' | 's1' | 's2' | 's3' | 's4';
/** `stages`: a boss's marks. The others are `cracked` as soon as they have lost something, the snail's shell from 60 down */
export const lookOf = (hp: number, maxHp: number, { stages, shell = false }: { stages: readonly { stage: number; damage: number }[] | null; shell?: boolean }): BeastLook => {
	if (stages) {
		const passed = stages.filter(({ damage }) => maxHp - hp >= damage).length as 0 | 1 | 2 | 3 | 4;
		return passed ? `s${passed}` : 'whole';
	}
	return hp <= WORN_HP ? 'worn' : hp < maxHp && (!shell || hp <= 60) ? 'cracked' : 'whole';
};

/** what it goes on with after a clip that does not end on its feet; null: it stays as the clip leaves it */
const AFTER: Partial<Record<string, string | null>> = { ko: null, ko_skip: null, shell_in: null, shell_shake: null, shell_crack: null, yield: 'yield_loop', ko_yield: 'ko_idle' };
/** in these the wounds change at the clip's own `look_swap`: it is at its flattest, or in the middle of the blow */
const SWAPS = ['shake_off', 'stage_up', 'stage_up3', 'ko_skip'];
/** s in which what is left of the last pose dies away (castSpine43.ts): blows that come one on the other are not smeared */
const BLEND = 0.12;
const HIT_BLEND = 0.05;

type Looks = Partial<Record<string, Record<string, string | null>>>;
export const createBeastActs = (rig: { readonly state: AnimationState; dress: Readonly<Record<string, string | null>>; blend: number }, looks: Looks = {}) => {
	const { state } = rig;
	const has = (name: string) => state.data.skeletonData.findAnimation(name) !== null;
	let playing: BeastAct | null = null;
	/** what it has on, and what it will have on at the clip's `look_swap` */
	let worn: BeastLook = 'whole';
	let next: BeastLook | null = null;
	// a boss that has nothing left wears what it wore at the mark before
	const wear = (look: BeastLook) => {
		worn = look === 's4' ? 's3' : look;
		next = null;
		rig.dress = looks[worn] ?? {};
	};
	const idleOf = (look: BeastLook, lying: boolean) => (lying && has('ko_idle') ? 'ko_idle' : ['worn', 's3', 's4'].includes(look) ? 'idle_worn' : 'idle');
	/** the third mark takes the crown. A boss that falls from there has none any more; from any other mark it loses it on the way */
	const clipOf = ({ clip, strength }: BeastAct) => (clip === 'stage_up' && strength === 3 ? 'stage_up3' : clip === 'ko' && has('ko_skip') && worn !== 's3' ? 'ko_skip' : clip);
	const eventAt = (name: string, event: string) => {
		for (const timeline of state.data.skeletonData.findAnimation(name)?.timelines ?? []) {
			for (const one of ('events' in timeline ? timeline.events : []) as { time: number; data: { name: string } }[]) if (one.data.name === event) return one.time;
		}
		return null;
	};

	return {
		worn: () => worn,
		/** the clip has reached one of its events */
		heard: (event: string) => {
			if (event === 'look_swap' && next) wear(next);
		},
		/** every frame: the act the show wants, whether it has begun, what its health looks like, whether it lies there */
		follow: ({ act, begun, look, lying }: { act: BeastAct | null; begun: boolean; look: BeastLook; lying: boolean }) => {
			// a blow that is to land a little later (turbo: blow after blow) does not show yet
			if (act && !begun) return;
			if (act && act !== playing) {
				playing = act;
				// an act that comes too early for the last one's change makes it at once
				if (next) wear(next);
				const clip = clipOf(act);
				if (SWAPS.includes(clip)) next = look;
				else wear(look);
				const entry = state.setAnimation(0, clip, false);
				const length = (act.until && eventAt(clip, act.until)) || entry.animation?.duration || act.seconds;
				entry.timeScale = length / Math.max(0.05, act.seconds);
				// the one that comes in is another one than the one that was there
				rig.blend = clip === 'enter' ? 0 : clip === 'hit' ? HIT_BLEND : BLEND;
				// it hands over at its own pace or faster, and goes on holding it out for as long as the prize is read
				if (clip === 'yield' || clip === 'ko_yield') entry.timeScale = Math.max(1, entry.timeScale);
				const after = clip in AFTER ? (AFTER[clip] ?? (lying && has('ko_idle') ? 'ko_idle' : null)) : idleOf(look, false);
				if (after) state.addAnimation(0, after, true, 0);
				return;
			}
			const now = state.getTrack(0);
			// a table that is put down at once, a round that is resumed: nothing has been played
			if (!next && worn !== (look === 's4' ? 's3' : look)) wear(look);
			const idle = idleOf(look, lying);
			if (lying && idle !== 'ko_idle') {
				if (act || now?.animation?.name === 'ko') return;
				// put down without a show: as it lies at the end of its fall
				const entry = state.setAnimation(0, 'ko', false);
				entry.trackTime = entry.animationEnd;
			} else if ((now?.loop || !act) && now?.animation?.name !== idle && !(act && act.clip in AFTER)) state.setAnimation(0, idle, true);
		},
	};
};
