<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { hudLayout } from '../game/hudLayout';
	import { barFootprint } from '../game/barFootprint.svelte';
	import { stateGame, housingInkLeft, housingInkRight, housingInkBottom, housingInkTop } from '../game/stateGame.svelte';
	import { heroPick, openHeroPick } from '../game/heroPick.svelte';
	import { fight } from '../game/fight.svelte';
	import { FIGHTER_ART, FIGHTER_OF_PICK, FIGURE_CANVAS, OPPONENT_ART, isChallenger } from '../game/fightRules';
	import { OPPONENT_CANVAS, opponentArtOf } from '../game/fighterSheets';
	import FightFigure from './FightFigure.svelte';
	import FightHud from './FightHud.svelte';

	/**
	 * KO Arcade's figures (SPEC §6, animation brief §1):
	 *   LEFT of the board: the player's fighter, facing right, in the base game and the free games;
	 *   RIGHT of the board (free games only): the opponent facing left, the fight HUD above it.
	 * Each band runs from the frame's ink edge (clear by GAP_SHARE, and clear of the bet bar's end where the bar
	 * reaches up beside the feet) to the screen edge; feet level with the bottom of the frame. In portrait both stand
	 * in the gap between the frame and the spin dial, fighter left, opponent right.
	 * Stand-in art (FightFigure.svelte) until the drawn frames arrive.
	 */
	const context = getContext();

	const MIN_BAND = 130;
	const MAX_HEIGHT = 0.58;
	const GAP_SHARE = 0.025;
	const HUD_GAP = 12;
	const EDGE_MARGIN = 0.01;
	/** the HUD's height as a share of its width (FightHud: name, bar, fists, plate) */
	const HUD_ASPECT = 0.55;   // 12-18 batch 3: plate 20 + bar 8 + fists / multiplier plate 36 = 66 of 120 art px

	type Band = { show: boolean; left: number; right: number; foot: number; maxHeight: number; topLimit: number };

	const main = $derived(context.stateLayoutDerived.mainLayout());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const toMainX = (cx: number) => (cx - main.x) / main.scale + main.width * main.anchor;
	const toMainY = (cy: number) => (cy - main.y) / main.scale + main.height * main.anchor;

	const bands = $derived.by((): { fighter: Band; opponent: Band } => {
		const foot = housingInkBottom();
		const free = stateGame.gameType === 'freegame';
		if (portrait) {
			const boardBottom = foot;
			const dialTop = barFootprint.top > 0 ? toMainY(barFootprint.top) : 0;
			const pFoot = dialTop - main.height * 0.004;
			const room = pFoot - boardBottom - main.height * 0.012;
			const show = dialTop > 0 && room * main.scale >= 100;
			const mid = main.width / 2;
			const half = (main.width * 0.76) / 2;
			const common = { foot: pFoot, maxHeight: room, topLimit: boardBottom + main.height * 0.012 };
			return {
				fighter: { show, left: free ? mid - half : mid - half / 2, right: free ? mid : mid + half / 2, ...common },
				opponent: { show: show && free, left: mid, right: mid + half, ...common },
			};
		}
		const footCanvas = main.y + (foot - main.height * main.anchor) * main.scale;
		const barBeside = barFootprint.right > 0 && barFootprint.top < footCanvas;
		const hud = hudLayout(context);
		const hudBox = hud.counter;
		// RIGHT band (opponent): ink edge .. screen edge, clear of the bar's right end
		const barRight = barBeside ? toMainX(barFootprint.right) : 0;
		const rLeft = Math.max(housingInkRight(), barRight) + main.width * GAP_SHARE;
		const rRight = toMainX(canvas.width * (1 - EDGE_MARGIN));
		// LEFT band (fighter): screen edge .. ink edge, clear of the bar's left end (the buy tile hides in the free games)
		const barLeftCanvas = free ? barFootprint.left : barFootprint.leftWithBuy;
		const barLeft = barBeside && barLeftCanvas > 0 ? toMainX(barLeftCanvas) : Infinity;
		const lRight = Math.min(housingInkLeft(), barLeft) - main.width * GAP_SHARE;
		const lLeft = toMainX(canvas.width * EDGE_MARGIN);
		const overR = hudBox.x + hudBox.width > rLeft && hudBox.y + hudBox.height < foot;
		const overL = hudBox.x < lRight && hudBox.y + hudBox.height < foot;
		const top = (over: boolean) => (free && over ? hudBox.y + hudBox.height + HUD_GAP : 0);
		const maxHeight = Math.min(main.height * MAX_HEIGHT, foot - main.height * 0.03);
		return {
			fighter: { show: (lRight - lLeft) * main.scale >= MIN_BAND, left: lLeft, right: lRight, foot, maxHeight, topLimit: top(overL) },
			opponent: { show: free && (rRight - rLeft) * main.scale >= MIN_BAND, left: rLeft, right: rRight, foot, maxHeight, topLimit: top(overR) },
		};
	});

	const fighterId = $derived(FIGHTER_OF_PICK[heroPick.hero]);
	const idle = $derived(context.stateXstateDerived.isIdle() && stateGame.gameType !== 'freegame');
	const hidden = $derived(stateGame.featureSplashShow);

	/** the fighter's height: the band's room, and narrow bands keep the 160 px canvas inside the band */
	const fighterH = $derived.by(() => {
		const b = bands.fighter;
		const byWidth = ((b.right - b.left) / FIGURE_CANVAS.fighter.size) * FIGURE_CANVAS.fighter.foot;
		return Math.min(b.maxHeight, b.foot - b.topLimit, byWidth);
	});
	/**
	 * 12-19 上機回饋: the opponent's HUD (name, HP bar, fists, multiplier) sits at the TOP of the right band, and the
	 * opponent stands under it at the fighter's own pixel scale (the fighter and the four regulars are all 150 art
	 * px tall, so they read the same size; the boss, drawn 230 px, stands a head taller), shrunk only if the room
	 * under the HUD or the band's width runs out.
	 */
	const hudW = $derived(Math.min((bands.opponent.right - bands.opponent.left) * 0.92, main.width * 0.3));
	const hudH = $derived(hudW * HUD_ASPECT);
	const oppArt = $derived(opponentArtOf(fight.opponent));
	const oppCanvas = $derived(OPPONENT_CANVAS[oppArt]);
	// landscape: the HUD at the screen's top; portrait (the strip under the board): the HUD right over the opponent
	const landscapeHudTop = $derived(Math.max(toMainY(canvas.height * 0.015), bands.opponent.topLimit));
	const oppScale = $derived.by(() => {
		const b = bands.opponent;
		const room = portrait ? b.maxHeight - hudH - HUD_GAP : b.foot - (landscapeHudTop + hudH + HUD_GAP);
		return Math.max(0, Math.min(fighterH / FIGURE_CANVAS.fighter.foot, room / oppCanvas.foot, (b.right - b.left) / oppCanvas.size));
	});
	const oppHeight = $derived(oppScale * oppCanvas.foot);
	const hudTop = $derived(portrait ? bands.opponent.foot - oppHeight - hudH - HUD_GAP : landscapeHudTop);
	// challengers (past the boss): the first four again, stronger colour (美術需求單 §3)
	const CHALLENGER_TINT = [0xffb8a8, 0xc8c0ff, 0xffc8f0, 0xb8f0ff];
	const oppRecolour = $derived(isChallenger(fight.opponent) ? CHALLENGER_TINT[(fight.opponent - 5) % 4] : undefined);

	// the fist the punches leave from (HeroStage ② 飛行): chest high, at the front of the fighter
	$effect(() => {
		const b = bands.fighter;
		const x = (b.left + b.right) / 2;
		stateGame.castHand = { x: x + fighterH * 0.3, y: b.foot - fighterH * 0.62, show: b.show && !hidden };
	});

	const boardMid = $derived({ x: (housingInkLeft() + housingInkRight()) / 2, y: (housingInkTop() + housingInkBottom()) / 2 });
	const boardW = $derived(housingInkRight() - housingInkLeft());
</script>

<MainContainer>
	{#if bands.fighter.show && !hidden}
		<FightFigure
			role="fighter"
			art={FIGHTER_ART[fighterId]}
			fighter={fighterId}
			low={portrait}
			x={(bands.fighter.left + bands.fighter.right) / 2}
			y={bands.fighter.foot}
			canvas={FIGURE_CANVAS.fighter.size}
			foot={FIGURE_CANVAS.fighter.foot}
			height={fighterH}
			mainScale={main.scale}
			toward={1}
			cue={stateGame.castReaction.kind}
			cueSeq={stateGame.castReaction.seq}
			rate={stateBet.isTurbo ? 2 : 1}
			ontap={idle ? openHeroPick : undefined}
		/>
	{/if}
	{#if bands.opponent.show && fight.show && !hidden}
		<FightFigure
			role="opponent"
			art={OPPONENT_ART}
			opponent={oppArt}
			recolour={oppRecolour}
			x={(bands.opponent.left + bands.opponent.right) / 2}
			y={bands.opponent.foot}
			canvas={oppCanvas.size}
			foot={oppCanvas.foot}
			height={oppHeight}
			mainScale={main.scale}
			toward={-1}
			rate={stateBet.isTurbo ? 2 : 1}
			hitSeq={fight.hitSeq}
			hitStrong={fight.hitStrong}
			koSeq={fight.koSeq}
			enterSeq={fight.enterSeq}
		/>
		<FightHud
			x={(bands.opponent.left + bands.opponent.right) / 2}
			y={hudTop}
			width={hudW}
			mainScale={main.scale}
		/>
	{:else if fight.show && !hidden}
		<!-- no room beside the board (narrow screens): the HUD sits over the board's top edge -->
		<FightHud x={boardMid.x} y={housingInkTop() - boardW * 0.3 * HUD_ASPECT - HUD_GAP} width={boardW * 0.6} mainScale={main.scale} />
	{/if}
</MainContainer>
