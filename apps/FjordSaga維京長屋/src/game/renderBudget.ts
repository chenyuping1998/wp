import { setMaxResolution } from 'pixi-svelte';

/**
 * Render at no more than 2x the CSS pixel grid (2026-12-19).
 *
 * Engine review 2026-12-18: on an iPhone 12 the game "repeatedly crashed during
 * Free Spins rounds". That is iOS killing a tab that outgrew its memory. The phone
 * reports devicePixelRatio 3, and the canvas, its buffers, the reel blur passes
 * and the FG transition's screen grabs all grow with the square of the ratio.
 * At 2x they take 44% of the memory; desktop retina is 2x already and unchanged.
 *
 * Imported for its side effect at the top of Game.svelte, before the pixi App
 * initialises. Same fix as GoBananinja (2026-11-01) and TanukiTally (2026-12-06).
 * Guarded by design/check_memory_budget.mjs.
 */
setMaxResolution(2);
