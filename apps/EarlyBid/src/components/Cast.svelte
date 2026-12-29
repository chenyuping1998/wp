<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { Container, Rectangle, Sprite } from 'pixi-svelte';

	import { CAST_SHAPE, castPlacement } from '../game/castPlacement';
	import { CAST_RIGS } from '../game/castRigs';
	import { getContext } from '../game/context';
	import { canvasToMain, housingRect, portraitBand } from '../game/cornerLogo';
	import { seatShow } from '../game/seatShow.svelte';
	import CastRig from './CastRig.svelte';

	/**
	 * The figure right of the board, facing it: the pelican auctioneer in the main game, the swan in the free spins and the
	 * sale. The rigs are listed in game/castRigs.ts. Both take their cues
	 * from stateGame.castReaction (game/castActs.ts) and stand where game/castPlacement.ts says.
	 */
	const context = getContext();
	const who = $derived(context.stateGame.scene === 'mg' ? 'auctioneer' : 'swan');
	const files = $derived(CAST_RIGS[who]);
	const shape = $derived(files ? CAST_SHAPE[who] : CAST_SHAPE.placeholder);

	/** portrait: this much of the figure, from the crown down, shows above the housing */
	const BUST = 0.62;

	/** the auctioneer goes dark with the room when all eyes are on seat 1 */
	const tint = $derived.by(() => {
		if (context.stateGame.scene !== 'mg') return 0xffffff;
		const c = Math.round(255 * (1 - 0.5 * seatShow.quiet));
		return (c << 16) | (c << 8) | c;
	});

	const portrait = $derived(portraitBand(context));
	const stand = $derived(castPlacement(context, shape));
	/** portrait: head and shoulders in the right half of the strip, cut by the housing below it */
	const bust = $derived.by(() => {
		if (!portrait) return null;
		const unit = context.stateLayoutDerived.mainLayout().scale;
		const height = (portrait.bottom - portrait.top) / BUST;
		const at = canvasToMain(context, portrait.width * 0.75, portrait.top + height);
		const scale = height / unit / shape.height;
		// from the middle of the right half to the logo's half
		return { ...at, height: height / unit, scale, leftRoom: (portrait.width * 0.25) / unit };
	});
</script>

{#snippet figure(at: { height: number; scale: number; leftRoom: number })}
	{#if files}
		{#key who}
			<CastRig {who} {files} scale={at.scale} room={at.leftRoom / at.scale} {tint} />
		{/key}
	{/if}
{/snippet}

<!-- off the stage while a full-screen moment has its own figure (Host.svelte) -->
{#if !context.stateGame.featureSplashShow && !context.stateGame.winCovers}
	{#if bust}
		<!-- cut at the housing's top edge: it stands behind the reels, and still over the dark of the swan's beat -->
		<Container>
			<Rectangle isMask x={0} y={0} width={context.stateLayoutDerived.canvasSizes().width} height={housingRect(context).top + 2} />
			<MainContainer>
				<Container x={bust.x} y={bust.y}>{@render figure(bust)}</Container>
			</MainContainer>
		</Container>
	{:else if stand.hasSideBand}
		<MainContainer standard>
			<Container x={stand.x} y={stand.groundY}>{@render figure(stand)}</Container>
		</MainContainer>
	{/if}
{/if}
