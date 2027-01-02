<script lang="ts" module>
	import { handheldTexture } from '../game/handheldAssets';
	import { Assets, Rectangle, Texture } from 'pixi.js';

	/**
	 * The conversion's colour change (2026-11-23, replacing the 3-D turn): Blender
	 * renders of each person card turning to its gold WILD in place
	 * (wp/tools/blender-fx/render_card_morph.py → pack_card_flip.py --morph), v2
	 * (2026-11-25, metal forming, raised molten front) 30 frames on a 6×5 atlas of 256 px cells, each frame COVER cells across with the
	 * card centred. The first frame is the flat person card at its board size, the
	 * last the flat WILD at its own.
	 */
	export const FLIP_FRAMES = 30;
	export const FLIP_COVER = 1.4;
	const COLS = 6;
	const PX = 256;
	const cache = new Map<string, Promise<Texture[]>>();
	export const loadFlip = (person: string): Promise<Texture[]> => {
		let p = cache.get(person);
		if (!p) {
			p = Assets.load<Texture>(handheldTexture(`${import.meta.env.BASE_URL}assets/sprites/wildAlchemyFx/cardmorph_${person}.webp`)).then((atlas) =>
				Array.from({ length: FLIP_FRAMES }, (_, f) => new Texture({ source: atlas.source, frame: new Rectangle((f % COLS) * PX, Math.floor(f / COLS) * PX, PX, PX) })),
			);
			cache.set(person, p);
		}
		return p;
	};
</script>

<script lang="ts">
	import { onDestroy } from 'svelte';
	import { Sprite } from 'pixi.js';
	import { getContextParent } from 'pixi-svelte';
	import { SYMBOL_SIZE } from '../game/constants';

	type Props = {
		/** h1..h4: whose card turns */
		person: string;
		/** block size in cells */
		size: number;
		/** 0..1 through the turn; null hides it */
		t: number | null;
		/** offset of the block centre from the parent's origin, px */
		y?: number;
	};
	const props: Props = $props();
	const parent = getContextParent();
	const sprite = new Sprite(Texture.EMPTY);
	sprite.anchor.set(0.5);
	sprite.visible = false;
	parent.addToParent(sprite);
	onDestroy(() => sprite.destroy());

	let frames = $state<Texture[] | null>(null);
	$effect(() => {
		const person = props.person;
		let live = true;
		void loadFlip(person).then((f) => {
			if (live) frames = f;
		});
		return () => {
			live = false;
		};
	});
	$effect(() => {
		const t = props.t;
		const f = frames;
		sprite.visible = t !== null && !!f;
		if (t === null || !f) return;
		sprite.texture = f[Math.min(FLIP_FRAMES - 1, Math.max(0, Math.round(t * (FLIP_FRAMES - 1))))];
		const px = FLIP_COVER * SYMBOL_SIZE * props.size;
		sprite.width = px;
		sprite.height = px;
		sprite.y = props.y ?? 0;
	});
</script>
