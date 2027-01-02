import { BindGroup } from 'pixi.js';

/**
 * pixi 8.8.1 keeps every bind group of a batch for good, also those of a texture that has been destroyed since (Plate.svelte
 * cuts a new one for each size). When the texture collector later unloads another texture of such a group, the group works
 * out its key over the empty place and throws in the middle of the frame. The key only has to differ: an empty place is 0.
 */
type Inner = { _dirty: boolean; _key: string; resources: Record<string, { _resourceId: number } | null> | null };
(BindGroup.prototype as unknown as { _updateKey: (this: Inner) => void })._updateKey = function () {
	if (!this._dirty) return;
	this._dirty = false;
	this._key = Object.values(this.resources ?? {})
		.map((resource) => resource?._resourceId ?? 0)
		.join('|');
};
