/**
 * Where the figure's lamp (or torch) is right now, in global px, written by CastAlchemy every frame (2026-12-25).
 * The gallery beam starts from it for as long as it shines: the arm swings on after the light has left, and a beam
 * that kept the spot of the release came loose from the lamp. Plain numbers, not $state: it changes every frame and
 * is only read inside another frame loop (CastStream).
 */
export const castLamp = { x: 0, y: 0, at: -Infinity };
