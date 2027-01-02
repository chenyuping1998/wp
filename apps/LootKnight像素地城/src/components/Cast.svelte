<script lang="ts">
	import { MainContainer } from 'components-layout';

	import { stateModal } from 'state-shared';

	import { getContext } from '../game/context';
	import { hudLayout } from '../game/hudLayout';
	import { barFootprint } from '../game/barFootprint.svelte';
	import { stateGame, housingInkRight, housingInkBottom, type CastCue } from '../game/stateGame.svelte';
	import type { CastAct, CastCueSpec } from '../game/castActs';
	import PixelFigure from './PixelFigure.svelte';

	/**
	 * Side character: the driver in the base game, the rival in both free games
	 * (FG and SFG), as Spine 4.3 rigs (CastSpine.svelte; both drawn facing left,
	 * toward the board, so neither is mirrored — castRig43.CAST_MIRROR). Until the
	 * rival's rig is exported (castRig43 index.json) the free games show no one:
	 * the driver leaves under the MG -> FG cover and is back, with `enter`, under
	 * the FG -> MG one (design/INTERIM.md). They stand in the band RIGHT of the board's frame: clear of the
	 * frame's ink edge (and of the bet bar's right end) by GAP_SHARE, the figure over all
	 * its clips at most BAND_FILL of the band wide (CastSpine) and MAX_HEIGHT of
	 * the screen tall (and never above the screen's top), feet level with the
	 * bottom of the board's frame (Stone 2026-11-15). When the band is
	 * narrower than MIN_BAND canvas px, and in portrait, nothing is drawn. In the
	 * free games the counter (and the SLASH SPIN meter) may stand at the top of
	 * the band: the figure stays under them.
	 */
	const context = getContext();

	const MIN_BAND = 130;
	const MAX_HEIGHT = 0.6; // 2026-11-15: with the band now running to the screen edge, wide screens grew the figure to ~70 % of the height; the sibling stands ~0.52
	/** clear space between the frame's ink and the figure, share of the box width (Stone 2026-11-15: "too close to the board"; the sibling keeps ~3 %) */
	const GAP_SHARE = 0.03;
	/** clear space kept under the free-game counter / meter */
	const HUD_GAP = 12;
	/** screen-width share kept free at the right edge */
	const EDGE_MARGIN = 0.01;

	const who = $derived(stateGame.gameType === 'freegame' ? ('rival' as const) : ('driver' as const));
	const place = $derived.by(() => {
		const main = context.stateLayoutDerived.mainLayout();
		const canvas = context.stateLayoutDerived.canvasSizes();
		// clear of the frame AND of the bet bar's right end (Bounty's figure used to
		// cover the auto / turbo buttons at 1920x1080)
		// (only while the bar reaches up beside the feet: with the board centred the figure stands above it)
		const footCanvas = main.y + (housingInkBottom() - main.height * main.anchor) * main.scale;
		const barBeside = barFootprint.right > 0 && barFootprint.top < footCanvas;
		const barRight = barBeside ? (barFootprint.right - main.x) / main.scale + main.width * main.anchor : 0;
		const inkRight = housingInkRight();
		const left = Math.max(inkRight, barRight) + main.width * GAP_SHARE;
		// the band runs to the SCREEN's right edge, not the game box's (2026-11-15: on screens wider
		// than 16:9 the box stops short of the edge and the figure came out ~38 % of the height, Stone:
		// "the figure on the right is still small"); a small margin keeps the sleeves off the edge
		const right = (canvas.width * (1 - EDGE_MARGIN) - main.x) / main.scale + main.width * main.anchor;
		const band = right - left;
		const bandPx = band * main.scale;
		const portrait = canvas.height > canvas.width;
		const foot = housingInkBottom();
		const hud = hudLayout(context);
		// the counter (and in SFG the meter under it) stands over the band whenever it reaches into it
		// horizontally (2026-11-15: at 1280x720 the counter starts left of the band and the old
		// "counter.x > left" test let the free-game figure's head go behind the meter)
		const hudBox = stateGame.bonusType === 'SFG' ? hud.meter : hud.counter;
		// …and stands above the feet (at 4:3 the HUD goes down to the bar's row, beside the feet: no limit then)
		const overBand = Math.max(hud.counter.x + hud.counter.width, hudBox.x + hudBox.width) > left && hudBox.y + hudBox.height < foot;
		const topLimit = stateGame.gameType === 'freegame' && overBand ? hudBox.y + hudBox.height + HUD_GAP : 0;
		if (portrait) {
			// Review 2026-11-18 (Stone: portrait had an empty street under the board
			// and nothing moving): in portrait the figure stands in the gap between
			// the board's frame and the spin dial, centred, as tall as that gap.
			const boardBottom = housingInkBottom();
			const dialTop = barFootprint.top > 0 ? (barFootprint.top - main.y) / main.scale + main.height * main.anchor : 0;
			const pFoot = dialTop - main.height * 0.004;
			const room = pFoot - boardBottom - main.height * 0.012;
			const pLeft = main.width * 0.12;
			const pRight = main.width * 0.88;
			return {
				show: dialTop > 0 && room * main.scale >= 100,
				left: pLeft,
				right: pRight,
				inkRight: pLeft,
				inkBottom: boardBottom,
				foot: pFoot,
				maxHeight: room,
				// the board's frame is a ceiling: a drawn big reaction (the rival's flag waved high) stays under it
				// (CastSpine counts the drawings' top against topLimit)
				topLimit: boardBottom + main.height * 0.012,
			};
		}
		return { show: bandPx >= MIN_BAND, left, right, inkRight, inkBottom: housingInkBottom(), foot, maxHeight: Math.min(main.height * MAX_HEIGHT, foot - main.height * 0.03), topLimit };
	});

	// 12-25: what each cue plays is castActs.ts; `at` is the moment its key belongs on (a beat), `then` what follows it
	// 12-26: a list is taken in turn. The boss is on the other side: what the player wins is his loss, and it shows
	type Acting = Record<CastCue, CastAct | readonly CastAct[]>;
	const ACT: Record<'driver' | 'rival', Acting> = {
		driver: {
			idle: 'rest', watchEnd: 'rest', enter: 'show', watch: 'watch', teaseLost: 'sigh', winSmall: 'cut', winBig: ['jump', 'boast'],
			dash: 'charge', duel: 'startle', duelWon: 'charge', duelLost: 'dread', nothing: 'scoff',
		},
		rival: {
			idle: 'rest', watchEnd: 'rest', enter: 'show', watch: 'watch', teaseLost: 'scoff', winSmall: 'cut', winBig: ['fume', 'boast', 'jump'],
			dash: 'charge', duel: 'startle', duelWon: 'dread', duelLost: 'boast', nothing: 'scoff',
		},
	};
	const actOf = (kind: CastCue, turn: number): CastAct => {
		const act = ACT[who][kind];
		return typeof act === 'string' ? act : act[turn % act.length];
	};
	/**
	 * One art pixel of the figure is a whole number of device pixels, like every other dot on the screen (12-26, after
	 * "low quality asset": at 2.7 of them, some of its pixels came out 2 wide and some 3). Under three the step would
	 * cost too much height, and the screen is a phone's.
	 */
	const GRID = { w: 112, h: 160 } as const; // PixelFigure's idle grid
	const figureHeight = $derived.by(() => {
		const scale = context.stateLayoutDerived.mainLayout().scale * (typeof devicePixelRatio === 'number' ? devicePixelRatio : 1);
		const dot = Math.min(Math.min(place.maxHeight, place.foot - place.topLimit) / GRID.h, (place.right - place.left) / GRID.w) * scale;
		const whole = dot >= 3 ? Math.floor(dot + 0.15) : dot;
		return (whole / scale) * GRID.h;
	});
	/** the figure steps in once the transition's cover has cleared */
	const held = $derived(stateGame.castReaction.kind === 'enter' && stateGame.sceneCovered);
	const acts = $derived.by((): CastCueSpec[] => {
		if (held) return [{ act: 'rest' }];
		const { kind, at, quick, then, turn = 0 } = stateGame.castReaction;
		return [{ act: actOf(kind, turn), at, quick }, ...(then ? [{ act: actOf(then.kind, turn), at: then.at, quick }] : [])];
	});

	// 2027-01-01: nobody has pressed anything for a while: a remark to himself, three at most, further and further apart
	const IDLE_TALK_MS = [24000, 55000, 110000];
	const alone = $derived(place.show && !stateGame.featureSplashShow && !context.stateLayout.showLoadingScreen && !stateModal.modal && context.stateXstateDerived.isIdle());
	$effect(() => {
		if (!alone) return;
		const timers = IDLE_TALK_MS.map((ms) =>
			setTimeout(() => document.visibilityState === 'visible' && context.eventEmitter.broadcast({ type: 'soundVoice', cue: 'idle' }), ms),
		);
		return () => timers.forEach(clearTimeout);
	});
</script>

<MainContainer>
	{#if place.show && !stateGame.featureSplashShow}
		{#key who}
		<PixelFigure
			{who}
			x={(place.left + place.right) / 2}
			y={place.foot}
			height={figureHeight}
			{acts}
			seq={held ? -1 : stateGame.castReaction.seq}
			fx
		/>
		{/key}
	{/if}
</MainContainer>
