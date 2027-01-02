/**
 * Where a book event stands in the list being played (2026-12-25).
 *
 * Never by its own `index`: a bet replay and a resumed round play a list that opens with a snapshot event and may start
 * mid-book (utils.ts convertTorResumableBet), so `index` pointed one place off there. A replayed conversion then swapped
 * in the board of the spin before it, or none at all, and the lines ran over cards that had never turned WILD.
 * design/check_replay_events.mjs guards it.
 */
type Typed = { type: string };

/** the event `step` places away from this one (+1 the next, -1 the one before) */
export const neighbour = <T extends Typed>(events: readonly T[], event: T, step: number): T | undefined => {
	const place = events.indexOf(event);
	return place < 0 ? undefined : events[place + step];
};

/** the nearest event of this type before it */
export const lastBefore = <T extends Typed, K extends T['type']>(events: readonly T[], event: T, type: K) => {
	for (let i = events.indexOf(event) - 1; i >= 0; i--) if (events[i].type === type) return events[i] as Extract<T, { type: K }>;
	return undefined;
};
