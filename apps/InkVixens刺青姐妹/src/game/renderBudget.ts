import { setMaxResolution } from 'pixi-svelte';

/**
 * Render at no more than 2x the CSS pixel grid (2026-12-19 self-review).
 *
 * Engine reviews on an iPhone 12 (iOS Safari, devicePixelRatio 3) through a whole
 * bought Free Spins round. GoBananinja (load), TanukiTally and FjordSaga (FG) were
 * all sent back for iOS killing the tab when it outgrew its memory. The canvas, its
 * buffers and the background blur pass grow with the square of the ratio; at 2x
 * they take 44% of the memory. Desktop retina is already 2x and is unchanged.
 *
 * Imported for its side effect at the very top of Game.svelte, before the pixi App
 * initialises. Guarded by design/check_memory_budget.mjs.
 */
setMaxResolution(2);
