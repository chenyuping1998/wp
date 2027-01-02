<script lang="ts">
	import { MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import { barFootprint } from '../game/barFootprint.svelte';
	import { CREW_STAND, CREW_WIDTH } from '../game/crewSheets';
	import { heroPick, openHeroPick } from '../game/heroPick.svelte';
	import { housingInkBottom, housingInkRight, stateGame } from '../game/stateGame.svelte';
	import CrewFigure from './CrewFigure.svelte';

	/**
	 * The picked pilot stands RIGHT of the board and orders the robot across it (all the art faces left), in both games.
	 * Feet a little under the frame's bottom edge, on the dock; the widest act fits between the frame and the screen's
	 * edge, above the spin tile. In portrait the figure stands in the gap under the board. A tap between rounds reopens
	 * the pick cards.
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
				x: main.width * 0.5,
				foot,
				// the raised hands of the big-win drawings go up 22 art px over the head
				height: room * (CREW_STAND / (CREW_STAND + 4)),
				low: true,
			};
		}
		const left = housingInkRight();
		const right = toMainX(canvas.width * 0.995);
		const band = right - left;
		const ceiling = toMainY(0);
		const foot = Math.min(boardBottom, toMainY(canvas.height * 0.97));
		const perDot = Math.min((main.height * MAX_HEIGHT) / CREW_STAND, band / (CREW_WIDTH - OVERLAP), (foot - ceiling) / (CREW_STAND + 4));
		// both feet left of the spin tile (the standing legs span 30 dots each side), the arm no further than the frame
		const clear = barFootprint.right > 0 ? toMainX(barFootprint.right - 6) - perDot * 30 : Infinity;
		return {
			show: band * main.scale >= MIN_BAND && perDot > 0,
			x: Math.min(right - band * 0.48, Math.max(clear, left + perDot * 46)),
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
	{/if}
</MainContainer>
