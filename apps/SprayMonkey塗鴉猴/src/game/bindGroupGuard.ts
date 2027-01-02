import { BindGroup } from 'pixi.js';

/**
 * pixi 8 BindGroup, one missing null check. When a texture is DESTROYED its bind groups null that entry;
 * when another texture of the same group is later unloaded by the texture GC, _updateKey reads
 * `_resourceId` of the null and throws inside the GC's own loop, so the textures after it are not
 * released on that pass. Every return from the free game hit it (scene textures are unloaded there,
 * sceneTextures.ts), which keeps video memory high on phones (2026-12-22, measured once per round).
 */
type Keyed = { _dirty: boolean; _key: string; resources: Record<string, { _resourceId: number } | null> };

(BindGroup.prototype as unknown as { _updateKey: () => void })._updateKey = function (this: Keyed) {
	if (!this._dirty) return;
	this._dirty = false;
	const parts: (number | string)[] = [];
	for (const i in this.resources) parts.push(this.resources[i]?._resourceId ?? 'x');
	this._key = parts.join('|');
};
