import { BindGroup } from 'pixi.js';
import { setMaxResolution } from 'pixi-svelte';

/**
 * Render at no more than 2x the CSS pixel grid (2026-12-19, Engine review: "the game repeatedly crashed during
 * Free Spins rounds" on an iPhone 12; as GoBananinja / TanukiTally renderBudget.ts). An iPhone reports
 * devicePixelRatio 3, and the canvas, its 4x MSAA buffer and every reel-blur filter target grow with its square —
 * on top of ~184 MB of decoded art. At 2 they take 44% of that, and pixel art at arm's length looks the same.
 * Imported for its side effect before the pixi App initialises (Game.svelte).
 */
setMaxResolution(2);

/**
 * A freed texture must not stop the game (2026-12-22, self-review: after a hero change the board froze and the bar
 * went, while Spin still sent its play). HeroBodySheets unloads the old hero's sheets; pixi 8.8.1 keeps its texture
 * batch groups cached for good and only nulls the destroyed entry, so when TextureGC later unloads another texture of
 * the same group, BindGroup._updateKey reads `null._resourceId` inside the frame and the renderer never recovers.
 * Same function, but an empty slot counts as 0. design/check_memory_budget.mjs reproduces the case against this file's rule.
 */
type BindGroupInternals = {
	_dirty: boolean;
	_key: string;
	resources: Record<string, { _resourceId: number } | null> | null;
};
(BindGroup.prototype as unknown as { _updateKey: () => void })._updateKey = function (this: BindGroupInternals) {
	if (!this._dirty) return;
	this._dirty = false;
	const parts: number[] = [];
	for (const i in this.resources) parts.push(this.resources[i]?._resourceId ?? 0);
	this._key = parts.join('|');
};
