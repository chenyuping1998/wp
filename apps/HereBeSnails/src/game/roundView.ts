/**
 * What is on the table after any part of a book: the board, the six beasts and what they still owe, the multiplier, the
 * feature's counters, the money.
 *
 * One pure function, `applyEvent`, and everything that has to know the table uses it: the handlers (through
 * stateGame.view), a resumed round (its events before the recorded one are folded into the snapshot, game/utils.ts), a
 * finished round shown again on the way in (actor.ts), and the check that compares the screen with the book after every
 * event (?hmdebug=1, game/tableCheck.ts). So a round that is resumed or replayed settles on the same table as one that is
 * played from its first event. design/check_replay_order.mjs proves that for every cut of real books, and that it notices
 * when this file is wrong.
 *
 * No runtime imports: plain node loads this file. Book facts used here:
 *   - row 0 is the top row, no padding rows;
 *   - cleared cells leave, the rest of the reel falls, `newSymbols` enter on top, listed from the top down;
 *   - a beast at 0 stays down until its reward has been paid and a new one spawns; rewards come in the order they fell;
 *   - `updateTumbleWin` is capped and multiplied; a boss's prize is neither, and no updateTumbleWin follows it;
 *   - health is refilled before every paid spin and never inside HEAD COUNT.
 */
type Cell = { name: string; [key: string]: unknown };
type Event = { index: number; type: string; [key: string]: any };

export type Feature = 'none' | 'season' | 'gold';
export type BeastHealth = { hp: number; maxHp: number };
export type RoundView = {
	/** null before the first reveal and after a feature has closed (the main game's own opening board is shown then) */
	board: Cell[][] | null;
	gameType: 'basegame' | 'freegame';
	feature: Feature;
	/** by slot, 0 to 5 */
	beasts: BeastHealth[];
	/** what the LION and the OWL have taken since they were last healthy: the boss prize is read from it */
	bossDamage: [lion: number, owl: number];
	/** slots that are down and have not paid yet, in the order they fell */
	pendingRewards: number[];
	/** 1 outside the features; `start`: what the running feature began with */
	mult: number;
	start: number;
	/** the free spin on the table, from 1 (0 = none yet), and how many there are */
	spin: number;
	spins: number;
	/** what the groups of this spin have won before any multiplier: the sum a page of GILT TRIP multiplies at its end */
	raw: number;
	/** what this spin has won so far: groups, beasts' prizes and boss prizes, multiplied, never above the cap */
	tumble: number;
	/** the round's total as last settled */
	total: number;
	capped: boolean;
};

export const FULL_HEALTH = [60, 80, 100, 110, 200, 200] as const;
/** 25,000 bets in hundredths; design/check_replay_order.mjs holds it against the maths config */
export const CAP_AMOUNT = 2_500_000;
/** what each of `amounts` still pays, one after the other, when no more than `room` is left under the cap. Together they are
 *  what goes into WIN; one that comes after the cap pays nothing */
export const underCap = (amounts: readonly number[], room: number) =>
	amounts.map((amount, n) => Math.max(0, Math.min(amount, room - amounts.slice(0, n).reduce((sum, before) => sum + before, 0))));
const BOSS = 4;

const healthy = (): BeastHealth[] => FULL_HEALTH.map((hp) => ({ hp, maxHp: hp }));
const withBeasts = (view: RoundView, beasts: BeastHealth[]): RoundView => ({
	...view,
	beasts,
	bossDamage: [beasts[BOSS].maxHp - beasts[BOSS].hp, beasts[BOSS + 1].maxHp - beasts[BOSS + 1].hp],
});
/** new health for some slots; whoever reaches 0 owes a reward (the bosses pay another way) */
const hurt = (view: RoundView, hits: { slot: number; hp: number }[]): RoundView => {
	const beasts = view.beasts.map((beast, slot) => ({ ...beast, hp: hits.find((hit) => hit.slot === slot)?.hp ?? beast.hp }));
	const fallen = hits.filter((hit) => hit.hp === 0 && hit.slot < BOSS).map((hit) => hit.slot);
	return { ...withBeasts(view, beasts), pendingRewards: [...view.pendingRewards, ...fallen] };
};

export const emptyView = (): RoundView => ({
	board: null, gameType: 'basegame', feature: 'none', beasts: healthy(), bossDamage: [0, 0], pendingRewards: [],
	mult: 1, start: 1, spin: 0, spins: 0, raw: 0, tumble: 0, total: 0, capped: false,
});

export const applyEvent = (view: RoundView, event: Event): RoundView => {
	switch (event.type) {
		case 'reveal':
			return { ...view, board: event.board.map((reel: Cell[]) => reel.map((cell) => ({ ...cell }))), gameType: event.gameType, raw: 0, tumble: 0 };
		case 'winInfo':
			return { ...view, raw: view.raw + event.wins.reduce((sum: number, win: Event) => sum + win.meta.winWithoutMult, 0) };
		case 'updateTumbleWin':
			return { ...view, tumble: event.amount };
		case 'tumbleBoard': {
			const gone = new Set(event.explodingSymbols.map((cell: { reel: number; row: number }) => `${cell.reel},${cell.row}`));
			return {
				...view,
				board: view.board?.map((reel, r) => [...event.newSymbols[r].map((cell: Cell) => ({ ...cell })), ...reel.filter((_, row) => !gone.has(`${r},${row}`))]) ?? null,
			};
		}
		case 'beastSpawn': {
			if (event.beasts.length === FULL_HEALTH.length) {
				return { ...withBeasts(view, event.beasts.map(({ hp, maxHp }: BeastHealth) => ({ hp, maxHp }))), pendingRewards: [] };
			}
			const beasts = [...view.beasts];
			for (const { slot, hp, maxHp } of event.beasts) beasts[slot] = { hp, maxHp };
			return withBeasts(view, beasts);
		}
		case 'beastDamage':
			return hurt(view, event.hits);
		case 'strikeOut':
			return hurt(view, [{ slot: event.slot, hp: 0 }]);
		case 'beastReward': {
			const board = view.board?.map((reel) => [...reel]) ?? null;
			for (const { reel, row } of event.positions ?? []) {
				if (board) board[reel][row] = event.toSymbol === 'W' ? { name: 'W', wild: true } : { name: event.toSymbol };
			}
			return { ...view, board, pendingRewards: view.pendingRewards.slice(1) };
		}
		case 'bossPrize':
			return { ...view, tumble: Math.min(view.tumble + event.prize, CAP_AMOUNT - view.total) };
		case 'updateGlobalMult':
			return { ...view, mult: event.globalMult };
		case 'wincap':
			return { ...view, capped: true };
		case 'setWin':
			return { ...view, tumble: event.amount };
		case 'setTotalWin':
			return { ...view, total: event.amount, raw: 0, tumble: 0 };
		case 'freeSpinTrigger':
			return { ...withBeasts(view, healthy()), pendingRewards: [], feature: event.feature, gameType: 'freegame', mult: event.startMult, start: event.startMult, raw: 0, spin: 0, spins: event.totalFs };
		case 'updateFreeSpin':
			return { ...view, spin: event.amount, spins: event.total };
		case 'freeSpinRetrigger':
			return { ...view, spins: event.totalFs };
		case 'freeSpinEnd':
			// the result card has closed: the main game's table again
			return { ...emptyView(), total: view.total, capped: view.capped };
		case 'createBonusSnapshot':
			return event.view;
		default:
			return view;
	}
};

export const foldEvents = (events: readonly Event[], from: RoundView = emptyView()): RoundView => events.reduce(applyEvent, from);
