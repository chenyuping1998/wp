import * as PIXI from 'pixi.js';

/**
 * A page that stopped drawing while its sound and its rounds went on (up to 13 s).
 *
 * Pixi 8.8.1 keeps the group of every batch of textures it has drawn. When one of them is destroyed its place in the group is set to
 * null; when another of the same group changes afterwards - the clean-up of what was not drawn for 60 s does that - the group's key is
 * made anew, and reading the null throws in the middle of a frame. The ticker then asks for no further one.
 *
 * Such a group is never drawn with again (it is found by the textures in it), so a place that is empty only has to be passed over.
 */
type Group = { _dirty: boolean; _key: string; resources: Record<string, { _resourceId: number; _touched: number } | null> | null };

const guarded = PIXI.BindGroup.prototype as unknown as { _updateKey(): void; _touch(tick: number): void };

guarded._updateKey = function (this: Group) {
	if (!this._dirty) return;
	this._dirty = false;
	const parts: (number | string)[] = [];
	for (const i in this.resources) parts.push(this.resources[i]?._resourceId ?? 'gone');
	this._key = parts.join('|');
};

guarded._touch = function (this: Group, tick: number) {
	for (const i in this.resources) {
		const resource = this.resources[i];
		if (resource) resource._touched = tick;
	}
};
