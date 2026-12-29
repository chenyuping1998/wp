/**
 * A knock on the wall: the frame, the board, the cabinet that stands on it and whatever lies on them move as one piece
 * (components/BoardFrame.svelte runs it, components/Game.svelte hands it on). `x`, `y` in canvas px; `flash` lights the frame.
 */
export const boardKnock = $state({ x: 0, y: 0, flash: 0 });
