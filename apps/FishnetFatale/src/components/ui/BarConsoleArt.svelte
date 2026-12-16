<script lang="ts">
	/**
	 * Review 2026-11-19 (4.0/9, "Poor bet UI bar"): the console was a flat charcoal round-rect while the painted
	 * obsidian console (dragonArt/bar_strip.webp: turquoise mosaic band, gold rim, step-fret ends; gen-order-1112)
	 * sat loaded and unused. This draws that art as a nine-slice over the panel's box, the fret ends and the rims
	 * at their painted proportions, only the middle stretched.
	 *
	 * Mounted inside its own pixi-svelte <Container> in MummyBar, so it keeps the console's place in the
	 * draw order (a child added later to the bar's root would land on top of the readouts).
	 */
	import { onDestroy } from 'svelte';
	import { getContextParent } from 'pixi-svelte';
	import { NineSliceSprite, type Texture } from 'pixi.js';
	import { getContext } from '../../game/context';

	type Props = { x: number; y: number; w: number; h: number };
	const props: Props = $props();
	const context = getContext(), parent = getContextParent();
	// the painted strip is 2048x370: fret ends ~210 px, mosaic band + gold rim ~92 px on top, stone lip ~70 px below
	const SLICE = { left: 210, right: 210, top: 92, bottom: 70 };
	// how tall the strip is drawn (art px) for the panel's height: the dark well then holds the readouts
	const ART_HEIGHT = 300;
	// the art's mosaic band and lip sit outside the panel's box so the readouts keep the whole box
	const OUT = { x: 0.012, top: 0.13, bottom: 0.12 };
	let sprite = $state.raw<NineSliceSprite | undefined>();
	$effect(() => {
		const texture = context.stateApp.loadedAssets?.mgUiBarStrip as Texture | undefined;
		if (sprite || !texture) return;
		sprite = new NineSliceSprite({ texture, leftWidth: SLICE.left, rightWidth: SLICE.right, topHeight: SLICE.top, bottomHeight: SLICE.bottom });
		sprite.label = 'Fishnet Fatale / bar console (bar_strip.png)'; sprite.eventMode = 'none';
		parent.parent.addChild(sprite);
	});
	$effect(() => {
		if (!sprite) return;
		const h = props.h * (1 + OUT.top + OUT.bottom), w = props.w * (1 + 2 * OUT.x);
		const k = h / ART_HEIGHT;
		sprite.scale.set(k);
		sprite.width = w / k; sprite.height = ART_HEIGHT;
		sprite.position.set(props.x - props.w * OUT.x, props.y - props.h * OUT.top);
	});
	onDestroy(() => { sprite?.destroy(); sprite = undefined; });
</script>
