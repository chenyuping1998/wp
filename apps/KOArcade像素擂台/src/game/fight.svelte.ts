import { hpOf, LADDER } from './fightRules';

/**
 * The free games' fight as the book has told it so far (SPEC §4-2). Written only by bookEventHandlerMap
 * (freeSpinTrigger / damage / ko / reveal / freeSpinEnd / createBonusSnapshot); read by the HUD and the opponent.
 *
 * `mult` is the multiplier paying now; `next` the one a KO earned, shown "pending" until the next spin's reveal
 * (the spin that knocks an opponent out still pays the old multiplier, SPEC §4-2).
 */
export const fight = $state({
	show: false,
	opponent: 0,
	hp: hpOf(0),
	maxHp: hpOf(0),
	/** hp drawn behind the bar after a hit, catching up a beat later (the white ghost bar) */
	ghostHp: hpOf(0),
	kos: 0,
	mult: LADDER[0] as number,
	next: null as number | null,
	/** bumps on every hit / KO / entrance, so the opponent figure can restart its reaction */
	hitSeq: 0,
	hitStrong: false,
	/** the last hit's damage (1, 2 with a W; a volley of three lines adds up), for the HUD's number */
	lastDamage: 0,
	koSeq: 0,
	enterSeq: 0,
	/** a KO! / PERFECT! / CHALLENGER! / ROUND word on screen */
	word: null as null | { text: string; seq: number },
	/** the SUPER MOVE's multiplier in the one-spin super modes (12-21): slams over the board, then sits on the frame
	 * until the next reveal */
	power: null as null | { mult: number; docked: boolean },
});

export const fightStart = (opponent: number, hp: number, mult: number) => {
	fight.show = true;
	fight.opponent = opponent;
	fight.hp = hp;
	fight.maxHp = hpOf(opponent);
	fight.ghostHp = hp;
	fight.kos = opponent;
	fight.mult = mult;
	fight.next = null;
	fight.enterSeq += 1;
};

export const fightEnd = () => {
	fight.show = false;
	fight.next = null;
	fight.word = null;
};

/** the next spin's reveal: a multiplier a KO earned starts paying */
export const fightCommitMult = () => {
	if (fight.next !== null) {
		fight.mult = fight.next;
		fight.next = null;
	}
};

let wordSeq = 0;
export const fightWord = (text: string | null) => {
	fight.word = text ? { text, seq: ++wordSeq } : null;
};
