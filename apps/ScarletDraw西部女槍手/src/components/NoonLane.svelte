<script lang="ts">
	// The strap harness of the High Noon Respin round one held reel, cut from play/noon_lane.webp (400 x 755): the two
	// straps run the height of the reel whatever its size, the hat hangs over the top and the holster under the foot.
	import { Rectangle, Texture } from 'pixi.js';
	import { onDestroy } from 'svelte';
	import { BaseSprite, Container, getContextApp } from 'pixi-svelte';

	const props: { x: number; y: number; cell: number; height: number; alpha: number; swing?: number } = $props();
	const app = getContextApp();
	const sheet = app.stateApp.loadedAssets?.sdNoonLane as Texture | undefined;
	const cut = (x: number, y: number, w: number, h: number) => sheet ? new Texture({ source: sheet.source, frame: new Rectangle(x, y, w, h) }) : Texture.EMPTY;
	const strapL = cut(58, 165, 54, 350), strapR = cut(285, 165, 54, 350), head = cut(0, 0, 400, 150), foot = cut(0, 535, 400, 220);
	onDestroy(() => { if (sheet) for (const t of [strapL, strapR, head, foot]) t.destroy(false); });
	const S = $derived(props.cell);
</script>

<Container x={props.x} y={props.y} alpha={props.alpha} eventMode="none">
	<BaseSprite texture={strapL} anchor={{ x: 0.5, y: 0 }} x={-S * 0.5} y={-S * 0.06} width={S * 0.19} height={props.height + S * 0.12} />
	<BaseSprite texture={strapR} anchor={{ x: 0.5, y: 0 }} x={S * 0.5} y={-S * 0.06} width={S * 0.19} height={props.height + S * 0.12} />
	<BaseSprite texture={head} anchor={{ x: 0.5, y: 0.72 }} rotation={-0.55 * (props.swing ?? 0)} width={S * 1.5} height={S * 0.5625} />
	<BaseSprite texture={foot} anchor={{ x: 0.5, y: 0.2 }} y={props.height} rotation={props.swing ?? 0} width={S * 1.3} height={S * 0.715} />
</Container>
