/**
 * Where an event stands in the list being PLAYED.
 *
 * `bookEvent.index` is the event's number in the maths book, not its place in this list. They are equal only for a normal
 * bet. A replay and a resumed round play `[createBonusSnapshot, ...events from where it left off]` (game/utils.ts), so
 * every event sits one place later, or many places earlier (a review finding, [171]). Never use `index` as
 * a position. The snapshot itself has index 0 too, so an event is found by index AND type.
 *
 * The table itself (board, digits) is never looked up in the list at all: game/roundView.ts carries it.
 * design/check_replay_order.mjs runs both against every cut of real books; no runtime imports here.
 */
type Ordered = { index: number; type: string };

/** -1 when the event is not in the list */
export const positionOf = <T extends Ordered>(bookEvents: T[], event: Ordered) =>
	bookEvents.findIndex((other) => other.index === event.index && other.type === event.type);

/** The event played right after this one. */
export const eventAfter = <T extends Ordered>(bookEvents: T[], event: Ordered): T | undefined => {
	const at = positionOf(bookEvents, event);
	return at < 0 ? undefined : bookEvents[at + 1];
};

/**
 * What this spin (or the sale) really pays: the setWin or wincap behind a bidRead. `bidRead.amount` is the plain product
 * and can be above the cap, so the number on the SOLD card is read from here.
 */
export const settledAmount = <T extends Ordered>(bookEvents: T[], event: Ordered): number | undefined => {
	const next = eventAfter(bookEvents, event) as (T & { amount?: number }) | undefined;
	return next && (next.type === 'setWin' || next.type === 'wincap') ? next.amount : undefined;
};
