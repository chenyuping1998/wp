/**
 * Where an event stands in the list being PLAYED.
 *
 * `bookEvent.index` is the event's number in the maths book, not its place in this list. They are equal only for a normal
 * bet. A replay and a resumed round play `[createBonusSnapshot, ...events from where it left off]` (game/utils.ts), so
 * every event sits one place later, or many places earlier. Never use `index` as a position. The snapshot itself has
 * index 0 too, so an event is found by index AND type.
 *
 * The table itself is never looked up in the list at all: game/roundView.ts carries it.
 * design/check_replay_order.mjs runs both against every cut of real books; no runtime imports here.
 */
type Ordered = { index: number; type: string };
type Reward = Ordered & { slot: number; reward: string; toSymbol?: string; spins?: number };

/** -1 when the event is not in the list */
export const positionOf = <T extends Ordered>(bookEvents: readonly T[], event: Ordered) =>
	bookEvents.findIndex((other) => other.index === event.index && other.type === event.type);

export type Promised = { reward: 'wild' | 'bigWild' | 'symbols' | 'prize' | 'addSpins'; toSymbol?: string; spins?: number } | { reward: 'sealed' };

/**
 * What the beast that goes down in `event` is going to pay: the next reward of that slot. ONLY for the picture that floats
 * over it while the board plays on. Never for a time, a sound or an order: the round must not give away what is coming.
 * A SNAIL outside the features stays sealed: which feature it holds is found out when the shell opens, not before.
 */
export const promisedReward = <T extends Ordered>(bookEvents: readonly T[], event: Ordered, slot: number, feature: string): Promised => {
	if (slot === 3 && feature === 'none') return { reward: 'sealed' };
	const from = positionOf(bookEvents, event);
	const next = bookEvents.slice(from + 1).find((other) => other.type === 'beastReward' && (other as unknown as Reward).slot === slot) as unknown as Reward | undefined;
	if (from < 0 || !next || next.reward === 'season' || next.reward === 'gold') return { reward: 'sealed' };
	return { reward: next.reward, toSymbol: next.toSymbol, spins: next.spins } as Promised;
};
