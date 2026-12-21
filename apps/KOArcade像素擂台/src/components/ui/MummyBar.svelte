<script lang="ts">
	// THE BET BAR, v3 (game-reskin house-rules D2: 「以後 UI 都先預設那樣」, Stone
	// 2026-11-11 「UI換成新版」 for Wild Alchemy). The connected floating console of
	// the 2026-11-07 reference capture, measured at 1920x1080 (tables in
	// ./mummyBarGeometry.ts):
	//
	//   buy tile      174 x 172, rim, 22 corner, left
	//   console       x 200..1528 of a 1528-wide group, 142 tall, 16 corner
	//   menu          three 68 x 10 bars at x 264
	//   balance       caption over value from x 324; the win amount appears
	//                 beside it while a win is showing
	//   bet box       164 x 110, caption / value / a level track under it
	//   up / down     56-wide chevrons at x 1152, 28 above / below the centre
	//   spin          r 96 roundel, centre 1314 — overhangs the console
	//   auto / turbo  r 34 discs stacked at x 1462
	//
	// Ported from Dragon Tide's copy (wp-dragon 80395e5e), which carries Hypno
	// Monkey's template fixes (house-rules D2 items 1-8, 11): the click-catcher is
	// mounted for good (item 1), hover warms a control instead of greying it
	// (item 3), Spin stays pressable when the balance is short so the player is
	// told why (item 4), the menu's speaker is drawn and its panel opaque (item 5),
	// the group stands on the SCREEN's floor (item 6), WIN starts past the wider of
	// BALANCE's caption and amount and the portrait pop-ups are 1.6x (item 7), ∞
	// is drawn (item 8), and a replay keeps this bar (item 11).
	//
	// Wild Alchemy's own (2026-11-11):
	//   · dress: the manuscript palette (game/palette.ts) — a sepia console with an
	//     ochre rule, a verdigris-edged BET box, the parchment buy tile with its
	//     vermilion inner line (the buy plate's frame), bone discs, the
	//     illuminated roundel (hud/spin_plate.png) as Spin, the HUD's own
	//     drawn icons in the menu panel, Saira as the bar face (the game's face).
	//   · the buy tile's glyph is this game's chequered flag (game/buyIcon.ts, item 10).
	//   · the board keeps its size, so the group is FITTED into what the housing and
	//     the side figure leave free (mummyBarGeometry.barGroup keep-out zones);
	//     the pop-ups are drawn back up by the same factor so they keep their size.
	//   · one turbo tier (this tree has no turbo 2), so item 2 has nothing to draw.
	//   · the shared Auto Spin panel (Shift+A shortcut) is redirected to this bar's
	//     own rounds panel, so the game has one autoplay and no stop conditions it
	//     does not offer on the bar.
	//   · every word on the bar in the player's language (Arabic as one RTL run).
	import { Tween } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	import NineSlice from '../NineSlice.svelte';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Graphics, Rectangle, Sprite, Text, REM, getContextApp } from 'pixi-svelte';
	import { CanvasTextMetrics, Circle, TextStyle, type Graphics as PixiGraphics, type FederatedPointerEvent } from 'pixi.js';
	import {
		stateBet,
		stateBetDerived,
		stateConfig,
		stateModal,
		stateReplay,
		stateSound,
		stateUi,
		stateI18nDerived,
		AUTO_SPINS_TEXT_OPTION_MAP,
		type AutoSpinsText,
	} from 'state-shared';
	import { numberToCurrencyString, bookEventAmountToCountUpString } from 'utils-shared/amount';
	import {
		ButtonBetProvider,
		createBetRepeat,
		markBetChanged,
		i18nDerived,
		uiTheme,
		type LayoutUiProps,
	} from 'components-ui-pixi';

	import { getContext } from '../../game/context';
	import { BAR_LABEL_FONT } from '../../game/fonts';
	import { heroPick, heroPickUi, openHeroPick } from '../../game/heroPick.svelte';
	import { barFootprint } from '../../game/barFootprint.svelte';
	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import { castTopStd, housingRect, landscapeLogoBox } from '../../game/cornerLogo';
	import { canvasLine, gameText } from '../../game/i18nText';
	import {
		BONE,
		GOLD,
		GOLD_DARK,
		GOLD_LIGHT,
		GUNMETAL_DARK,
		INK,
		INK_DEEP,
		WINE,
		SLATE,
		STONE,
		STEEL,
		NEON_CYAN,
		WARM_GREY,
	} from '../../game/palette';
	import { AUTO_ROUNDS, PORTRAIT, PORTRAIT_REPLAY, barGroup, barBoost, isTinyLandscape, TINY_TEXT, type BarKeepOut } from './mummyBarGeometry';

	const props: LayoutUiProps = $props();
	const context = getContext();
	const pixiApp = getContextApp();

	// Loot Knight's mounted console plates, with space for the Hero Squad picker.
	const BOX = INK;
	const BOX_LIT = SLATE;
	const DISC_ART = 1.04;
	const RULE = GOLD;
	const CAPTION = GOLD;
	const VALUE = BONE;
	const WIN_VALUE = GOLD_LIGHT;
	const MUTED = WARM_GREY;
	const POPUP = INK_DEEP;
	const CELL = INK;
	const CELL_HOVER = WINE;
	const TRACK = STONE;
	const FONT = BAR_LABEL_FONT; // Saira — the game's face (fonts.ts); variable 300..700
	const BOLD = '700';
	const SEMI = '600';

	// Loot Knight is pixel art: every box on the bar is cut with stepped corners
	// (two steps on the corner's diagonal) instead of a rounded arc, so the panels
	// read as the same chamfered stone as the hud plates (design/build_loot_knight_art.py).
	const pxRect = (g: PixiGraphics, x: number, y: number, w: number, h: number, r = 0) => {
		const c = Math.min(r, w / 2, h / 2);
		if (c < 1.5) {
			g.rect(x, y, w, h);
			return;
		}
		const a = c / 2;
		g.poly(
			[
				x + c, y, x + w - c, y, x + w - c, y + a, x + w - a, y + a, x + w - a, y + c, x + w, y + c,
				x + w, y + h - c, x + w - a, y + h - c, x + w - a, y + h - a, x + w - c, y + h - a, x + w - c, y + h,
				x + c, y + h, x + c, y + h - a, x + a, y + h - a, x + a, y + h - c, x, y + h - c,
				x, y + c, x + a, y + c, x + a, y + a, x + c, y + a,
			],
			true,
		);
	};

	// ── where the group stands ─────────────────────────────────────────────────
	// The board keeps its size (it is sized off uiTheme.barHeight in
	// game/stateGame.svelte.ts), so the bar gives way to it: no piece may reach
	// into the housing's ink, and — while the side figure stands in its band —
	// none may reach above the figure's soles there.
	//
	// The soles: CastAlchemy stands the figure on std.height − uiTheme.barHeight −
	// its DIAL_RISE (38), and the boots and contact shadow reach CAST_SOLE below
	// that line (measured 15 px at 1920x1080 on the alchemist; 24 keeps the
	// shadow's core clear too). Mirrors CastAlchemy.svelte — change both together.
	const CAST_DIAL_RISE = 38;
	const CAST_SOLE = 24;
	const box = $derived(context.stateLayoutDerived.mainLayoutStandard());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const keepOut = $derived.by((): BarKeepOut[] => {
		const housing = housingRect(context);
		const gap = 8 * box.scale;
		const zones: BarKeepOut[] = [{ x0: housing.left - gap, x1: housing.right + gap, floor: housing.bottom + gap }];
		if (castTopStd(context, 0) !== null) {
			const toY = (y: number) => box.y + (y - box.height * box.anchor) * box.scale;
			const soles = toY(box.height - uiTheme.barHeight * barBoost(canvas, box.width) - CAST_DIAL_RISE + CAST_SOLE);
			zones.push({ x0: housing.right, x1: canvas.width, floor: soles + gap });
		}
		return zones;
	});
	const group = $derived(
		barGroup(
			canvas,
			box,
			keepOut,
			(stateReplay.enabled || stateUi.config.mode === 'replay') && stateReplay.summary.length > 0,
		),
	);
	const portrait = $derived(group.portrait);
	const G = $derived(group.G);
	const s = $derived(group.s);
	const gx = $derived(group.gx);
	const gy = $derived(group.gy);
	// what the width alone would have allowed: the pop-ups are drawn back up by
	// what the keep-out fit took off, so a fitted bar does not shrink its menus
	const sWide = $derived(Math.min(1, (box.width - 32) / G.W));

	const BUY = $derived(G.BUY);
	const PANEL = $derived(G.PANEL);
	const MID = $derived(G.MID);
	const MENU_X = $derived(G.MENU_X);
	const BAL_X = $derived(G.BAL_X);
	const BETBOX = $derived(G.BETBOX);
	const CHEV_X = $derived(G.CHEV_X);
	const SPIN = $derived(G.SPIN);
	const spinHit = $derived(new Circle(0, 0, SPIN.r));
	const SMALL_R = $derived(G.SMALL_R);
	const SMALL_HEIGHT = $derived(G.SMALL_H);

	// Tell whoever needs it where the bar stands (game/barFootprint.svelte.ts):
	// canvas px of the console's top, of the highest piece right of the housing
	// (where the side figure stands), and the fitted scale.
	$effect(() => {
		const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
		const px = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
		const right = housingRect(context).right;
		const tops = [
			{ x1: G.SPIN.x + G.SPIN.r, top: G.SPIN.y - G.SPIN.r },
			{ x1: G.AUTO.x + G.SMALL_R, top: G.AUTO.y - G.SMALL_H / 2 },
			{ x1: G.TURBO.x + G.SMALL_R, top: G.TURBO.y - G.SMALL_H / 2 },
			{ x1: G.PANEL.x + G.PANEL.w, top: G.PANEL.y },
		].filter((p) => px(p.x1) > right);
		barFootprint.scale = s;
		barFootprint.consoleTop = py(G.PANEL.y);
		barFootprint.sideTop = tops.length ? Math.min(...tops.map((p) => py(p.top))) : canvas.height;
		barFootprint.right = Math.max(px(G.SPIN.x + G.SPIN.r), px(G.AUTO.x + G.SMALL_R), px(G.TURBO.x + G.SMALL_R), px(G.PANEL.x + G.PANEL.w));
		// the console's left end without the buy tile (hidden in the free games),
		// and with it: hudLayout puts the free-game counter left of the bar
		barFootprint.left = px(G.PANEL.x);
		barFootprint.leftWithBuy = Math.min(px(G.PANEL.x), px(G.BUY.x));
		barFootprint.top = Math.min(py(G.PANEL.y), py(G.SPIN.y - G.SPIN.r));
	});

	// ── state that decides how everything looks ───────────────────────────────
	const idle = $derived(context.stateXstateDerived.isIdle());
	const autoRunning = $derived(stateBetDerived.hasAutoBetCounter());
	// A replay the game has not taken over still shows THIS bar with every betting
	// control gone (uiTheme.customLayoutOwnsReplay). Wild Alchemy does take its
	// replays over (ResumeBet.svelte sets stateReplay.enabled), so in practice
	// this is the replay-again button's path; bareReplay stays as Dragon's guard.
	const bareReplay = $derived(!stateReplay.enabled && stateUi.config.mode === 'replay');
	const replay = $derived(stateReplay.enabled || bareReplay);
	const hideBuy = $derived(uiTheme.buyBonusHideInFreeSpins && stateUi.freeSpinCounterShow);
	const cannotAfford = $derived(!stateBetDerived.isBetCostAvailable());
	const explains = $derived(stateConfig.explainInsufficientBalance);

	let autoPanel = $state(false);
	// tell the shared space-hold the autoplay panel is open (Engine [228])
	$effect(() => {
		stateUi.barPanelOpen = autoPanel || heroPickUi.open || (!replay && !heroPick.picked);
	});
	// both pop-ups fade in over ~70 ms (the capture: three frames at 50 fps)
	let panelFade = $state(1);
	const fadeIn = () => {
		panelFade = 0;
		const t0 = performance.now();
		const tick = (now: number) => {
			panelFade = Math.min(1, (now - t0) / 70);
			if (panelFade < 1) requestAnimationFrame(tick);
		};
		requestAnimationFrame(tick);
	};
	// the run's size, for the line under the count while autoplay runs
	let autoRunSize = $state('');
	let hover = $state<string | null>(null);
	// the control under a finger or a held mouse button
	let pressed = $state<string | null>(null);
	const down = (k: string) => () => (pressed = k);
	const up = () => (pressed = null);
	const over = (k: string) => (e: { pointerType?: string }) => {
		if (e.pointerType !== 'touch') hover = k;
	};
	const out = () => (hover = null);
	const spinScale = new Tween(1);
	const reduceMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
	let spinPress = 0;
	const reboundSpin = async () => {
		const press = ++spinPress;
		if (reduceMotion()) return spinScale.set(1, { duration: 0 });
		await spinScale.set(1.045, { duration: 95, easing: cubicOut });
		if (press === spinPress) await spinScale.set(1, { duration: 135, easing: cubicOut });
	};
	const spinDown = (key: 'spin' | 'replay') => {
		spinPress++;
		pressed = key;
		if (!reduceMotion()) void spinScale.set(0.9, { duration: 55, easing: cubicOut });
	};
	const spinUp = () => {
		if (pressed !== 'spin' && pressed !== 'replay') return;
		up();
		void reboundSpin();
	};
	const spinKeyPulse = () => {
		if (reduceMotion()) return;
		void spinScale.set(0.92, { duration: 0 });
		void reboundSpin();
	};

	// ── words (player's language; Arabic as one right-to-left run) ─────────────
	const say = (text: string) => canvasLine(text);

	// ── readouts ───────────────────────────────────────────────────────────────
	const balanceTween = new Tween(stateBet.balanceAmount);
	$effect(() => {
		balanceTween.set(stateBet.balanceAmount);
	});
	const winTween = new Tween(stateBet.winBookEventAmount);
	$effect(() => {
		winTween.set(stateBet.winBookEventAmount);
	});
	const balanceText = $derived(numberToCurrencyString(balanceTween.current));
	const winText = $derived(bookEventAmountToCountUpString(winTween.current, stateBet.winBookEventAmount));
	const showWin = $derived(stateBet.winBookEventAmount > 0);
	let balanceWidth = $state(150);
	let balanceLabelWidth = $state(0);
	let winWidth = $state(0);
	// WIN starts past the wider of BALANCE's caption and its amount (D2 item 7:
	// with a dash for the amount the template's WIN sat on the caption)
	const winX = $derived(Math.max(balanceWidth, balanceLabelWidth) + 26);
	// a nine-figure Gold Coin balance plus a win can outgrow the span up to the
	// bet box ("labels overlapping on large amounts"), so both shrink together
	//
	// 1126L (QA 1126K, Engine [219]): long amounts on small windows.
	// - Pop-out S after a win: BALANCE and WIN side by side came out ~5 px at 400x225
	//   (MX$399,400,000.00 + MX$200,400,000.00). When stacking them as two rows (caption, then
	//   amount, on each row) draws the amounts clearly larger, they stack (`stacked`).
	// - The BET box: MX$1,000,000.00 had to shrink to ~3 px to fit its 164 units. When its amount
	//   would come out smaller than the readouts, the box grows to its LEFT and the span from BAL_X to
	//   the box's right edge is shared so both are drawn at one scale. The right edge, the chevrons
	//   and the stake list's anchor (the box's own bounds) stay put; a short stake changes nothing.
	const READ_GAP = 28;
	const BET_PAD = 18;
	/** the stacked rows' amount size (the side-by-side one is 42) */
	const STACK_VALUE = 34;
	let stackBalanceLabelWidth = $state(0);
	let stackWinLabelWidth = $state(0);
	let stackBalanceWidth = $state(0);
	let stackWinWidth = $state(0);
	const stackLabelWidth = $derived(Math.max(stackBalanceLabelWidth, stackWinLabelWidth));
	const sideNeed = $derived(showWin ? winX + winWidth : Math.max(balanceWidth, balanceLabelWidth));
	const stackNeed = $derived(stackLabelWidth + 12 + Math.max(stackBalanceWidth, stackWinWidth));
	// decided on the fixed box's room (not the grown one, which depends on this)
	const fixedReadoutRoom = $derived(BETBOX.x - READ_GAP - BAL_X);
	// (a closure: `tiny` is declared further down)
	const stackWanted = $derived.by(
		() =>
			tiny &&
			showWin &&
			stackNeed > 0 &&
			STACK_VALUE * Math.min(1, fixedReadoutRoom / stackNeed) > 1.15 * 42 * Math.min(1, fixedReadoutRoom / Math.max(1, sideNeed)),
	);
	// latched for the rest of the win: the WIN text grows every frame of its count-up, and near the
	// threshold the layout must not flip back and forth (it switches at most once per win)
	let stackLatch = $state(false);
	$effect(() => {
		if (!showWin) stackLatch = false;
		else if (stackWanted) stackLatch = true;
	});
	const stacked = $derived.by(() => tiny && showWin && (stackLatch || stackWanted));
	const readoutNeed = $derived(Math.max(1, stacked ? stackNeed : sideNeed));
	const betRight = $derived(BETBOX.x + BETBOX.w);
	const betBoxW = $derived.by(() => {
		const fixedBet = (BETBOX.w - BET_PAD) / Math.max(1, betValueWidth);
		const fixedRead = Math.min(1, fixedReadoutRoom / readoutNeed);
		if (fixedBet >= fixedRead) return BETBOX.w;
		const shared = Math.min(1, (betRight - BAL_X - READ_GAP - BET_PAD) / (readoutNeed + Math.max(1, betValueWidth)));
		return Math.max(BETBOX.w, betValueWidth * shared + BET_PAD);
	});
	const betBoxX = $derived(betRight - betBoxW);
	const readoutRoom = $derived(betBoxX - READ_GAP - BAL_X);
	const readoutScale = $derived(Math.min(1, readoutRoom / readoutNeed));

	// ── replay: the card's six rows stay on the bar ──────────────────────────
	// Engine [174] (and Stake's Deadwood review 2026-10-04): once the replay card
	// is dismissed the player must still see the mode, the multiplier and the
	// real cost. ReplayIntro.svelte publishes the rows in stateReplay.summary;
	// the shared bottom bar drew them, this bar replaced it and did not, so a
	// FREE GAME replay read "BET €1.00" with no 100× anywhere (self-check
	// 2026-11-12). The rows take the span of balance + bet box.
	const replaySummary = $derived(replay ? stateReplay.summary : []);
	const hasSummary = $derived(replaySummary.length > 0);
	const SUM_X0 = $derived(BAL_X);
	const SUM_X1 = $derived(CHEV_X + 48);
	// Pop-out S puts every row but the mode on side panels (sideSummary, below),
	// so the console keeps only the mode, drawn large.
	const consoleRows = $derived.by(() => (sideSummary ? replaySummary.slice(0, 1) : replaySummary));
	const sumCols = $derived.by(() =>
		portrait ? 3 : Math.max(1, Math.min(consoleRows.length, Math.floor((SUM_X1 - SUM_X0) / 140))),
	);
	const sumRows = $derived(Math.max(1, Math.ceil(consoleRows.length / sumCols)));
	const sumCellW = $derived((SUM_X1 - SUM_X0) / sumCols);
	let sumCaptionW = $state<number[]>([]);
	let sumValueW = $state<number[]>([]);
	// one caption size for the whole row: the one the longest caption needs
	const sumCaptionScale = $derived(
		Math.min(1, ...sumCaptionW.filter((w) => w > 0).map((w) => (sumCellW - 16) / w)),
	);
	const sumValueScale = (i: number) => Math.min(1, (sumCellW - 16) / Math.max(1, sumValueW[i] ?? 0));
	const sumCell = (i: number) => {
		const col = i % sumCols;
		const row = Math.floor(i / sumCols);
		// two rows only happen in portrait, on the taller replay console (PORTRAIT_REPLAY)
		const cy = sumRows === 1 ? MID : MID + (row - (sumRows - 1) / 2) * 84;
		if (sideSummary) return { x: SUM_X0 + sumCellW * (col + 0.5), captionY: cy - 28, valueY: cy + 21 };
		return {
			x: SUM_X0 + sumCellW * (col + 0.5),
			captionY: sumRows === 1 ? cy - 26 : cy - 19,
			valueY: sumRows === 1 ? cy + 12 : cy + 15,
		};
	};

	const options = $derived([...stateConfig.betAmountOptions].sort((a, b) => a - b));
	const levelFrac = $derived.by(() => {
		if (options.length < 2) return 1;
		const i = Math.max(0, options.findIndex((o) => o >= stateBet.betAmount));
		return (i + 1) / options.length;
	});

	// ── stake up / down (ButtonIncrease / ButtonDecrease's rules) ──────────────
	const biggest = $derived(options.length ? options[options.length - 1] : stateConfig.maxBet);
	const smallest = $derived(options.length ? options[0] : stateConfig.minBet);
	const canStep = $derived(options.length > 0 || stateConfig.stepBet > 0);
	const upDisabled = $derived(!idle || !canStep || stateBet.betAmount >= biggest || replay);
	const downDisabled = $derived(!idle || !canStep || stateBet.betAmount <= smallest || replay);
	const step = (dir: 1 | -1) => {
		if ((dir > 0 ? upDisabled : downDisabled) || !canStep) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		markBetChanged();
		if (options.length) {
			const next =
				dir > 0
					? options.find((o) => o > stateBet.betAmount)
					: [...options].reverse().find((o) => o < stateBet.betAmount);
			stateBetDerived.setBetAmount(next ?? (dir > 0 ? biggest : smallest));
			return;
		}
		stateBetDerived.setBetAmount(stateBet.betAmount + dir * stateConfig.stepBet);
	};
	const upRepeat = createBetRepeat(() => (upDisabled ? upRepeat.stop() : step(1)));
	const downRepeat = createBetRepeat(() => (downDisabled ? downRepeat.stop() : step(-1)));
	const steppers = $derived([
		{ dir: 1 as const, y: MID - 28, dis: upDisabled, rep: upRepeat, k: 'up' },
		{ dir: -1 as const, y: MID + 28, dis: downDisabled, rep: downRepeat, k: 'down' },
	]);

	// While the feature-buy menu is open the console fades out over ~0.12 s (the
	// menu carries its own stake stepper, ui/BetStepper.svelte).
	const buyMenuOpen = $derived(stateModal.modal?.name === 'buyBonus');
	const barFade = new Tween(1, { duration: 120 });
	$effect(() => {
		barFade.set(buyMenuOpen ? 0 : 1);
	});

	// natural widths: the Texts sit unscaled inside scaled Containers (1126L — with `scale` on the Text
	// itself, pixi's text.width included the previous scale, so two long stakes in a row alternated
	// between fitting and overflowing)
	let betValueWidth = $state(100);
	const betValueScale = $derived(Math.min(1, (betBoxW - BET_PAD) / Math.max(1, betValueWidth)));
	let betCaptionWidth = $state(60);
	const betCaptionScale = $derived(Math.min(1, (betBoxW - 14) / Math.max(1, betCaptionWidth)));
	const betLit = $derived(idle && !replay && (hover === 'bet' || pressed === 'bet'));

	// the stake list opens as a DOM panel beside the BET box (ui/InlineBetMenu.svelte)
	const openBetMenu = (event: FederatedPointerEvent) => {
		if (!idle || replay) return;
		autoPanel = false;
		stateUi.menuOpen = false;
		const target = event.currentTarget;
		inlineBetAnchor.measure = () => {
			const bounds = target.getBounds();
			const app = pixiApp.stateApp.pixiApplication!;
			const rect = app.canvas.getBoundingClientRect();
			const sx = rect.width / app.screen.width;
			const sy = rect.height / app.screen.height;
			return { left: rect.left + bounds.x * sx, top: rect.top + bounds.y * sy, width: bounds.width * sx, height: bounds.height * sy };
		};
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateModal.modal = { name: 'betAmountMenu' };
	};

	// ── buy tile (ButtonBuyBonus's rules) ──────────────────────────────────────
	// 12-18: while an active mode is on (type 'activate'), the tile reads ON and a tap switches it off
	const heroDisabled = $derived(!idle || autoRunning || stateUi.freeSpinCounterShow || !!stateModal.modal);
	const heroLabel = $derived(say(gameText('heroChange')));
	/**
	 * 12-19 上機回饋 #6: the BUY BONUS and CHANGE FIGHTER captions were set at a fixed size with word-break on, so they
	 * spilled onto the plate's rim (BUY BONUS) or sat small and low (CHANGE FIGHTER). Each is now laid out at its
	 * full size, measured, and scaled down only as far as it must to sit inside its box, centred.
	 */
	let buyLabelSize = $state({ width: 1, height: 1 });
	let heroLabelSize = $state({ width: 1, height: 1 });
	const fitScale = (m: { width: number; height: number }, w: number, h: number) => Math.min(1, w / Math.max(1, m.width), h / Math.max(1, m.height));
	/** 12-19 (字要清晰): the fitted size is SET as the font size (a whole px), never a scaled-down texture */
	const fitSize = (base: number, m: { width: number; height: number }, w: number, h: number) => Math.max(10, Math.floor(base * fitScale(m, w, h)));
	const BUY_LABEL = 26;
	const HERO_LABEL = $derived(portrait ? 30 : 27);
	const fitLabel = (size: number, fill: number, width: number) => ({
		...text(size, fill), align: 'center' as const, lineHeight: size * 1.05, wordWrap: true, wordWrapWidth: width, breakWords: false,
	});
	const pressHero = () => {
		if (heroDisabled) return;
		autoPanel = false;
		stateUi.menuOpen = false;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		openHeroPick();
	};

	const buyDisabled = $derived(!idle);
	const buyHovered = $derived(hover === 'buy' && !buyDisabled && pressed !== 'buy');
	const activation = $derived(stateBetDerived.activeBetMode()?.type === 'activate');
	const pressBuy = () => {
		if (buyDisabled) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		if (activation) stateBet.activeBetModeKey = 'BASE';
		else stateModal.modal = { name: 'buyBonus' };
	};

	// ── autoplay: an inline rounds panel, started from the spin button ────────
	const AUTO_OPTIONS: AutoSpinsText[] = [...AUTO_ROUNDS].filter(
		(o) => o in AUTO_SPINS_TEXT_OPTION_MAP,
	) as AutoSpinsText[];
	const autoDisabled = $derived(stateBet.isSpaceHold || (!idle && !autoRunning) || (cannotAfford && !explains));
	const pressAuto = () => {
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		if (autoRunning) {
			stateBet.autoSpinsCounter = 0;
			return;
		}
		if (autoDisabled) return;
		stateUi.menuOpen = false;
		autoPanel = !autoPanel;
		if (autoPanel) fadeIn();
	};
	const pickRounds = (o: AutoSpinsText) => {
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateUi.autoSpinsText = o;
	};
	const startAuto = () => {
		if (!idle || replay || autoDisabled) return;
		if (cannotAfford && explains) {
			stateModal.modal = { name: 'message', message: 'insufficientFunds' };
			return;
		}
		stateBet.autoSpinsCounter = AUTO_SPINS_TEXT_OPTION_MAP[stateUi.autoSpinsText];
		autoRunSize = stateUi.autoSpinsText === '∞' ? '∞' : `+${stateUi.autoSpinsText}`;
		// Rounds only, as in the reference: no loss or single-win limit (decided
		// 2026-11-07). Set explicitly so nothing left over can cap a run.
		stateBet.autoSpinsLossLimitAmount = Infinity;
		stateBet.autoSpinsSingleWinLimitAmount = Infinity;
		if (stateBetDerived.activeBetMode().type === 'buy') stateBet.activeBetModeKey = 'BASE';
		autoPanel = false;
		context.eventEmitter.broadcast({ type: 'autoBet' });
	};
	$effect(() => {
		if (!idle) autoPanel = false;
	});
	// The shared Auto Spin panel (components-ui-html ModalAutoSpin, with its loss
	// and single-win limits) is still reachable by the platform shortcut
	// (Shift+A, components-ui-pixi EnableShortcuts). This bar's autoplay is rounds
	// only, so that route opens this bar's own panel instead.
	$effect(() => {
		if (stateModal.modal?.name !== 'autoSpin') return;
		stateModal.modal = null;
		if (idle && !replay && !autoDisabled) {
			stateUi.menuOpen = false;
			autoPanel = true;
			fadeIn();
		}
	});

	// ── turbo (ButtonTurbo's rules: one tier, on / off) ────────────────────────
	const pressTurbo = () => {
		if (stateBet.isSpaceHold) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateBetDerived.updateIsTurbo(!stateBet.isTurbo, { persistent: true });
	};
	// Pressing Spin while the reels run plays the rest of the round at turbo speed
	// (ButtonTurbo did this; with the shared layout gone this bar does).
	context.eventEmitter.subscribeOnMount({
		stopButtonClick: () => stateBetDerived.updateIsTurbo(true, { persistent: false }),
		stopButtonEnable: () => stateBetDerived.updateIsTurbo(false, { persistent: false }),
	});

	// ── menu ───────────────────────────────────────────────────────────────────
	const pressMenu = () => {
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateUi.menuOpen = !stateUi.menuOpen;
		autoPanel = false;
		if (stateUi.menuOpen) fadeIn();
	};
	const openModal = (name: 'gameRules' | 'payTable' | 'settings') => {
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateUi.menuOpen = false;
		stateModal.modal = { name };
	};
	// On a phone held upright the template's pop-ups came out ~175 px wide with
	// ~20 px rows (D2 item 7): there they are drawn 1.6x. In landscape they are
	// drawn back up by whatever the keep-out fit took off the bar.
	const POP = $derived(portrait ? 1.6 : Math.min(1.5, sWide / Math.max(0.01, s)));
	const MENU = $derived({ x: G.MENU_X0, w: 380, row: 70 });
	const MENU_ROWS = 5;
	const menuTop = $derived.by(() => PANEL.y - 16 - (MENU.row * MENU_ROWS + 24) * popMenu);
	// volume sliders: drag along the track, 0..100
	let dragging = $state<'sfx' | 'music' | null>(null);
	const SLIDER = { x0: 96, x1: 340 };
	const sliders = $derived([
		{ k: 'sfx' as const, value: stateSound.volumeValueSoundEffect },
		{ k: 'music' as const, value: stateSound.volumeValueMusic },
	]);
	// the HUD's own drawn icons (paper white with an ink outline, hud/icon_*.png)
	const menuRows = $derived([
		{ k: 'gameRules' as const, label: i18nDerived.info(), icon: 'hhIconInfoLight' },
		{ k: 'payTable' as const, label: i18nDerived.payTable(), icon: 'hhIconPayTableLight' },
		{ k: 'settings' as const, label: i18nDerived.settings(), icon: 'hhIconSettingsLight' },
	]);
	const setVolume = (which: 'sfx' | 'music', localX: number) => {
		// Stake review 2026-11-19 (MummyMayhem): a quick flick left stopped at 5-10, so the bottom snaps to a true 0
		const raw = Math.round(Math.max(0, Math.min(1, (localX - SLIDER.x0) / (SLIDER.x1 - SLIDER.x0))) * 100);
		const v = raw <= 4 ? 0 : raw;
		if (which === 'sfx') stateSound.volumeValueSoundEffect = v;
		else stateSound.volumeValueMusic = v;
	};

	// ── spin icon rotation: turns while the reels run, rests upright after ────
	let spinAngle = $state(0);
	const spinning = $derived(!idle);
	$effect(() => {
		const id = setInterval(() => {
			if (spinning) spinAngle += 0.02;
			else if (spinAngle % (Math.PI * 2) !== 0) {
				const rest = Math.ceil(spinAngle / (Math.PI * 2)) * Math.PI * 2;
				spinAngle = Math.min(rest, spinAngle + 0.06);
			}
		}, 16);
		return () => clearInterval(id);
	});

	// ── drawing helpers ────────────────────────────────────────────────────────
	const text = (size: number, fill: number, weight: string = BOLD) => ({
		fontFamily: FONT,
		fontWeight: weight as '700',
		fontSize: size,
		fill,
	});
	// the readouts (balance, win, bet box, replay rows) on a pop-out S window
	const tiny = $derived(!portrait && isTinyLandscape(canvas));
	const TX = $derived(tiny ? TINY_TEXT : 1);
	const rtext = (size: number, fill: number) => text(Math.round(size * TX), fill);

	// Pop-out S (400x225): at POP the autoplay panel came out ~120 px wide with its
	// words ~5 px (self-check 2026-11-17 [195]). There the two pop-ups are drawn as
	// large as the screen above the console allows (6 px margins), never smaller
	// than POP. Group units <- canvas px, for those limits:
	const groupX = (cx: number) => ((cx - canvas.width / 2) / box.scale + box.width / 2 - gx) / s;
	const groupY = (cy: number) => ((cy - canvas.height / 2) / box.scale + box.height / 2 - gy) / s;
	const AUTO_PANEL = { w: 488, h: 288 };
	const MENU_H = 70 * 5 + 24;
	const popAuto = $derived(
		tiny
			? Math.max(
					POP,
					Math.min((PANEL.y - 16 - groupY(6)) / AUTO_PANEL.h, (G.W - groupX(6)) / AUTO_PANEL.w),
				)
			: POP,
	);
	const popMenu = $derived(
		tiny
			? Math.max(POP, Math.min((PANEL.y - 16 - groupY(6)) / MENU_H, (groupX(canvas.width - 6) - G.MENU_X0) / 380))
			: POP,
	);

	// ── replay on small landscape windows: side panels ────────────────────
	// At 400x225 the six rows in one console row came out with 4 px captions and
	// 8-10 px values (self-check 2026-11-17 [243]); in a ~30 px console there is
	// no room for a second row without shrinking the board. Pop-out L (800x450)
	// was 7.5 px. So wherever the one-row captions would be drawn under 10 px,
	// the console keeps only the mode and the other rows move beside the
	// housing, on ink panels like the bar's pop-ups (canvas px):
	//   · both bands free (no side figure, pop-out S): left = what the round cost
	//     (base bet, cost multiplier, total bet cost), right = what it paid
	//     (payout multiplier, total win);
	//   · a side figure in the right band (800x450): all five on the left, under
	//     the corner logo.
	// Null where neither fits: the one-row console then stays as it was.
	const SIDE = { margin: 4, pad: 4, minW: 60, maxItem: 54, minItem: 34 };
	const sideSummary = $derived.by(() => {
		if (portrait || !hasSummary || replaySummary.length < 3) return null;
		const unit = s * box.scale;
		if (!tiny && 22 * unit >= 10) return null;
		const housing = housingRect(context);
		const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
		const consoleTop = py(PANEL.y);
		// in a landscape replay the replay roundel and turbo stand on the console's right
		const rightFloor = Math.min(consoleTop, py(SPIN.y - SPIN.r), py(MID - SMALL_R));
		const left = { x0: SIDE.margin, x1: housing.left - SIDE.margin };
		const right = { x0: housing.right + SIDE.margin, x1: canvas.width - SIDE.margin };
		if (left.x1 - left.x0 < SIDE.minW) return null;
		// under the clock (GameClock: REM * 2 tall) or the corner logo, over the console
		const logo = landscapeLogoBox(context);
		const leftTop = Math.max(REM * 2, logo ? logo.y + logo.height / 2 : 0) + SIDE.margin;
		const rest = replaySummary.slice(1).map((row, k) => ({ ...row, k: k + 1 }));
		// Cast.svelte draws its figure only in a band of 130 px or more (MIN_BAND; its band
		// is a little narrower than this, so this errs towards "a figure stands there")
		const castInBand = canvas.width - housing.right >= 130;
		const twoCols = right.x1 - right.x0 >= SIDE.minW && !castInBand;
		const nLeft = twoCols ? Math.ceil(rest.length / 2) : rest.length;
		const bands = twoCols
			? [
					{ ...left, top: leftTop, bottom: consoleTop - SIDE.margin, rows: rest.slice(0, nLeft) },
					{ ...right, top: SIDE.margin, bottom: rightFloor - SIDE.margin, rows: rest.slice(nLeft) },
				]
			: [{ ...left, top: leftTop, bottom: consoleTop - SIDE.margin, rows: rest }];
		const item = Math.min(
			SIDE.maxItem,
			...bands.map((band) => (band.bottom - band.top - SIDE.pad * 2) / band.rows.length),
		);
		if (item < SIDE.minItem) return null;
		const mid = (housing.top + housing.bottom) / 2;
		return {
			// a caption wider than the panel wraps to a second line (Payout / Multiplier)
			// rather than shrinking to a 6 px capital; the value sits under its caption
			caption: Math.min(11.5, item * 0.25),
			value: Math.min(16, item * 0.31),
			item,
			cols: bands.map((band) => {
				const h = item * band.rows.length + SIDE.pad * 2;
				const y0 = Math.min(band.bottom - h, Math.max(band.top, mid - h / 2));
				return { x0: band.x0, y0, w: band.x1 - band.x0, h, cx: (band.x0 + band.x1) / 2, rows: band.rows };
			}),
		};
	});
	const sideInner = $derived(sideSummary ? Math.min(...sideSummary.cols.map((c) => c.w)) - SIDE.pad * 2 : 1);
	const sideCaptionStyle = $derived(
		sideSummary
			? {
					...text(sideSummary.caption, CAPTION, SEMI),
					wordWrap: true,
					wordWrapWidth: sideInner,
					align: 'center' as const,
					lineHeight: sideSummary.caption * 1.12,
				}
			: null,
	);
	// measured from the style, not from the Text (whose reported size already
	// carries the scale set here): unscaled width and height of every caption
	// and value, keyed by row
	const sideMetrics = $derived.by(() => {
		const m: Record<number, { cw: number; ch: number; vw: number }> = {};
		if (!sideSummary || !sideCaptionStyle) return m;
		const capStyle = new TextStyle(sideCaptionStyle);
		const valStyle = new TextStyle(text(sideSummary.value, VALUE));
		for (const col of sideSummary.cols)
			for (const row of col.rows) {
				const c = CanvasTextMetrics.measureText(say(row.label), capStyle);
				const v = CanvasTextMetrics.measureText(row.value, valStyle);
				m[row.k] = { cw: c.width, ch: c.height, vw: v.width };
			}
		return m;
	});
	// one caption size on both panels: the one the longest caption needs
	const sideCaptionScale = $derived(
		Math.min(1, ...Object.values(sideMetrics).map((x) => sideInner / Math.max(1, x.cw))),
	);
	const sideValueScale = (k: number) => Math.min(1, sideInner / Math.max(1, sideMetrics[k]?.vw ?? 0));

	const ROUNDEL_WELL = 0.8;

	// A chevron at a right angle with round caps.
	const drawChevron = (g: PixiGraphics, isUp: boolean, color: number) => {
		g.clear();
		const w = 22;
		const h = 20 * (isUp ? -1 : 1);
		g.moveTo(-w, -h / 2);
		g.lineTo(0, h / 2);
		g.lineTo(w, -h / 2);
		g.stroke({ width: 11, color, cap: 'round', join: 'round' });
	};

	// One arrow of the refresh mark: a crescent that is a hairline at its tail and
	// thickens towards a broad triangular head (angles in radians, y down).
	const crescent = (g: PixiGraphics, r: number, a0: number, a1: number, wMax: number, color: number) => {
		const N = 28;
		const outer: number[] = [];
		const inner: number[] = [];
		for (let i = 0; i <= N; i++) {
			const k = i / N;
			const a = a0 + (a1 - a0) * k;
			const w = wMax * (0.07 + 0.93 * Math.pow(k, 0.6));
			outer.push(Math.cos(a) * (r + w / 2), Math.sin(a) * (r + w / 2));
			inner.unshift(Math.sin(a) * (r - w / 2));
			inner.unshift(Math.cos(a) * (r - w / 2));
		}
		g.poly([...outer, ...inner]);
		g.fill({ color });
		const span = wMax * 0.92;
		const tipA = a1 - (wMax * 1.45) / r;
		g.poly([
			Math.cos(a1) * (r + span), Math.sin(a1) * (r + span),
			Math.cos(a1) * (r - span), Math.sin(a1) * (r - span),
			Math.cos(tipA) * r, Math.sin(tipA) * r,
		]);
		g.fill({ color });
	};

	// The refresh mark: two anticlockwise crescents; `play` adds the centred
	// triangle shown while the autoplay panel is open.
	const drawSpinIcon = (g: PixiGraphics, r: number, color: number, play: boolean) => {
		g.clear();
		const wMax = r * 0.5;
		crescent(g, r, -Math.PI * 0.1, -Math.PI * 0.8, wMax, color);
		crescent(g, r, Math.PI * 0.9, Math.PI * 0.2, wMax, color);
		if (play) {
			const tr = r * 0.42;
			g.poly([-tr * 0.55, -tr, tr * 0.95, 0, -tr * 0.55, tr]);
			g.fill({ color });
		}
	};

	// A slanted bolt with sharp tips: wide shoulder up right, long tail down left.
	const drawBolt = (g: PixiGraphics, r: number, color: number) => {
		g.clear();
		const p = [0.12, -1, 0.62, -1, 0.22, -0.18, 0.58, -0.18, -0.32, 1, -0.06, 0.14, -0.44, 0.14];
		g.poly(p.map((v) => v * r));
		g.fill({ color });
	};

	// ∞, drawn: Saira has no ∞ and a fallback face's sat small and low beside the
	// figures. A lemniscate `w` wide.
	const drawInfinity = (g: PixiGraphics, w: number, color: number) => {
		g.clear();
		const a = w / 2;
		const pts: number[] = [];
		for (let i = 0; i <= 64; i++) {
			const t = (i / 64) * Math.PI * 2;
			const d = 1 + Math.sin(t) ** 2;
			pts.push((a * Math.cos(t)) / d, (a * 1.25 * Math.sin(t) * Math.cos(t)) / d);
		}
		g.poly(pts, true);
		g.stroke({ width: w * 0.16, color, join: 'round' });
	};

	// A quaver for the music row, bone with a sepia outline like the HUD icons
	// beside it (no glyph: a font's ♪ would come from whatever face the OS has).
	const drawNote = (g: PixiGraphics, size: number) => {
		g.clear();
		const k = size / 24;
		for (const [extra, c] of [
			[2.6, INK],
			[0, BONE],
		] as const) {
			g.ellipse(-4 * k, 7 * k, 5 * k + extra * k * 0.5, 3.8 * k + extra * k * 0.5);
			g.fill({ color: c });
			g.moveTo(0.6 * k, 7 * k);
			g.lineTo(0.6 * k, -10 * k);
			g.quadraticCurveTo(6 * k, -6 * k, 8 * k, -1 * k);
			g.stroke({ width: (2.6 + extra) * k, color: c, cap: 'round', join: 'round' });
		}
	};

	// Replay: one long anticlockwise arrow round a small play triangle.
	const drawReplayIcon = (g: PixiGraphics, r: number, color: number) => {
		g.clear();
		crescent(g, r, Math.PI * 0.3, -Math.PI * 1.2, r * 0.5, color);
		const tr = r * 0.42;
		g.poly([-tr * 0.55, -tr, tr * 0.95, 0, -tr * 0.55, tr]);
		g.fill({ color });
	};

	// Autoplay: the refresh mark at the small button's size with the play triangle.
	const drawAutoIcon = (g: PixiGraphics, r: number, color: number) => drawSpinIcon(g, r, color, true);

	const iconColor = (key: string, active = false, disabled = false) =>
		disabled ? MUTED : pressed === key ? GOLD_DARK : hover === key || active ? GOLD_LIGHT : BONE;
	const drawStopIcon = (g: PixiGraphics, color: number) => {
		g.clear();
		pxRect(g, -22, -22, 44, 44, 3);
		g.fill(color);
	};
</script>

{#snippet faceIcon(draw: (g: PixiGraphics, color: number) => void, color: number)}
	<Graphics y={2} draw={(g) => draw(g, INK_DEEP)} />
	<Graphics draw={(g) => draw(g, color)} />
{/snippet}

{#snippet lootSpinPlate(lit: boolean, down: boolean)}
	<Sprite key="bbUiSpin" anchor={0.5} width={SPIN.r * 2} height={SPIN.r * 2} visible={!lit || down} tint={down ? 0xd9c2d0 : 0xffffff} roundPixels />
	<Sprite key="hhUiSpinLit" anchor={0.5} width={SPIN.r * 2} height={SPIN.r * 2} visible={lit && !down} roundPixels />
{/snippet}

{#snippet lootDisc(lit: boolean, down: boolean, active: boolean)}
	{@const width = SMALL_R * 2 * DISC_ART}
	{@const height = width * (313 / 303)}
	<Sprite key="bbUiButton" anchor={0.5} {width} {height} visible={!lit || down} tint={down ? 0x9b8fb0 : active ? 0xa8f6f6 : 0xffffff} roundPixels />
	<Sprite key="hhUiButtonLit" anchor={0.5} {width} {height} visible={lit && !down} roundPixels />
{/snippet}

<Container x={20}>
	{@render props.gameName()}
</Container>
<Container x={canvas.width - 20}>
	{@render props.logo()}
</Container>

<OnHotkey
	hotkey="Escape"
	disabled={!stateUi.menuOpen && !autoPanel}
	onpress={() => {
		stateUi.menuOpen = false;
		autoPanel = false;
	}}
/>

<!-- a click anywhere else closes the menu / autoplay panel. Mounted for good and
     only switched on while a panel is open (D2 item 1): pixi-svelte adds every
     node with addChild and nothing sorts by zIndex, so the template's {#if open}
     version was appended ABOVE the bar the moment a panel opened and swallowed
     the presses on the autoplay panel and on Spin. -->
<Rectangle
	zIndex={1}
	visible={stateUi.menuOpen || autoPanel}
	eventMode={stateUi.menuOpen || autoPanel ? 'static' : 'none'}
	alpha={0.001}
	anchor={0.5}
	backgroundColor={0x000000}
	width={canvas.width}
	height={canvas.height}
	x={canvas.width * 0.5}
	y={canvas.height * 0.5}
	onpointerup={() => {
		stateUi.menuOpen = false;
		autoPanel = false;
		dragging = null;
	}}
/>

<Container zIndex={2}>
	<MainContainer standard>
		<Container x={gx} y={gy} scale={s} alpha={barFade.current} visible={barFade.current > 0.01}>
			<!-- ── buy tile ───────────────────────────────────────────────────── -->
			{#if !replay && !hideBuy}
				<Container
					label="bar:buy"
					x={BUY.x + BUY.w / 2}
					y={BUY.y + BUY.h / 2}
					eventMode="static"
					cursor={buyDisabled ? 'default' : 'pointer'}
					alpha={buyDisabled ? 0.45 : 1}
					onpointerover={over('buy')}
					onpointerout={() => {
						out();
						up();
					}}
					onpointerdown={down('buy')}
					onpointerup={(e) => {
						up();
						if (e.pointerType === 'touch') hover = null;
						pressBuy();
					}}
				>
					<Rectangle anchor={0.5} width={BUY.w} height={BUY.h} alpha={0.001} backgroundColor={INK} />
					<Sprite key="hsBuyPlate" anchor={0.5} width={BUY.w} height={BUY.h} visible={!buyHovered} tint={pressed === 'buy' ? 0xc1d5db : 0xffffff} roundPixels />
					<Sprite key="hsBuyPlateLit" anchor={0.5} width={BUY.w} height={BUY.h} visible={buyHovered} roundPixels />
					<!-- ui/buy_plate.png: rivets at 0.16–0.22 of the plate from each edge. The glove sits between the top
					     rivets (0.17–0.63 down), the caption on the band above the bottom rivets (0.64–0.77), clear of both -->
					<Sprite key="bbBuyIconFg" anchor={0.5} y={-BUY.h * 0.1} width={BUY.h * 0.46} height={BUY.h * 0.46} roundPixels />
					<!-- measured once at full size (invisible), then drawn at the fitted whole-px size -->
					<Text
						alpha={0}
						anchor={0.5}
						text={activation ? say(gameText('activeOn')) : say(i18nDerived.buyBonus())}
						style={{ ...text(BUY_LABEL, INK), align: 'center' as const }}
						onresize={(m) => (buyLabelSize = { width: m.width, height: m.height })}
					/>
					<Text
						y={Math.round(BUY.h * 0.205)}
						anchor={0.5}
						roundPixels
						text={activation ? say(gameText('activeOn')) : say(i18nDerived.buyBonus())}
						style={{ ...text(fitSize(BUY_LABEL, buyLabelSize, BUY.w * 0.7, BUY.h * 0.13), activation ? NEON_CYAN : INK), align: 'center' as const }}
					/>
				</Container>
			{/if}

			<!-- ── console ────────────────────────────────────────────────────── -->
			<Container label="bar:console">
				<!-- the bar plate (hud/bar_plate.png 1540x263: racing-blue field, gold rim, bolted
				     round ends 146 px wide), nine-sliced so the ends never stretch: 150 px caps
				     left and right, 100 px top and bottom (two 150s would overrun the 263 px height) -->
				<!-- the taller replay console (PORTRAIT_REPLAY) keeps the normal one's rim
				     and end caps: only the field between them grows -->
				<NineSlice key="bbUiBar" x={PANEL.x} y={PANEL.y} width={PANEL.w} height={PANEL.h} slice={150} sliceY={100} k={(G === PORTRAIT_REPLAY ? PORTRAIT.PANEL.h : PANEL.h) / 263} />
			</Container>

			<!-- menu: three bars, an X while the menu is open -->
			<Container
				label="bar:menu"
				x={MENU_X}
				y={MID}
				eventMode="static"
				cursor="pointer"
				onpointerover={over('menu')}
				onpointerout={out}
				onpointerup={pressMenu}
			>
				<Rectangle anchor={0.5} width={84} height={92} alpha={0.001} backgroundColor={INK} />
				{@render faceIcon((g, color) => {
					g.clear();
					if (stateUi.menuOpen) {
						g.moveTo(-26, -26).lineTo(26, 26);
						g.moveTo(26, -26).lineTo(-26, 26);
						g.stroke({ width: 10, color, cap: 'round' });
					} else {
						for (const y of [-22, 0, 22]) pxRect(g, -34, y - 5, 68, 10, 5);
						g.fill(color);
					}
				}, iconColor('menu', stateUi.menuOpen))}
			</Container>

			{#if !replay}
				<Container
					label="bar:hero"
					x={G.HERO.x}
					y={G.HERO.y}
					eventMode={heroDisabled ? 'none' : 'static'}
					cursor={heroDisabled ? 'default' : 'pointer'}
					accessible={!heroDisabled}
					accessibleTitle={gameText('heroChange')}
					alpha={heroDisabled ? 0.52 : 1}
					onpointerover={over('hero')}
					onpointerout={() => { out(); up(); }}
					onpointerdown={down('hero')}
					onpointertap={() => { up(); pressHero(); }}
				>
					<Rectangle anchor={0.5} width={G.HERO.w} height={G.HERO.h} alpha={0.001} backgroundColor={INK} />
					<NineSlice key={hover === 'hero' && !heroDisabled && pressed !== 'hero' ? 'bbUiBuyLit' : 'bbUiBuy'}
						x={-G.HERO.w / 2} y={-G.HERO.h / 2} width={G.HERO.w} height={G.HERO.h}
						slice={144} k={G.HERO.h / 792} tint={pressed === 'hero' ? 0xd9c2d0 : 0xffffff} />
					<!-- the caption alone, two lines centred in the plate's face. hud/buy_plate.png is nine-sliced at the
					     plate's height, so its corner rivets stand 0.11–0.16 h in from each edge: the caption keeps
					     0.2 h clear of every side -->
					<Text
						alpha={0}
						anchor={0.5}
						text={heroLabel}
						style={fitLabel(HERO_LABEL, INK, G.HERO.w - G.HERO.h * 0.4)}
						onresize={(m) => (heroLabelSize = { width: m.width, height: m.height })}
					/>
					<Text
						anchor={0.5}
						roundPixels
						text={heroLabel}
						style={fitLabel(fitSize(HERO_LABEL, heroLabelSize, G.HERO.w - G.HERO.h * 0.4, G.HERO.h * 0.6), INK, G.HERO.w - G.HERO.h * 0.4)}
					/>
				</Container>
			{/if}

			<!-- balance, and the win beside it while one is showing -->
			<Container x={BAL_X} y={MID} scale={readoutScale} visible={!hasSummary}>
				<!-- side by side (always mounted: its widths decide `stacked`) -->
				<Container visible={!stacked}>
					<Text
						y={tiny ? -34 : -26}
						anchor={{ x: 0, y: 0.5 }}
						text={replay ? '' : say(i18nDerived.balance())}
						style={rtext(24, CAPTION)}
						onresize={({ width }) => (balanceLabelWidth = width)}
					/>
					<Text
						y={tiny ? 17 : 14}
						anchor={{ x: 0, y: 0.5 }}
						text={replay ? '' : balanceText}
						style={rtext(42, VALUE)}
						onresize={({ width }) => (balanceWidth = width)}
					/>
					{#if showWin}
						<Text x={winX} y={tiny ? -34 : -26} anchor={{ x: 0, y: 0.5 }} text={say(i18nDerived.win())} style={rtext(24, CAPTION)} />
						<Text
							x={winX}
							y={tiny ? 17 : 14}
							anchor={{ x: 0, y: 0.5 }}
							text={winText}
							style={rtext(42, WIN_VALUE)}
							onresize={({ width }) => (winWidth = width)}
						/>
					{/if}
				</Container>
				<!-- 1126L: pop-out S after a win, BALANCE and WIN as two rows (caption, then amount) -->
				{#if showWin}
					<Container visible={stacked}>
						<Text
							y={-25}
							anchor={{ x: 0, y: 0.5 }}
							text={say(i18nDerived.balance())}
							style={rtext(24, CAPTION)}
							onresize={({ width }) => (stackBalanceLabelWidth = width)}
						/>
						<Text
							x={stackLabelWidth + 12}
							y={-25}
							anchor={{ x: 0, y: 0.5 }}
							text={replay ? '' : balanceText}
							style={rtext(STACK_VALUE, VALUE)}
							onresize={({ width }) => (stackBalanceWidth = width)}
						/>
						<Text
							y={25}
							anchor={{ x: 0, y: 0.5 }}
							text={say(i18nDerived.win())}
							style={rtext(24, CAPTION)}
							onresize={({ width }) => (stackWinLabelWidth = width)}
						/>
						<Text
							x={stackLabelWidth + 12}
							y={25}
							anchor={{ x: 0, y: 0.5 }}
							text={winText}
							style={rtext(STACK_VALUE, WIN_VALUE)}
							onresize={({ width }) => (stackWinWidth = width)}
						/>
					</Container>
				{/if}
			</Container>

			<!-- bet box: caption, stake, level track -->
			<Container
				label="bar:bet"
				x={betBoxX}
				y={BETBOX.y}
				visible={!hasSummary}
				eventMode="static"
				cursor={idle && !replay ? 'pointer' : 'default'}
				alpha={idle || autoRunning ? 1 : 0.55}
				onpointerover={over('bet')}
				onpointerout={() => {
					out();
					up();
				}}
				onpointerdown={down('bet')}
				onpointerupoutside={up}
				onpointerup={(e) => {
					up();
					openBetMenu(e);
				}}
			>
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						// Hover / press light the box's own rim and lift its indigo one
						// step; the box never turns into a pale filled block (self-check
						// 2026-11-14 H3: it used to flip to solid parchment with ink text).
						pxRect(g, 0, 0, betBoxW, BETBOX.h, BETBOX.r);
						g.fill({ color: betLit ? BOX_LIT : BOX });
						g.stroke({ width: betLit ? 3 : 2, color: betLit ? GOLD_LIGHT : GOLD_DARK });
						// level track
						pxRect(g, 4, BETBOX.h - 11, betBoxW - 8, 7, 3.5);
						g.fill({ color: TRACK });
						pxRect(g, 4, BETBOX.h - 11, Math.max(14, (betBoxW - 8) * levelFrac), 7, 3.5);
						g.fill({ color: betLit ? GOLD_LIGHT : GOLD });
					}}
				/>
				<Container x={betBoxW / 2} y={tiny ? 27 : 31} scale={betCaptionScale}>
					<Text
						anchor={0.5}
						text={say(i18nDerived.betAmount())}
						style={rtext(22, betLit ? GOLD_LIGHT : CAPTION)}
						onresize={({ width }) => (betCaptionWidth = width)}
					/>
				</Container>
				<Container x={betBoxW / 2} y={tiny ? 69 : 66} scale={betValueScale}>
					<Text
						anchor={0.5}
						text={numberToCurrencyString(stateBetDerived.betCost())}
						style={rtext(36, betLit ? GOLD_LIGHT : VALUE)}
						onresize={({ width }) => (betValueWidth = width)}
					/>
				</Container>
			</Container>

			<!-- replay: mode, base bet, multiplier, real cost, payout, total win
			     (mounted for good, switched by `visible`: see the halo note above) -->
			<Container label="bar:replay-summary" visible={hasSummary}>
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						for (let c = 1; c < sumCols; c++) {
							const x = SUM_X0 + sumCellW * c;
							g.moveTo(x, MID - (sumRows === 1 ? 40 : 84));
							g.lineTo(x, MID + (sumRows === 1 ? 40 : 84));
						}
						g.stroke({ width: 2, color: RULE, alpha: 0.6 });
					}}
				/>
				{#each consoleRows as row, i (i)}
					{@const cell = sumCell(i)}
					<Text
						x={cell.x}
						y={cell.captionY}
						anchor={0.5}
						scale={sumCaptionScale}
						text={say(row.label)}
						style={rtext(sideSummary ? 34 : sumRows === 1 ? 22 : 24, CAPTION)}
						onresize={({ width }) => {
							sumCaptionW[i] = width;
						}}
					/>
					<Text
						x={cell.x}
						y={cell.valueY}
						anchor={0.5}
						scale={sumValueScale(i)}
						text={row.value}
						style={rtext(sideSummary ? 48 : sumRows === 1 ? 32 : 34, row.tone === 'win' ? WIN_VALUE : VALUE)}
						onresize={({ width }) => {
							sumValueW[i] = width;
						}}
					/>
				{/each}
			</Container>

			<!-- stake up / down -->
			{#if !replay}
				{#each steppers as c (c.k)}
					<Container
						label={`bar:${c.k}`}
						x={CHEV_X}
						y={c.y}
						eventMode="static"
						cursor={c.dis ? 'default' : 'pointer'}
						alpha={c.dis ? 0.35 : 1}
						onpointerover={over(c.k)}
						onpointerout={() => {
							out();
							c.rep.stop();
						}}
						onpointerdown={() => {
							pressed = c.k;
							c.rep.start();
						}}
						onpointerup={() => {
							up();
							c.rep.stop();
							step(c.dir);
						}}
					>
						<Rectangle anchor={0.5} width={75} height={48} alpha={0.001} backgroundColor={INK} />
						{@render faceIcon((g, color) => drawChevron(g, c.dir > 0, color), iconColor(c.k, false, c.dis))}
					</Container>
				{/each}
			{/if}

			<!-- ── spin: the illuminated roundel ─────────────────────────────── -->
			{#if bareReplay}
				<!-- nothing to press: the round plays once from the replay card -->
			{:else if replay}
				<!-- replay again: the same roundel with a replay mark. The shared
				     ButtonReplay's rules (dead while the round runs; a press re-seeds the
				     round through stateReplay.startRequested, ResumeBet.svelte), drawn
				     here because its face is the old bar's ochre disc with a small icon. -->
				{@const replayDead = stateReplay.running}
				{@const replayLit = hover === 'replay' && !replayDead}
				<Container
					label="bar:spin"
					x={SPIN.x}
					y={SPIN.y}
					hitArea={spinHit}
					eventMode="static"
					cursor={replayDead ? 'default' : 'pointer'}
					onpointerover={over('replay')}
					onpointerout={() => {
						out();
						spinUp();
					}}
					onpointerdown={() => { if (!replayDead) spinDown('replay'); }}
					onpointerupoutside={spinUp}
					onpointerup={(e) => {
						spinUp();
						if (e.pointerType === 'touch') hover = null;
						if (replayDead) return;
						context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
						stateReplay.waiting = false;
						stateReplay.startRequested = true;
					}}
				>
					<Rectangle anchor={0.5} width={SPIN.r * 2} height={SPIN.r * 2} alpha={0.001} backgroundColor={INK} />
					<Container label="bar:spin-face" eventMode="none" scale={spinScale.current}>
						{@render lootSpinPlate(replayLit, pressed === 'replay')}
						{@render faceIcon((g, color) => drawReplayIcon(g, SPIN.r * 0.34, color), iconColor('replay', replayLit, replayDead))}
					</Container>
				</Container>
			{:else}
				<ButtonBetProvider>
					{#snippet children({ key, onpress })}
						{@const stopping = key === 'stop_default' || key === 'stop_disabled'}
						<!-- a player who cannot afford the bet is TOLD SO (D2 item 4,
						     stateConfig.explainInsufficientBalance, [222]): the disc stays
						     pressable then and opens the notice, as the shared ButtonBet does -->
						{@const explainsShort = key === 'spin_disabled' && cannotAfford && explains && idle}
						{@const dis = (key === 'spin_disabled' && !explainsShort) || key === 'stop_disabled'}
						{@const press = () => {
							if (autoPanel && idle) {
								startAuto();
								return;
							}
							if (cannotAfford && explains && idle) {
								stateModal.modal = { name: 'message', message: 'insufficientFunds' };
								return;
							}
							onpress();
						}}
						{@const lit = hover === 'spin' && !dis}
						<!-- Engine [228]: Space is harmless inside a panel. With the autoplay
						     or menu panel open it only closes the panel; it used to start
						     autoplay (the panel's preselected rounds) or place a bet with the
						     menu still open (self-check 2026-11-12). Pressing Spin with the
						     autoplay panel open still starts it: that is the panel's own
						     confirm, a deliberate click. -->
						<OnHotkey
							hotkey="Space"
							disabled={stateModal.modal !== null || stateUi.menuOpen || autoPanel || heroPickUi.open || !heroPick.picked || (cannotAfford && !explains)}
							onpress={() => { if (!dis) spinKeyPulse(); press(); }}
						/>
						<OnHotkey
							hotkey="Space"
							disabled={stateModal.modal !== null || (!stateUi.menuOpen && !autoPanel)}
							onpress={() => {
								stateUi.menuOpen = false;
								autoPanel = false;
							}}
						/>
						<Container
							label="bar:spin"
							x={SPIN.x}
							y={SPIN.y}
							hitArea={spinHit}
							eventMode="static"
							cursor={dis ? 'default' : 'pointer'}
							onpointerover={over('spin')}
							onpointerout={() => {
								out();
								spinUp();
							}}
							onpointerdown={() => { if (!dis) spinDown('spin'); }}
							onpointerupoutside={spinUp}
							onpointerup={(e) => {
								spinUp();
								if (e.pointerType === 'touch') hover = null;
								if (!dis) press();
							}}
						>
							<Rectangle anchor={0.5} width={SPIN.r * 2} height={SPIN.r * 2} alpha={0.001} backgroundColor={INK} />
							<Container label="bar:spin-face" eventMode="none" scale={spinScale.current}>
							{@render lootSpinPlate(lit, pressed === 'spin')}
							{#if autoRunning}
								{@const well = SPIN.r * ROUNDEL_WELL}
								{#if stateBet.autoSpinsCounter === Infinity}
									<Graphics y={-well * 0.12} draw={(g: PixiGraphics) => drawInfinity(g, well * 1.15, lit ? GOLD_LIGHT : BONE)} />
								{:else}
									<Text
										y={-well * 0.12}
										anchor={0.5}
										text={String(stateBet.autoSpinsCounter)}
										style={text(stateBet.autoSpinsCounter > 99 ? well * 0.58 : well * 0.78, lit ? GOLD_LIGHT : BONE)}
									/>
								{/if}
								{#if autoRunSize === '∞'}
									<Graphics y={well * 0.6} draw={(g: PixiGraphics) => drawInfinity(g, well * 0.42, GOLD)} />
								{:else}
									<Text y={well * 0.6} anchor={0.5} text={autoRunSize} style={text(well * 0.3, GOLD)} />
								{/if}
							{:else}
								{#if stopping}
									{@render faceIcon(drawStopIcon, iconColor('spin', false, dis))}
								{:else}
									<Container rotation={spinAngle}>
										{@render faceIcon((g, color) => drawSpinIcon(g, SPIN.r * 0.34, color, autoPanel), iconColor('spin', false, dis))}
									</Container>
								{/if}
							{/if}
							</Container>
						</Container>
					{/snippet}
				</ButtonBetProvider>
			{/if}

			{#if !replay}
				<Container
					label="bar:auto"
					accessible
					accessibleTitle={i18nDerived.autoSpin()}
					x={G.AUTO.x}
					y={G.AUTO.y}
					eventMode="static"
					cursor={autoDisabled && !autoRunning ? 'default' : 'pointer'}
					alpha={autoDisabled && !autoRunning ? 0.45 : 1}
					onpointerover={over('auto')}
					onpointerout={() => { out(); up(); }}
					onpointerdown={down('auto')}
					onpointerup={() => { up(); pressAuto(); }}
				>
					<Rectangle anchor={0.5} width={SMALL_R * 2} height={SMALL_HEIGHT} alpha={0.001} backgroundColor={INK} />
					{@render lootDisc((hover === 'auto' || autoPanel) && !autoDisabled, pressed === 'auto', autoRunning)}
					<Graphics draw={(g) => drawAutoIcon(g, SMALL_R * 0.5, INK)} />
				</Container>
			{/if}
			<Container
				label="bar:turbo"
				accessible
				accessibleTitle={i18nDerived.turbo()}
				x={replay && !portrait ? G.AUTO.x : G.TURBO.x}
				y={replay && !portrait ? MID : G.TURBO.y}
				eventMode="static"
				cursor="pointer"
				onpointerover={over('turbo')}
				onpointerout={() => {
					out();
					up();
				}}
				onpointerdown={down('turbo')}
				onpointerup={() => {
					up();
					pressTurbo();
				}}
			>
				<Rectangle anchor={0.5} width={SMALL_R * 2} height={SMALL_HEIGHT} alpha={0.001} backgroundColor={INK} />
				{@render lootDisc(hover === 'turbo', pressed === 'turbo', false)}
				<Graphics visible={stateBet.isTurbo && pressed !== 'turbo'} draw={(g) => {
					g.clear();
					g.circle(0, 0, SMALL_R * 0.8).fill(hover === 'turbo' ? WINE : INK);
					g.stroke({ color: GOLD, width: 3 });
				}} />
				<Graphics draw={(g) => drawBolt(g, SMALL_R * 0.6, stateBet.isTurbo && pressed !== 'turbo' ? GOLD_LIGHT : INK)} />
			</Container>

			<!-- ── autoplay rounds panel ──────────────────────────────────────── -->
			{#if autoPanel}
				{@const P = {
					w: 488,
					h: 288,
					...(portrait
						? { x: G.W / 2 - 244 * POP, y: G.SPIN.y - G.SPIN.r - 24 - 288 * POP }
						: { x: G.W - 488 * popAuto, y: G.PANEL.y - 16 - 288 * popAuto }),
				}}
				<Container
					label="bar:autoPanel"
					x={P.x}
					y={P.y}
					scale={portrait ? POP : popAuto}
					eventMode="static"
					alpha={panelFade}
					onpointerup={(e) => e.stopPropagation()}
				>
					<Graphics
						draw={(g: PixiGraphics) => {
							g.clear();
							pxRect(g, 0, 0, P.w, P.h, 12);
							g.fill({ color: SLATE });
							// pixel plate edge: an ink outline with a brass rim inside it, as hud/panel.png
							g.stroke({ width: 6, color: INK_DEEP });
							pxRect(g, 3, 3, P.w - 6, P.h - 6, 10);
							g.stroke({ width: 2, color: GOLD_DARK, alignment: 1 });
						}}
					/>
					<Text x={P.w / 2} y={30} anchor={0.5} text={say(i18nDerived.autoSpin())} style={text(26, VALUE)} />
					<!-- 22 everywhere: at 17 the subtitle was 7.8 px on Pop-out L 800x450 (recheck 2026-11-17) -->
					<Text
						x={P.w / 2}
						y={58}
						anchor={0.5}
						text={say(stateI18nDerived.translate('NUMBER OF ROUNDS'))}
						style={text(22, STEEL, SEMI)}
					/>
					{#each AUTO_OPTIONS as o, i (o)}
						{@const cx = 16 + (i % 3) * 156}
						{@const cy = 84 + Math.floor(i / 3) * 66}
						{@const sel = stateUi.autoSpinsText === o}
						<Container
							x={cx}
							y={cy}
							eventMode="static"
							cursor="pointer"
							onpointerover={over(`r${o}`)}
							onpointerout={out}
							onpointertap={(e) => {
								e.stopPropagation();
								pickRounds(o);
							}}
						>
							<Graphics
								draw={(g: PixiGraphics) => {
									g.clear();
									pxRect(g, 0, 0, 148, 56, 8);
									g.fill({ color: sel ? GOLD : hover === `r${o}` ? CELL_HOVER : CELL });
									if (!sel) g.stroke({ width: 1.5, color: GUNMETAL_DARK });
								}}
							/>
							{#if o === '∞'}
								<!-- drawn: Saira has no ∞ (see drawInfinity) -->
								<Graphics x={74} y={28} draw={(g: PixiGraphics) => drawInfinity(g, 34, sel ? INK : VALUE)} />
							{:else}
								<Text x={74} y={28} anchor={0.5} text={o} style={text(23, sel ? INK : VALUE)} />
							{/if}
						</Container>
					{/each}
					<Container
						x={328}
						y={216}
						eventMode="static"
						cursor="pointer"
						onpointerover={over('start')}
						onpointerout={out}
						onpointertap={(e) => {
							e.stopPropagation();
							startAuto();
						}}
					>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								pxRect(g, 0, 0, 148, 56, 8);
								g.fill({ color: hover === 'start' ? GOLD_LIGHT : GOLD });
								g.stroke({ width: 2, color: INK });
							}}
						/>
						<Text x={74} y={28} anchor={0.5} text={say(gameText('start'))} style={text(22, INK)} />
					</Container>
				</Container>
			{/if}
		</Container>
	</MainContainer>
</Container>

<!-- ── replay on pop-out S: the cost and the payout beside the housing ───── -->
{#if sideSummary}
	<Container label="bar:replay-side" zIndex={2} alpha={barFade.current}>
		{#each sideSummary.cols as col, c (c)}
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					pxRect(g, col.x0, col.y0, col.w, col.h, 6);
					g.fill({ color: POPUP });
					g.stroke({ width: 1.5, color: RULE });
					// a hairline between the rows, so each caption reads with its own value
					for (let j = 1; j < col.rows.length; j++) {
						const y = col.y0 + SIDE.pad + j * sideSummary.item - 1;
						g.moveTo(col.x0 + 8, y);
						g.lineTo(col.x0 + col.w - 8, y);
					}
					g.stroke({ width: 1, color: RULE, alpha: 0.45 });
				}}
			/>
			{#each col.rows as row, j (row.k)}
				{@const top = col.y0 + SIDE.pad + j * sideSummary.item}
				<Text
					x={col.cx}
					y={top}
					anchor={{ x: 0.5, y: 0 }}
					scale={sideCaptionScale}
					text={say(row.label)}
					style={sideCaptionStyle ?? undefined}
				/>
				<Text
					x={col.cx}
					y={top + (sideMetrics[row.k]?.ch ?? sideSummary.caption * 1.2) * sideCaptionScale - 1}
					anchor={{ x: 0.5, y: 0 }}
					scale={sideValueScale(row.k)}
					text={row.value}
					style={text(sideSummary.value, row.tone === 'win' ? WIN_VALUE : VALUE)}
				/>
			{/each}
		{/each}
	</Container>
{/if}

<!-- ── menu panel: rises out of the console above the menu button ───────── -->
{#if stateUi.menuOpen}
	<Container zIndex={3}>
		<MainContainer standard>
			<Container x={gx} y={gy} scale={s}>
				<Container label="bar:menuPanel" x={MENU.x} y={menuTop} scale={popMenu} eventMode="static" alpha={panelFade}>
					<Graphics
						draw={(g: PixiGraphics) => {
							g.clear();
							pxRect(g, 0, 0, MENU.w, MENU.row * MENU_ROWS + 24, 12);
							// opaque (D2 item 5): at 0.96 the board's symbols showed through
							g.fill({ color: SLATE });
							// pixel plate edge: an ink outline with a brass rim inside it, as hud/panel.png
							g.stroke({ width: 6, color: INK_DEEP });
							pxRect(g, 3, 3, MENU.w - 6, MENU.row * MENU_ROWS + 18, 10);
							g.stroke({ width: 2, color: GOLD_DARK, alignment: 1 });
						}}
					/>
					{#each menuRows as row, i (row.k)}
						<Container
							y={12 + i * MENU.row}
							eventMode="static"
							cursor="pointer"
							onpointerover={over(row.k)}
							onpointerout={out}
							onpointerup={() => openModal(row.k)}
						>
							<Rectangle x={8} width={MENU.w - 16} height={MENU.row} alpha={hover === row.k ? 0.16 : 0.001} backgroundColor={GOLD} />
							<Sprite key={row.icon} anchor={0.5} x={46} y={MENU.row / 2} width={48} height={48} />
							<Text
								x={86}
								y={MENU.row / 2}
								anchor={{ x: 0, y: 0.5 }}
								text={say(row.label)}
								style={text(tiny ? 29 : 24, hover === row.k ? GOLD_LIGHT : VALUE)}
							/>
						</Container>
					{/each}
					{#each sliders as sl, j (sl.k)}
						{@const ry = 12 + (3 + j) * MENU.row}
						<Container
							y={ry}
							eventMode="static"
							cursor="pointer"
							onpointerdown={(e) => {
								dragging = sl.k;
								setVolume(sl.k, e.getLocalPosition(e.currentTarget).x);
							}}
							onglobalpointermove={(e) => {
								if (dragging === sl.k) setVolume(sl.k, e.getLocalPosition(e.currentTarget).x);
							}}
							onpointerup={() => (dragging = null)}
							onpointerupoutside={() => (dragging = null)}
						>
							<Rectangle width={MENU.w} height={MENU.row} alpha={0.001} backgroundColor={0x000000} />
							{#if sl.k === 'sfx'}
								<!-- the HUD's own speaker, not the 🔊 emoji (D2 item 5) -->
								<Sprite key="hhIconSoundOnLight" anchor={0.5} x={46} y={MENU.row / 2} width={44} height={44} />
							{:else}
								<Container x={46} y={MENU.row / 2}>
									<Graphics draw={(g: PixiGraphics) => drawNote(g, 30)} />
								</Container>
							{/if}
							<Graphics
								draw={(g: PixiGraphics) => {
									g.clear();
									const y = MENU.row / 2;
									pxRect(g, SLIDER.x0, y - 4, SLIDER.x1 - SLIDER.x0, 8, 4);
									g.fill({ color: TRACK });
									const x = SLIDER.x0 + ((SLIDER.x1 - SLIDER.x0) * sl.value) / 100;
									pxRect(g, SLIDER.x0, y - 4, x - SLIDER.x0, 8, 4);
									g.fill({ color: GOLD });
									pxRect(g, x - 13, y - 13, 26, 26, 8);
									g.fill({ color: BONE });
									g.stroke({ width: 3, color: INK });
								}}
							/>
						</Container>
					{/each}
				</Container>
			</Container>
		</MainContainer>
	</Container>
{/if}
