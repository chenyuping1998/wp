<script lang="ts">
	import { MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import { barFootprint } from '../game/barFootprint.svelte';
	import { CREW_STAND, CREW_WIDTH } from '../game/crewSheets';
	import { heroPick, openHeroPick } from '../game/heroPick.svelte';
	import { housingInkBottom, housingInkLeft, housingInkRight, stateGame } from '../game/stateGame.svelte';
	import CrewFigure from './CrewFigure.svelte';
	import WolfFigure from './WolfFigure.svelte';

	/**
	 * The picked pig stands LEFT of the board and looks at it, the wolf RIGHT of it, in both games: between them the
	 * houses. Feet a little under the frame's bottom edge. In portrait both stand in the gap under the board. A tap on
	 * the pig between rounds reopens the pick cards.
	 */
	const context = getContext();

	/** under this many canvas px of band nothing is drawn */
	const MIN_BAND = 90;
	/** figure's standing height at most, share of the game box */
	const MAX_HEIGHT = 0.5;
	/** acts may reach this far over the frame's edge (a hand), in art px */
	const OVERLAP = 14;

	const idle = $derived(context.stateXstateDerived.isIdle() && stateGame.gameType !== 'freegame');
	const place = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout();
		const canvas = context.stateLayoutDerived.canvasSizes();
		const toMainX = (x: number) => (x - main.x) / main.scale + main.width * main.anchor;
		const toMainY = (y: number) => (y - main.y) / main.scale + main.height * main.anchor;
		const boardBottom = housingInkBottom();
		if (canvas.height > canvas.width) {
			const foot = barFootprint.top > 0 ? toMainY(barFootprint.top) - main.height * 0.006 : 0;
			const room = foot - boardBottom - main.height * 0.012;
			return {
				show: barFootprint.top > 0 && room * main.scale >= 80,
				x: main.width * 0.27,
				wolfX: main.width * 0.73,
				foot,
				// the raised hands of the big-win drawings go up 22 art px over the head
				height: room * (CREW_STAND / (CREW_STAND + 30)),
				low: true,
			};
		}
		const edgeL = toMainX(canvas.width * 0.005);
		const edgeR = toMainX(canvas.width * 0.995);
		const bandL = housingInkLeft() - edgeL;
		const bandR = edgeR - housingInkRight();
		const ceiling = toMainY(0);
		const foot = Math.min(boardBottom, toMainY(canvas.height * 0.97));
		const size = (band: number) => Math.min((main.height * MAX_HEIGHT) / CREW_STAND, band / (CREW_WIDTH - OVERLAP), (foot - ceiling) / (CREW_STAND + 30));
		// one scale for both, so an art px is the same size on either side
		const perDot = Math.min(size(bandL), size(bandR));
		// the wolf's feet left of the spin tile
		const clear = barFootprint.right > 0 ? toMainX(barFootprint.right - 6) - perDot * 44 : Infinity;
		return {
			show: Math.min(bandL, bandR) * main.scale >= MIN_BAND && perDot > 0,
			x: housingInkLeft() - bandL * 0.42,
			wolfX: Math.min(housingInkRight() + bandR * 0.52, Math.max(clear, housingInkRight() + perDot * 52)),
			foot,
			height: perDot * CREW_STAND,
			low: foot - perDot * (CREW_STAND + 24) < ceiling,
		};
	});
</script>

<MainContainer>
	{#if place.show && !stateGame.featureSplashShow}
		<CrewFigure
			hero={heroPick.hero}
			x={place.x}
			y={place.foot}
			height={place.height}
			pixelScale={context.stateLayoutDerived.mainLayout().scale}
			cue={stateGame.castReaction.kind}
			seq={stateGame.castReaction.seq}
			low={place.low}
			lead
			ontap={idle ? openHeroPick : undefined}
		/>
		<WolfFigure
			x={place.wolfX}
			y={place.foot}
			height={(place.height * 176) / CREW_STAND}
			pixelScale={context.stateLayoutDerived.mainLayout().scale}
			act={stateGame.wolf.act}
			seconds={stateGame.wolf.seconds}
			seq={stateGame.wolf.seq}
		/>
	{/if}
</MainContainer>
