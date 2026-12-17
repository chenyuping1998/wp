<script lang="ts">
	import { Rectangle, Sprite } from 'pixi-svelte';
	import ClubProps from './ClubProps.svelte';
	import { FadeContainer } from 'components-pixi';
	import { SECOND } from 'constants-shared/time';

	import { BOARD_FRAME_SCALE } from '../game/constants';
	import { getContext } from '../game/context';
	import { BG_CANVAS } from '../game/meshWin/bgProps';
	import StageSpotlight from './StageSpotlight.svelte';

	const context = getContext();
	const showBaseBackground = $derived(context.stateGame.gameType === 'basegame');
	const showFeatureBackground = $derived(context.stateGame.gameType === 'freegame');

	const viewport = $derived(context.stateLayoutDerived.canvasSizes());
	const plate = $derived.by(() => {
		const [artWidth, artHeight] = BG_CANVAS;
		const { width, height } = viewport;
		const scale = Math.max(width / artWidth, height / artHeight) * 1.06;
		const w = artWidth * scale;
		const h = artHeight * scale;
		return {
			width: w,
			height: h,
			x: (width - w) / 2,
			y: (height - h) / 2,
		};
	});

	// On narrow screens the housing can span the canvas. Use its exposed outer
	// corners above and below it while keeping the central strip clear.
	const edges = $derived.by(() => {
		const layout = context.stateLayoutDerived.mainLayout();
		const board = context.stateGameDerived.boardLayout();
		const scale = board.scale * layout.scale * BOARD_FRAME_SCALE;
		const gutter = Math.max(0, (viewport.width - board.width * scale) / 2);
		const width = Math.max(gutter, Math.min(144, viewport.width * 0.20));
		const centerY = (board.y - layout.height / 2) * layout.scale + viewport.height / 2;
		const halfHeight = board.height * scale / 2;
		const top = Math.min(viewport.height, Math.max(0, centerY - halfHeight));
		const bottom = Math.min(viewport.height, Math.max(0, centerY + halfHeight));
		const left = [
			{ x: 0, y: 0, width: gutter, height: viewport.height },
			{ x: gutter, y: 0, width: width - gutter, height: top },
			{ x: gutter, y: bottom, width: width - gutter, height: viewport.height - bottom },
		].filter((rect) => rect.width >= 1 && rect.height >= 1);
		const right = left.map((rect) => ({ ...rect, x: viewport.width - rect.x - rect.width }));
		return { width, gutter, top, left, right };
	});
</script>

<!-- paper colour under everything, so a crop edge is never black -->
<Rectangle {...viewport} backgroundColor={0xf3e9d2} zIndex={-3} />

<FadeContainer show={showBaseBackground} duration={SECOND} zIndex={-2}>
	<Sprite key="gbBgBase" {...plate} />
	<!-- the redrawn club (2026-12-12): the props that move, on the clean plate -->
	<ClubProps {...plate} />
</FadeContainer>

<FadeContainer show={showFeatureBackground} duration={SECOND} zIndex={-1}>
	<Sprite key="gbBgFeature" {...plate} />
	<ClubProps {...plate} feature />
</FadeContainer>

<StageSpotlight {plate} {viewport} {edges} />
