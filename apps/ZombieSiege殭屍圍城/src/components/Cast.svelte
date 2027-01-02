<script lang="ts">
	import { MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import { barFootprint } from '../game/barFootprint.svelte';
	import { CREW_STAND, CREW_WIDTH } from '../game/crewSheets';
	import { landscapeLogoBox } from '../game/cornerLogo';
	import { heroPick, openHeroPick } from '../game/heroPick.svelte';
	import { housingInkBottom, housingInkLeft, stateGame } from '../game/stateGame.svelte';
	import CrewFigure from './CrewFigure.svelte';

	/**
	 * The picked survivor stands LEFT of the board and fires across it (all the art faces right), in both games. Feet a
	 * little under the frame's bottom edge, on the roof; the widest act fits between
	 * the screen's edge and the frame. In portrait the figure stands in the gap under the board. A tap between rounds
	 * reopens the pick cards.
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
		const left = toMainX(canvas.width * 0.005);
		const right = housingInkLeft();
		const band = right - left;
		const logo = landscapeLogoBox(context);
		const ceiling = logo && stateGame.gameType !== 'freegame' ? toMainY(logo.y + logo.height / 2) : toMainY(0);
		const foot = Math.min(boardBottom, toMainY(canvas.height * 0.97));
		const perDot = Math.min((main.height * MAX_HEIGHT) / CREW_STAND, band / (CREW_WIDTH - OVERLAP), (foot - ceiling) / (CREW_STAND + 4));
		// both feet right of the buy tile (the standing legs span 30 dots each side), the gun no further than the frame
		const clear = barFootprint.left > 0 ? toMainX(barFootprint.left + 6) + perDot * 30 : 0;
		return {
			show: band * main.scale >= MIN_BAND && perDot > 0,
			x: Math.max(left + band * 0.48, Math.min(clear, right - perDot * 46)),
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
