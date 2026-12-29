/**
 * Where an event stands in the list being PLAYED.
 *
 * `bookEvent.index` is the event's number in the maths book, not its place in this list. They are equal only for a normal
 * bet. A replay and a resumed round play `[createBonusSnapshot, ...events from where it left off]` (game/utils.ts
 * convertTorResumableBet), so every event sits one place later, or many places earlier. Using `index` as a position there
 * found the PREVIOUS spin's reveal after a spike: the fog lifted on last spin's board and the win was drawn over the
 * wrong cards, in every replay with a conversion (self-check 2026-12-22, [171]).
 *
 * design/check_replay_order.mjs runs these against all three list shapes; keep this file free of runtime imports.
 */
type Ordered = { index: number; type: string };

/** -1 when the event is not in the list (the snapshot plays old events with its own list) */
export const positionOf = <T extends Ordered>(bookEvents: T[], event: Ordered) =>
	bookEvents.findIndex((other) => other.index === event.index && other.type === event.type);

/** The event played right after this one. */
export const eventAfter = <T extends Ordered>(bookEvents: T[], event: Ordered): T | undefined => {
	const at = positionOf(bookEvents, event);
	return at < 0 ? undefined : bookEvents[at + 1];
};

/** The reveal this event belongs to: the nearest one before it. */
export const revealOf = <T extends Ordered>(bookEvents: T[], event: Ordered): Extract<T, { type: 'reveal' }> | undefined => {
	for (let at = positionOf(bookEvents, event) - 1; at >= 0; at--)
		if (bookEvents[at].type === 'reveal') return bookEvents[at] as Extract<T, { type: 'reveal' }>;
	return undefined;
};
