import { setMaxResolution } from 'pixi-svelte';

/**
 * Render at no more than 2x the CSS pixel grid (2026-12-06, review "Performance issues"; as GoBananinja's renderBudget.ts).
 * A phone at devicePixelRatio 3 otherwise draws the canvas, its MSAA buffer and every filter target (the five reel
 * blurs) at 3x - they grow with the square of the ratio - on top of the game's decoded art. 2x is what a desktop retina
 * screen gets anyway, and a phone at arm's length cannot see the difference. Imported for its side effect before the
 * pixi App initialises (Game.svelte).
 */
setMaxResolution(2);
