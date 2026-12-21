import { setMaxResolution } from 'pixi-svelte';

/**
 * Render at no more than 2x the CSS pixel grid (2026-12-19, Engine review: "the game repeatedly crashed during
 * Free Spins rounds" on an iPhone 12; as GoBananinja / TanukiTally renderBudget.ts). An iPhone reports
 * devicePixelRatio 3, and the canvas, its 4x MSAA buffer and every reel-blur filter target grow with its square —
 * on top of ~184 MB of decoded art. At 2 they take 44% of that, and pixel art at arm's length looks the same.
 * Imported for its side effect before the pixi App initialises (Game.svelte).
 */
setMaxResolution(2);
