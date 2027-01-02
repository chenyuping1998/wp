<script lang="ts" module>
	import { Assets, Rectangle, Texture } from 'pixi.js';

	/**
	 * A Blender-rendered effect played from a 4-column atlas (2026-11-27,
	 * wp/tools/blender-fx/render_cover_reveal.py → pack_cover_reveal.py): Gallery
	 * Night's curtains opening, Fjord Saga's shields flung off, Spray Monkey's paint
	 * thrown off a landing WILD. Frames row-major, `px` square.
	 */
	const COLS = 4;
	const cache = new Map<string, Promise<Texture[]>>();
	export const loadSheet = (stem: string, frames: number, px: number): Promise<Texture[]> => {
		let p = cache.get(stem);
		if (!p) {
			p = Assets.load<Texture>(`${import.meta.env.BASE_URL}assets/sprites/wildAlchemyFx/${stem}.webp`).then((atlas) =>
				Array.from({ length: frames }, (_, f) => new Texture({ source: atlas.source, frame: new Rectangle((f % COLS) * px, Math.floor(f / COLS) * px, px, px) })),
			);
			cache.set(stem, p);
			// a fetch that failed may be tried again by the next effect that needs it
			p.catch(() => cache.delete(stem));
		}
		return p;
	};
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Sprite } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';

	type Props = {
		stem: string;
		frames: number;
		px: number;
		/** 0..1 through the effect; null hides it */
		t: number | null;
		/** drawn width = height, in the parent's units */
		size: number;
		x?: number;
		y?: number;
		alpha?: number;
		/** horizontal stretch (the curtains belly out as a card gathers) */
		scaleX?: number;
		/** multiplies the frames (a white render takes any colour) */
		tint?: number;
		/** radians */
		rotation?: number;
	};
	const props: Props = $props();
	const parent = getContextParent();
	const sprite = new Sprite(Texture.EMPTY);
	sprite.anchor.set(0.5);
	sprite.visible = false;
	parent.addToParent(sprite);
	onDestroy(() => sprite.destroy());

	let textures = $state<Texture[] | null>(null);
	$effect(() => {
		const { stem, frames, px } = props;
		let live = true;
		void loadSheet(stem, frames, px).then((f) => {
			if (live) textures = f;
		}, () => {});
		return () => {
			live = false;
		};
	});
	$effect(() => {
		const t = props.t;
		const f = textures;
		const alpha = props.alpha ?? 1;
		sprite.visible = t !== null && !!f && alpha > 0;
		if (t === null || !f) return;
		sprite.texture = f[Math.min(f.length - 1, Math.max(0, Math.round(t * (f.length - 1))))];
		sprite.width = props.size * (props.scaleX ?? 1);
		sprite.height = props.size;
		sprite.x = props.x ?? 0;
		sprite.y = props.y ?? 0;
		sprite.alpha = alpha;
		sprite.tint = props.tint ?? 0xffffff;
		sprite.rotation = props.rotation ?? 0;
	});
</script>
