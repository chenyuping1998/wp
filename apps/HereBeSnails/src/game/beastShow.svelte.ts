import { lookOf, stillBusy, type BeastAct, type BeastClip, type BeastEvent } from './beastActs';
import type { Promised } from './bookOrder';
import config from './config';
import { lasts, marginTime } from './marginClock.svelte';
import { FULL_HEALTH, type RoundView } from './roundView';
import { waitSeconds } from './showClock';
import { BEAST } from './showTiming';
import { stateGame } from './stateGame.svelte';
import type { Position, SymbolName } from './types';
import type { FeatureKey } from './typesBookEvent';

/**
 * What the right margin shows: six beasts, their health, what the fallen ones owe, the quill, whatever is in the air.
 * The components only draw this; game/handlers/beasts.ts and rewards.ts are the only writers. The book's own table is
 * stateGame.view: `hp`, `maxHp`, `down` and `reward` of a seat say the same as it does at the end of every event, and what
 * moves (the bar, the acts, the flights) is told by when it began, in margin time.
 */
export const BEASTS = ['dragon', 'hare', 'cat', 'snail', 'lion', 'owl'] as const;
export type BeastName = (typeof BEASTS)[number];
/** what each of them is afraid of, by slot */
export const FEARS = ['L2', 'L1', 'M2', 'M1', 'H1', 'H2'] as const satisfies readonly SymbolName[];
export const slotOf = (symbol: SymbolName) => FEARS.indexOf(symbol as (typeof FEARS)[number]);
/** the colour of that symbol: the bar's health, the ink a throw draws, the light on what is dealt for the next one */
export const INKS = [0x3f6fa8, 0xd0782c, 0x2f8f86, 0x7fb08e, 0xc8402a, 0xd9a92f] as const;
/** the ink a paying cell is framed in: that of its group's beast. A WILD that two groups share goes with the last of them */
export const groupInk = ({ reel, row }: Position) => {
	const group = stateGame.groups.findLast(({ cells }) => cells.some((cell) => cell.reel === reel && cell.row === row));
	return group ? INKS[slotOf(group.symbol)] : 0xffffff;
};
export const isBoss = (slot: number) => slot >= 4;
export const SNAIL_SLOT = 3;

type Seat = {
	hp: number;
	maxHp: number;
	/** fallen, and nobody has taken its place yet */
	down: boolean;
	/** the next one is walking in already: the picture is ahead of the book until beastSpawn */
	coming: boolean;
	/** what floats over it until it is paid */
	reward: Promised | null;
	/** when that began to rise, and when it last hopped */
	token: { at: number; seconds: number; hopAt: number };
	/** where the bar runs from (to `hp`) */
	bar: { from: number; at: number; seconds: number };
	/** what the last hit took */
	lost: { damage: number; at: number; seconds: number };
	/** its symbol is lit on the board since then */
	afraid: number | null;
	act: BeastAct | null;
	/** something has hit it while it could not flinch: it lies there, or it is losing its crown. The place it stands on shakes */
	knock: { at: number; seconds: number };
	/** a boss: when it came past the last of its marks */
	marked: { at: number; seconds: number };
	/** a boss: when the prize it held out was gone */
	paidAt: number;
};
const LONG_AGO = -1e3;
const seat = (hp: number, maxHp: number): Seat => ({
	hp,
	maxHp,
	down: false,
	coming: false,
	reward: null,
	token: { at: LONG_AGO, seconds: 1, hopAt: LONG_AGO },
	bar: { from: hp, at: LONG_AGO, seconds: 1 },
	lost: { damage: 0, at: LONG_AGO, seconds: 1 },
	afraid: null,
	act: null,
	knock: { at: LONG_AGO, seconds: 1 },
	marked: { at: LONG_AGO, seconds: 1 },
	paidAt: LONG_AGO,
});

type Point = { x: number; y: number };
/** a group on its way: every cell jumps off the board and flies by itself, the nearest first, each with its line of ink. Canvas px */
export type Throw = { id: number; symbol: SymbolName; ink: number; cells: (Point & { wild: boolean })[]; to: Point; size: number; at: number; gather: number; fly: number };
/** one picture that jumps from a beast to the board */
export type Card = { id: number; key: string; backed: boolean; from: Point; to: Point; size: number; endSize: number; lift: number; at: number; seconds: number };
/** four drawings of something bursting, or one blot */
export type Splash = { id: number; key: string; frames: number; x: number; y: number; size: number; at: number; seconds: number; /** under what flies */ under?: boolean };
/** `was`: where the quill comes from in this phase. `slots`: who it may be about; `slot`: who it is, from the stroke on */
export type Quill = { phase: QuillPhase; was: QuillPhase; slots: number[]; slot: number | null; at: number; seconds: number };
export type QuillPhase = 'away' | 'peek' | 'raised' | 'stroke' | 'read' | 'back';
/** something on show, then (`fly`) on its way to where it is counted */
type Sign = { slot: number; at: number; fly: { at: number; seconds: number } | null };

const nothing = () => ({
	throws: [] as Throw[],
	cards: [] as Card[],
	splashes: [] as Splash[],
	/** only these cells are in the light, framed in an ink or not: groups that wait to be thrown (each in its own), a reward's */
	lit: null as { cells: Position[]; frame: number | 'group' | null } | null,
	/** cells that are about to become something else: they shrink */
	targets: [] as (Point & { key: string; at: number; seconds: number })[],
	/** a big WILD is one picture in place of the cards of its four cells until the board is counted again; on the table it is four WILDs */
	bigs: [] as (Point & { at: number; cells: readonly Position[] })[],
	/** turbo throws everything at once: what it all came to, over the middle of the board */
	sum: null as { amount: number; at: number } | null,
	/** a prize: a beast's own, or a boss's (`stage` 1 to 4): `at` is null until its clip has handed it out */
	prize: null as (Omit<Sign, 'at'> & { at: number | null; amount: number; stage: number }) | null,
	/** more spins */
	gift: null as (Sign & { spins: number }) | null,
	/** the feature the snail held: it hangs over its place until everything else is paid */
	badge: null as { feature: FeatureKey; at: number } | null,
	/** the first boss of this spin has been called: the second follows without a call */
	prized: false,
	/** the snail that is being opened */
	shell: null as 'closed' | 'shaking' | 'open' | null,
	/** how many beasts have fallen in this spin, and when the last one did */
	fallen: 0,
	fellAt: LONG_AGO,
	/** the one it crosses out: the ink runs over it from `at`, then the word falls */
	struck: null as { slot: number; at: number; seconds: number; wordAt: number | null } | null,
	quill: { phase: 'away', was: 'away', slots: [], slot: null, at: LONG_AGO, seconds: 1 } as Quill,
});

export const beastShow = $state({ seats: FULL_HEALTH.map((hp) => seat(hp, hp)), ...nothing() });

/** everybody as the book has them, at once and without a show */
export const placeBeasts = (view: RoundView) => {
	beastShow.seats = view.beasts.map(({ hp, maxHp }, slot) => ({ ...seat(hp, maxHp), down: hp === 0 && !isBoss(slot), reward: view.pendingRewards.includes(slot) ? { reward: 'sealed' } : null }));
	clearBeastMarks();
};
/** what one spin leaves behind on the way: gone before the next one */
export const clearBeastMarks = () => Object.assign(beastShow, nothing());

const stages = config.feature.bossStages;
export const beastLook = (slot: number, hp: number, maxHp: number) => lookOf(hp, maxHp, { stages: isBoss(slot) ? stages : null, shell: slot === SNAIL_SLOT });

/** a boss at its last mark lies there until the spin (HEAD COUNT: the round) is over, a small one until the next walks in */
export const isLying = (slot: number) => {
	const { hp, maxHp, down, coming } = beastShow.seats[slot];
	return (down && !coming) || beastLook(slot, hp, maxHp) === 's4';
};

/** a boss whose crown is in the air: what it does next waits until that is down (beastActs.ts), a third of a second at the most */
const crownFor = (slot: number) => (isBoss(slot) ? stillBusy(beastShow.seats[slot].act, marginTime.t) : 0);
export const losesCrown = (slot: number) => crownFor(slot) > 0;
export const act = (slot: number, clip: BeastClip, seconds: number, { strength = 1, after = 0, until }: { strength?: number; after?: number; until?: BeastEvent } = {}) => {
	// another one that comes in has its own
	const wait = clip === 'enter' ? after : Math.max(after, crownFor(slot));
	beastShow.seats[slot].act = { clip, at: marginTime.t + wait, seconds, strength, until };
};
export const knock = (slot: number, seconds: number) => {
	beastShow.seats[slot].knock = { at: marginTime.t, seconds };
};
/** a clip has come to what it is timed by: components/BeastRig.svelte tells, a handler waits for it */
const ears = new Set<(slot: number, event: string) => void>();
export const beastSays = (slot: number, event: string) => ears.forEach((ear) => ear(slot, event));
/** done when the one in `slot` has said so, and in any case after `atMost` seconds: a page nobody looks at plays no clips */
export const hearBeast = (slot: number, event: BeastEvent, atMost: number) =>
	new Promise<void>((resolve) => {
		const ear = (who: number, what: string) => {
			if (who !== slot || what !== event) return;
			ears.delete(ear);
			resolve();
		};
		ears.add(ear);
		void waitSeconds(atMost).then(() => ear(slot, event));
	});
/** the next one takes the fallen one's place; the book says so a moment later */
export const comeIn = (slot: number) => {
	beastShow.seats[slot].coming = true;
	act(slot, 'enter', lasts(BEAST.in));
};
/** six healthy ones, or one that takes a fallen one's place. The bar fills up, and what was hurt shakes it off */
export const enterBeasts = (beasts: readonly { slot: number; hp: number; maxHp: number }[]) => {
	for (const { slot, hp, maxHp } of beasts) {
		const old = beastShow.seats[slot];
		// one that lies there does not get up: another one comes in
		const lay = isLying(slot);
		const next: Seat = { ...seat(hp, maxHp), bar: { from: Math.min(old.hp, hp), at: marginTime.t, seconds: lasts(BEAST.refill) } };
		// what it is in the middle of goes on: the walk in, or a face it pulls at the last spin
		if (old.coming || (old.act?.clip === 'taunt' && marginTime.t < old.act.at + old.act.seconds)) next.act = old.act;
		beastShow.seats[slot] = next;
		if (lay) act(slot, 'enter', lasts(BEAST.in));
		else if (!old.down && old.hp !== hp) act(slot, 'shake_off', lasts(BEAST.refill));
	}
};
/** `after`: its blow comes that much later than the others' */
export const hurtBeast = (slot: number, hp: number, damage: number, how: { bar: number; count: number; after?: number } = { bar: 0, count: 0 }) => {
	const target = beastShow.seats[slot];
	const at = marginTime.t + (how.after ?? 0);
	target.bar = { from: target.hp, at, seconds: how.bar };
	target.lost = { damage, at, seconds: how.count };
	target.hp = hp;
};
export const fellBeast = (slot: number, reward: Promised, token: { after: number; seconds: number }) => {
	beastShow.fallen += 1;
	beastShow.fellAt = marginTime.t;
	Object.assign(beastShow.seats[slot], { down: true, reward, token: { at: marginTime.t + token.after, seconds: token.seconds, hopAt: LONG_AGO } });
};
/** the page goes quiet for the quill: everybody it is not looking at steps back */
export const stepsBack = (slot: number) => ['raised', 'stroke', 'read'].includes(beastShow.quill.phase) && !beastShow.quill.slots.includes(slot);
export const setQuill = (phase: QuillPhase, seconds: number, who: { slots?: number[]; slot?: number | null } = {}) => {
	const { quill } = beastShow;
	Object.assign(quill, { was: quill.phase, phase, at: marginTime.t, seconds, ...who });
};

let id = 0;
/** shows a throw, a card or a splash for as long as it lasts. Nobody waits for it, and a hidden tab clears it too */
const brief = <T extends { id: number }>(list: 'throws' | 'cards' | 'splashes', item: Omit<T, 'id'>, seconds: number) => {
	const own = id++;
	(beastShow[list] as unknown as T[]).push({ ...item, id: own } as T);
	void waitSeconds(seconds + 0.4).then(() => Object.assign(beastShow, { [list]: beastShow[list].filter((other) => other.id !== own) }));
};
export const launch = (item: Omit<Throw, 'id' | 'at'>) => brief<Throw>('throws', { ...item, at: marginTime.t }, item.gather + item.fly);
export const deal = (item: Omit<Card, 'id' | 'at'>) => brief<Card>('cards', { ...item, at: marginTime.t }, item.seconds);
export const splash = (item: Omit<Splash, 'id' | 'at'>) => brief<Splash>('splashes', { ...item, at: marginTime.t }, item.seconds);
