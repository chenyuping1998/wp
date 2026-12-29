/**
 * The jolt of the whole table: housing, reels, seats and whatever lies on them move as one piece of furniture
 * (BoardFrame.svelte runs it, BoardContainer.svelte and the frame itself follow). Up to v3 only the frame moved, and the
 * gavel seemed to hit nothing. `x`, `y` in layout px; `flash` lights the frame.
 */
export const boardKnock = $state({ x: 0, y: 0, flash: 0 });
