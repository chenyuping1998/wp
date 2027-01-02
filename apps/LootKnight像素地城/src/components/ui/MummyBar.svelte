<script lang="ts">
	// The bet bar, v3 (house-rules D2; the template and its fixes came through Dragon Tide and Wild Alchemy): buy tile,
	// console with menu, readouts, bet box and steppers, the spin button hanging over it, autoplay over turbo.
	// Geometry: ./mummyBarGeometry.ts.
	//
	// 12-26 (Stake: "standard fonts, emoji icons or gradient fills"): every piece is the game's own art on the dot grid
	// (design/build_ui_kit.py, game/plates.ts): a stone ledge bound in gold, an enamelled shield to spin, a treasure niche
	// to buy, and the lettering of game/displayText.ts and pixelText.ts. What the browser's type still sets: amounts too
	// long for whole dots, and everything on a pop-out S window (`tiny`).
	import { Tween } from 'svelte/motion';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Graphics, Rectangle, Sprite, Text, REM, getContextApp } from 'pixi-svelte';
	import Plate from '../Plate.svelte';
	import PixelText from '../PixelText.svelte';
	import DisplayText from '../DisplayText.svelte';
	import BarFigures from './BarFigures.svelte';
	import { CanvasTextMetrics, TextStyle, type Graphics as PixiGraphics } from 'pixi.js';
	import {
		stateBet,
		stateBetDerived,
		stateConfig,
		stateModal,
		stateReplay,
		stateUrlDerived,
		stateUi,
		AUTO_SPINS_TEXT_OPTION_MAP,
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
	import { BOARD_ART_DOT } from '../../game/constants';
	import { figuresWide, settingThatFits, type FigureSetting } from '../../game/barFigures';
	import { dotsWide } from '../../game/pixelText';
	import { barFootprint } from '../../game/barFootprint.svelte';
	import { barSheets, type SheetControl } from '../../game/barSheets.svelte';
	import { castTopStd, housingRect, landscapeLogoBox } from '../../game/cornerLogo';
	import { canvasLine, gameText } from '../../game/i18nText';
	import { BONE, GOLD, GOLD_DARK, GOLD_LIGHT } from '../../game/palette';
	import { barGroup, barBoost, isTinyLandscape, TINY_TEXT, type BarKeepOut } from './mummyBarGeometry';

	const props: LayoutUiProps = $props();
	const context = getContext();
	const pixiApp = getContextApp();

	const CAPTION = GOLD; // BALANCE / WIN / BET
	const VALUE = BONE; // figures
	const WIN_VALUE = GOLD_LIGHT; // the money, warm and loud
	/** the browser's type, where the dots do not fit */
	const FONT = '"Saira", "Arial Narrow", Arial, sans-serif';
	const BOLD = '700';
	const SEMI = '600';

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
	const BUY = $derived(G.BUY);
	const PANEL = $derived(G.PANEL);
	const MID = $derived(G.MID);
	const BETBOX = $derived(G.BETBOX);
	const CHEV_X = $derived(G.CHEV_X);
	const SPIN = $derived(G.SPIN);
	const SMALL_R = $derived(G.SMALL_R);
	// touch targets reach past the drawn disc: ~44 CSS px on a phone either way
	const HIT_R = $derived(SMALL_R + 18);

	// ── the dot grid ───────────────────────────────────────────────────────────
	const resolution = pixiApp.stateApp.pixiApplication?.renderer.resolution ?? 1;
	/** css pixels to a unit of the group */
	const unit = $derived(s * box.scale);
	const boardDot = $derived(BOARD_ART_DOT * context.stateGameDerived.boardLayout().scale * context.stateLayoutDerived.mainLayout().scale);
	/** the board's dot in whole pixels of the screen, in the group's units */
	const DOT = $derived(Math.max(1, Math.round(boardDot * resolution)) / resolution / unit);
	// in the middle of the left block, whatever the dot comes to on this screen; the readouts past it
	const MENU_X = $derived(PANEL.x + 15.5 * DOT);
	const BAL_X = $derived(Math.max(G.BAL_X, PANEL.x + 39 * DOT));
	const DISC_X = $derived(portrait ? G.AUTO.x : PANEL.x + PANEL.w - 15.5 * DOT);
	/** the dot of a round piece whose art is `art` dots wide and that stands `size` units wide */
	const dotFor = (size: number, art: number) => {
		const pixels = ((size * unit) / art) * resolution;
		return (pixels < 1 ? pixels : Math.round(pixels)) / resolution / unit;
	};
	/** the lettering's: finer than the art, as large as a caption over an amount (23 dots) leaves it on the console */
	const TYPE = $derived.by(() => {
		const want = Math.ceil(Math.max(1.34, boardDot * 0.6) * resolution - 0.05);
		const most = Math.floor(((Math.min(PANEL.h, 142) * unit * 0.66) / 23) * resolution);
		return Math.max(1, Math.min(want, most)) / resolution / unit;
	});

	// Tell whoever needs it where the bar stands (game/barFootprint.svelte.ts):
	// canvas px of the console's top, of the highest piece right of the housing
	// (where the side figure stands), and the fitted scale.
	$effect(() => {
		const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
		const px = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
		const right = housingRect(context).right;
		const tops = [
			{ x1: G.SPIN.x + G.SPIN.r, top: G.SPIN.y - G.SPIN.r },
			{ x1: G.AUTO.x + G.SMALL_R, top: G.AUTO.y - G.SMALL_R },
			{ x1: G.TURBO.x + G.SMALL_R, top: G.TURBO.y - G.SMALL_R },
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

	// tell the shared space-hold a panel is open (Engine [228])
	$effect(() => {
		stateUi.barPanelOpen = barSheets.auto;
	});
	// the stake list, autoplay and the menu are DOM panels on the console (ui/BarSheet.svelte): where their controls are
	barSheets.anchor = (control: SheetControl) => {
		const at = pixiApp.stateApp.pixiApplication?.canvas.getBoundingClientRect();
		const px = (x: number) => (at?.left ?? 0) + canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
		const [left, right] = control === 'menu' ? [PANEL.x, PANEL.x + 1] : control === 'auto' ? [PANEL.x, PANEL.x + PANEL.w] : [BETBOX.x, CHEV_X + 60];
		return { left: px(left), right: px(right), top: (at?.top ?? 0) + canvas.height / 2 + (gy + PANEL.y * s - box.height / 2) * box.scale };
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

	// bet level track: where the stake sits on the server's ladder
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
	const openBetMenu = () => {
		if (!idle || replay) return;
		barSheets.auto = false;
		stateUi.menuOpen = false;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateModal.modal = { name: 'betAmountMenu' };
	};

	// ── buy tile (ButtonBuyBonus's rules; this game has no 'activate' mode) ────
	const buyDisabled = $derived(!idle);
	const pressBuy = () => {
		if (buyDisabled) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateModal.modal = { name: 'buyBonus' };
	};

	// ── autoplay: an inline rounds panel, started from the spin button ────────
	const autoDisabled = $derived(stateBet.isSpaceHold || (!idle && !autoRunning) || (cannotAfford && !explains));
	const pressAuto = () => {
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		if (autoRunning) {
			stateBet.autoSpinsCounter = 0;
			return;
		}
		if (autoDisabled) return;
		stateUi.menuOpen = false;
		barSheets.auto = !barSheets.auto;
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
		barSheets.auto = false;
		context.eventEmitter.broadcast({ type: 'autoBet' });
	};
	barSheets.startAuto = startAuto;
	$effect(() => {
		if (!idle) barSheets.auto = false;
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
			barSheets.auto = true;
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
		barSheets.auto = false;
	};
	// ── the arrows turn in twelfths of a half turn while the reels run, and on to their resting place after ──
	let arrow = $state(0);
	const spinning = $derived(!idle);
	$effect(() => {
		const id = setInterval(() => {
			if (spinning || arrow) arrow = (arrow + 1) % 12;
		}, 48);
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

	// ── the amounts on the dot grid ────────────────────────────────────────────
	const betText = $derived(numberToCurrencyString(stateBetDerived.betCost()));
	const shownBalance = $derived(replay ? '-' : balanceText);
	const words = $derived({ balance: say(i18nDerived.balance()), win: say(i18nDerived.win()), bet: say(i18nDerived.betAmount()) });
	/** a place for a small win is always kept, so that the balance does not change its size when one comes */
	const winKept = $derived(showWin ? winText : bookEventAmountToCountUpString(0, 0));
	const balanceWide = (setting: FigureSetting) => Math.max(dotsWide(words.balance) * TYPE, figuresWide(shownBalance, setting));
	const winWide = (setting: FigureSetting) => Math.max(dotsWide(words.win) * TYPE, figuresWide(winKept, setting));
	const betWide = (setting: FigureSetting) => Math.max(BETBOX.w, figuresWide(betText, setting) + 10 * TYPE);
	/** one setting for balance, win and bet; none (pop-out S, amounts too long for dots): the browser's type */
	const setting = $derived.by(() =>
		tiny
			? undefined
			: settingThatFits(
					(set) => balanceWide(set) + 10 * TYPE + winWide(set) <= betRight - betWide(set) - READ_GAP - BAL_X,
					TYPE,
					1 / resolution / unit,
					1 / unit,
				),
	);
	const grid = $derived(setting ?? { metal: false, dot: TYPE });
	const betW = $derived(setting ? betWide(setting) : betBoxW);
	const betX = $derived(betRight - betW);
	/** a caption's and an amount's middle on the console: 7 dots, 3 of air, 14 dots */
	const ROWS = $derived({ caption: -8.5 * TYPE, value: 5 * TYPE });
	const winAt = $derived(balanceWide(grid) + 10 * TYPE);

	// ── the pieces' own dots ───────────────────────────────────────────────────
	const SHIELD = $derived(dotFor(SPIN.r * 2, 55));
	const DISC = $derived(dotFor(SMALL_R * 2, 23));
	const TILE = $derived(dotFor(BUY.w, 50));
	const STEP_DOT = $derived(Math.min(DOT, 55 / 16));
	const count = $derived(stateBet.autoSpinsCounter);

	// the buy tile's chest: the game's own, lid up while the pointer is on it
	let lid = $state(0);
	const buyLit = $derived(hover === 'buy' && !buyDisabled);
	$effect(() => {
		const id = setInterval(() => {
			if (buyLit ? lid < 8 : lid > 0) lid = buyLit ? lid + 1 : lid === 8 ? 9 : lid === 13 ? 0 : lid > 8 ? lid + 1 : 0;
		}, 62);
		return () => clearInterval(id);
	});
	const chest = $derived(`hhKILLa${String(lid).padStart(2, '0')}`);
</script>

<Container x={20}>
	{@render props.gameName()}
</Container>
<Container x={canvas.width - 20}>
	{@render props.logo()}
</Container>

<Container zIndex={2}>
	<MainContainer standard>
		<Container x={gx} y={gy} scale={s} alpha={barFade.current} visible={barFade.current > 0.01}>
			<!-- ── buy: a treasure niche, the chest opens under the pointer ────── -->
			{#if !replay && !hideBuy}
				<Container
					label="bar:buy"
					x={BUY.x + BUY.w / 2}
					y={BUY.y + BUY.h / 2 + (pressed === 'buy' && !buyDisabled ? TILE : 0)}
					eventMode="static"
					cursor={buyDisabled ? 'default' : 'pointer'}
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
					<Rectangle anchor={0.5} width={BUY.w} height={BUY.h} alpha={0.001} backgroundColor={0x000000} />
					<Sprite key={buyLit ? 'ui_bt_tile_lit' : 'ui_bt_tile'} anchor={0.5} scale={TILE} tint={buyDisabled ? 0x747486 : 0xffffff} />
					<!-- its art stands 12 dots above the foot of a 72 dot canvas -->
					<Sprite key={chest} anchor={0.5} y={-8 * TILE} scale={TILE} tint={buyDisabled ? 0x747486 : 0xffffff} />
					<!-- what it is, in so many words (user 2027-01-01: without them nobody can tell) -->
					<Sprite key={buyLit ? 'ui_bt_sign_lit' : 'ui_bt_sign'} anchor={0.5} y={16.5 * TILE} scale={TILE} tint={buyDisabled ? 0x747486 : 0xffffff} />
					<PixelText y={15 * TILE} text={stateUrlDerived.social() ? 'GET BONUS' : 'BUY BONUS'} dot={TILE} fill={buyDisabled ? 0xa3b7c9 : BONE} shadow={0x681d36} maxWidth={55 * TILE} />
				</Container>
			{/if}

			<!-- ── console ────────────────────────────────────────────────────── -->
			<Container label="bar:console">
				<Plate name="pl_console" x={PANEL.x} y={PANEL.y} width={PANEL.w} height={PANEL.h} dot={DOT} />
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
				<Rectangle anchor={0.5} width={90} height={90} alpha={0.001} backgroundColor={0x000000} />
				<Sprite key={`ui_ic_${stateUi.menuOpen ? 'close' : 'menu'}${hover === 'menu' ? '_lit' : ''}`} anchor={0.5} scale={DOT} />
			</Container>

			<!-- balance, and the win beside it while one is showing -->
			<Container x={BAL_X} y={MID} visible={!hasSummary && !!setting}>
				<PixelText y={ROWS.caption} anchor={0} text={words.balance} dot={TYPE} fill={CAPTION} />
				<BarFigures y={ROWS.value} anchor={0} text={shownBalance} setting={grid} />
				<Container label={setting ? 'lk-win-target' : ''} x={winAt + 17 * TYPE} y={ROWS.value}>{null}</Container>
				<Container visible={showWin}>
					<PixelText x={winAt} y={ROWS.caption} anchor={0} text={words.win} dot={TYPE} fill={CAPTION} />
					<BarFigures x={winAt} y={ROWS.value} anchor={0} text={winText} metal="gold" setting={grid} />
				</Container>
			</Container>
			<!-- the same in the browser's type -->
			<Container x={BAL_X} y={MID} scale={readoutScale} visible={!hasSummary && !setting}>
				<!-- side by side (always mounted: its widths decide `stacked`) -->
				<Container visible={!stacked}>
					<Container label={setting ? '' : 'lk-win-target'} x={winX + 38} y={tiny ? 17 : 14}>{null}</Container>
					<Text
						y={tiny ? -34 : -26}
						anchor={{ x: 0, y: 0.5 }}
						text={words.balance}
						style={rtext(24, CAPTION)}
						onresize={({ width }) => (balanceLabelWidth = width)}
					/>
					<Text
						y={tiny ? 17 : 14}
						anchor={{ x: 0, y: 0.5 }}
						text={shownBalance}
						style={rtext(42, VALUE)}
						onresize={({ width }) => (balanceWidth = width)}
					/>
					{#if showWin}
						<Text x={winX} y={tiny ? -34 : -26} anchor={{ x: 0, y: 0.5 }} text={words.win} style={rtext(24, CAPTION)} />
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
							text={words.balance}
							style={rtext(24, CAPTION)}
							onresize={({ width }) => (stackBalanceLabelWidth = width)}
						/>
						<Text
							x={stackLabelWidth + 12}
							y={-25}
							anchor={{ x: 0, y: 0.5 }}
							text={shownBalance}
							style={rtext(STACK_VALUE, VALUE)}
							onresize={({ width }) => (stackBalanceWidth = width)}
						/>
						<Text
							y={25}
							anchor={{ x: 0, y: 0.5 }}
							text={words.win}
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
				x={betX}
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
				onpointerup={() => {
					up();
					openBetMenu();
				}}
			>
				<Plate name={betLit ? 'pl_well_lit' : 'pl_well'} x={0} y={0} width={betW} height={BETBOX.h} dot={DOT} />
				<Plate name="pl_track" x={3 * DOT} y={BETBOX.h - 8 * DOT} width={betW - 6 * DOT} height={5 * DOT} dot={DOT} />
				<Plate name="pl_track_fill" x={5 * DOT} y={BETBOX.h - 7 * DOT} width={Math.max(4 * DOT, (betW - 10 * DOT) * levelFrac)} height={3 * DOT} dot={DOT} />
				<Container x={betW / 2} y={(BETBOX.h - 6 * DOT) / 2} visible={!!setting}>
					<PixelText y={ROWS.caption + TYPE} text={words.bet} dot={TYPE} fill={betLit ? GOLD_LIGHT : CAPTION} maxWidth={betW - 6 * TYPE} />
					<BarFigures y={ROWS.value} text={betText} setting={grid} />
				</Container>
				<Container visible={!setting}>
					<Container x={betW / 2} y={tiny ? 27 : 31} scale={betCaptionScale}>
						<Text anchor={0.5} text={words.bet} style={rtext(22, betLit ? GOLD_LIGHT : CAPTION)} onresize={({ width }) => (betCaptionWidth = width)} />
					</Container>
					<Container x={betW / 2} y={tiny ? 69 : 66} scale={betValueScale}>
						<Text anchor={0.5} text={betText} style={rtext(36, VALUE)} onresize={({ width }) => (betValueWidth = width)} />
					</Container>
				</Container>
			</Container>

			<!-- replay: mode, base bet, multiplier, real cost, payout, total win
			     (mounted for good, switched by `visible`: see the click-catcher's note) -->
			<Container label="bar:replay-summary" visible={hasSummary}>
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						const high = sumRows === 1 ? 40 : 84;
						for (let c = 1; c < sumCols; c++) g.rect(Math.round((SUM_X0 + sumCellW * c) / DOT) * DOT, MID - high, DOT, 2 * high);
						g.fill({ color: GOLD_DARK });
					}}
				/>
				{#each consoleRows as row, i (i)}
					{@const cell = sumCell(i)}
					{#if tiny}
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
					{:else}
						{@const middle = sumRows === 1 ? MID : (cell.captionY + cell.valueY) / 2}
						<PixelText x={cell.x} y={middle + ROWS.caption} text={say(row.label)} dot={TYPE} fill={CAPTION} maxWidth={sumCellW - 6 * TYPE} />
						<BarFigures
							x={cell.x}
							y={middle + ROWS.value}
							text={row.value}
							metal={row.tone === 'win' ? 'gold' : 'bone'}
							setting={settingThatFits((set) => figuresWide(row.value, set) <= sumCellW - 6 * TYPE, TYPE, 1 / resolution / unit, 1 / unit) ?? { metal: false, dot: TYPE }}
							maxWidth={sumCellW - 6 * TYPE}
						/>
					{/if}
				{/each}
			</Container>

			<!-- stake up / down -->
			{#if !replay}
				{#each steppers as c (c.k)}
					{@const lit = hover === c.k && !c.dis}
					{@const held = pressed === c.k && !c.dis}
					<Container
						label={`bar:${c.k}`}
						x={CHEV_X}
						y={c.y}
						eventMode="static"
						cursor={c.dis ? 'default' : 'pointer'}
						onpointerover={over(c.k)}
						onpointerout={() => {
							out();
							up();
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
						<Rectangle anchor={0.5} width={96} height={56} alpha={0.001} backgroundColor={0x000000} />
						<Plate name={c.dis ? 'pl_off' : held ? 'pl_stone_down' : lit ? 'pl_stone_lit' : 'pl_stone'} x={-11 * STEP_DOT} y={-8 * STEP_DOT} width={22 * STEP_DOT} height={16 * STEP_DOT} dot={STEP_DOT} />
						<Sprite key={`ui_ic_${c.k}${c.dis ? '_off' : lit ? '_lit' : ''}`} anchor={0.5} y={held ? STEP_DOT : 0} scale={STEP_DOT} />
					</Container>
				{/each}
			{/if}

			<!-- ── spin: the enamelled shield ────────────────────────────────── -->
			{#if bareReplay}
				<!-- nothing to press: the round plays once from the replay card -->
			{:else if replay}
				<!-- replay again: the shared ButtonReplay's rules (dead while the round runs; a press re-seeds the
				     round through stateReplay.startRequested, ResumeBet.svelte) -->
				{@const replayDead = stateReplay.running}
				{@const replayLit = hover === 'replay' && !replayDead}
				{@const held = pressed === 'replay' && !replayDead}
				<Container
					label="bar:spin"
					x={SPIN.x}
					y={SPIN.y}
					eventMode="static"
					cursor={replayDead ? 'default' : 'pointer'}
					onpointerover={over('replay')}
					onpointerout={() => {
						out();
						up();
					}}
					onpointerdown={down('replay')}
					onpointerup={(e) => {
						up();
						if (e.pointerType === 'touch') hover = null;
						if (replayDead) return;
						context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
						stateReplay.waiting = false;
						stateReplay.startRequested = true;
					}}
				>
					{@render press(SPIN.r)}
					<Container y={held ? SHIELD : 0}>
						<Sprite key={`ui_sb_shield${replayDead ? '_off' : held ? '_down' : replayLit ? '_lit' : ''}`} anchor={0.5} scale={SHIELD} />
						<Sprite key="ui_sb_replay" anchor={0.5} scale={SHIELD} tint={replayDead ? 0x747486 : 0xffffff} />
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
						{@const press_ = () => {
							if (cannotAfford && explains && idle) {
								stateModal.modal = { name: 'message', message: 'insufficientFunds' };
								return;
							}
							onpress();
						}}
						{@const lit = hover === 'spin' && !dis}
						{@const held = pressed === 'spin' && !dis}
						<!-- Engine [228]: Space is harmless inside a panel. With the autoplay or menu panel open it only closes
						     the panel; it used to start autoplay or place a bet with the menu still open. -->
						<OnHotkey
							hotkey="Space"
							disabled={stateModal.modal !== null || stateUi.menuOpen || barSheets.auto || (cannotAfford && !explains)}
							onpress={press_}
						/>
						<OnHotkey
							hotkey="Space"
							disabled={stateModal.modal !== null || (!stateUi.menuOpen && !barSheets.auto)}
							onpress={() => {
								stateUi.menuOpen = false;
								barSheets.auto = false;
							}}
						/>
						<Container
							label="bar:spin"
							x={SPIN.x}
							y={SPIN.y}
							eventMode="static"
							cursor={dis ? 'default' : 'pointer'}
							onpointerover={over('spin')}
							onpointerout={() => {
								out();
								up();
							}}
							onpointerdown={down('spin')}
							onpointerup={(e) => {
								up();
								if (e.pointerType === 'touch') hover = null;
								if (!dis) press_();
							}}
						>
							{@render press(SPIN.r)}
							<Container y={held ? SHIELD : 0}>
								<Sprite key={`ui_sb_shield${dis && !stopping ? '_off' : held ? '_down' : lit ? '_lit' : ''}`} anchor={0.5} scale={SHIELD} />
								{#if autoRunning}
									<Sprite key="ui_ic_inf" anchor={0.5} y={-3 * SHIELD} scale={SHIELD * 2} visible={count === Infinity} />
									<DisplayText y={-4 * SHIELD} text={count === Infinity ? '' : String(count)} metal="bone" dot={SHIELD} size={count < 100 ? 2 : 1} maxWidth={46 * SHIELD} even />
									<PixelText y={16 * SHIELD} text={autoRunSize === '∞' ? '' : autoRunSize} dot={SHIELD} fill={GOLD_LIGHT} edge />
								{:else}
									<Sprite
										key={`ui_sb_arrows_${dis && !stopping ? 'off' : String(arrow).padStart(2, '0')}`}
										anchor={0.5}
										scale={SHIELD}
									/>
								{/if}
							</Container>
						</Container>
					{/snippet}
				</ButtonBetProvider>
			{/if}

			<!-- ── autoplay + turbo ───────────────────────────────────────────── -->
			{#if !replay}
				<Container
					label="bar:auto"
					x={DISC_X}
					y={G.AUTO.y}
					eventMode="static"
					cursor={autoDisabled && !autoRunning ? 'default' : 'pointer'}
					onpointerover={over('auto')}
					onpointerout={() => {
						out();
						up();
					}}
					onpointerdown={down('auto')}
					onpointerup={() => {
						up();
						pressAuto();
					}}
				>
					{@render press(HIT_R)}
					<Container y={pressed === 'auto' ? DISC : 0}>
						<Sprite key={`ui_dk_disc${pressed === 'auto' ? '_down' : autoRunning ? '_on' : hover === 'auto' && !autoDisabled ? '_lit' : ''}`} anchor={0.5} scale={DISC} tint={autoDisabled && !autoRunning ? 0x747486 : 0xffffff} />
						<Sprite key={`ui_ic_auto${autoRunning ? '_lit' : ''}`} anchor={0.5} scale={DISC} tint={autoDisabled && !autoRunning ? 0xa3b7c9 : 0xffffff} />
					</Container>
				</Container>
			{/if}
			<Container
				label="bar:turbo"
				x={portrait ? G.TURBO.x : DISC_X}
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
				{@render press(HIT_R)}
				<!-- on: red enamel in a gold rim, the bolt alight -->
				<Container y={pressed === 'turbo' ? DISC : 0}>
					<Sprite key={`ui_dk_disc${pressed === 'turbo' ? '_down' : stateBet.isTurbo ? '_on' : hover === 'turbo' ? '_lit' : ''}`} anchor={0.5} scale={DISC} />
					<Sprite key={stateBet.isTurbo ? 'ui_ic_bolt' : 'ui_ic_bolt_off'} anchor={0.5} scale={DISC} />
				</Container>
			</Container>

		</Container>
	</MainContainer>
</Container>

<!-- what a round control answers to: a disc, whatever its art covers -->
{#snippet press(r: number)}
	<Graphics
		draw={(g: PixiGraphics) => {
			g.clear();
			g.circle(0, 0, r);
			g.fill({ color: 0x000000, alpha: 0.001 });
		}}
	/>
{/snippet}

<!-- ── replay on pop-out S: the cost and the payout beside the housing ───── -->
{#if sideSummary}
	<Container label="bar:replay-side" zIndex={2} alpha={barFade.current}>
		{#each sideSummary.cols as col, c (c)}
			<Plate name="pl_card" x={col.x0} y={col.y0} width={col.w} height={col.h} dot={1} />
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					// a line between the rows, so each caption reads with its own value
					for (let j = 1; j < col.rows.length; j++) g.rect(col.x0 + 8, Math.round(col.y0 + SIDE.pad + j * sideSummary.item) - 1, col.w - 16, 1);
					g.fill({ color: GOLD_DARK });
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
