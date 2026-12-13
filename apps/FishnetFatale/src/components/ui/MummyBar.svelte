<script lang="ts">
	// THE BET BAR. 2026-12-09 relayout (Stone: 「照相撲猴版型重排＋馬戲團手繪零件」): the v3 console this game
	// had was rejected three times as "Poor bet UI bar" on Hairpin Heat (12-03, 12-06) and Tunnel Teller (12-07);
	// Sumo Monkey's full-width console passed (12-03) and Hairpin Heat v14 ported it. This is Hairpin v14's
	// arrangement (mummyBarGeometry.ts header):
	//
	//   landscape  BUY BONUS sign | console: menu · BALANCE · WIN · − · BET · + · Spin · Auto Spin · Turbo
	//   portrait   WIN / menu · auto · − · Spin · + · turbo · BUY BONUS sign / BALANCE · BET
	//
	// Every figure stands on its own readout plate, caption over amount (house-rules D10 sizes). WIN is always
	// there ($0.00 between wins); while a win shows its plate is drawn lit and the figure turns gold. − and + are
	// round buttons either side of BET (the stake ladder's rules: dead at either end, in a round, in the free
	// games); BET itself still opens the stake list (InlineBetMenu). Free spins: no buy sign, no − / +. Every
	// texture, nine-slice margin and word colour comes from ONE table, game/barKit.ts (placeholders until the
	// painted circus kit is drawn); hover and press swap a control's lit drawing in the same place at the same size.
	//
	// Kept from the v3 bar (house-rules D2 items 1-11, and the 12-07 fixes): the click-catcher mounted for good
	// (item 1); turbo 2 shows two bolts (item 2); hover lights a control's own drawing and never greys it
	// (item 3); Spin stays pressable when the balance is short so the player is told why (item 4); the menu's
	// speaker is drawn and its panel opaque (item 5); the group stands on the SCREEN's floor (item 6); portrait
	// pop-ups 1.6x (item 7); ∞ drawn (item 8); a replay keeps this bar with the replay card's six rows (item 11);
	// touch circles of neighbouring buttons cut flat at the midline; Space does nothing while the menu is open;
	// the button containers carry `bar:*` labels (the packaged-bar checks find the controls by them).
	//
	// Uses uiTheme.customLayout (components-ui-pixi): the package hands this component the same snippets every
	// built-in layout gets, and the shared behaviour pieces (ButtonBetProvider, cycleTurbo, createBetRepeat,
	// markBetChanged), so the rules certification already settled are the package's. Only the FACE is ours.
	import { CanvasTextMetrics, TextStyle, fontStringFromTextStyle, type Texture } from 'pixi.js';
	import type { Graphics as PixiGraphics, FederatedPointerEvent } from 'pixi.js';
	import { Tween } from 'svelte/motion';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Graphics, Rectangle, Text, Sprite, getContextApp } from 'pixi-svelte';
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
		ButtonReplay,
		cycleTurbo,
		createBetRepeat,
		markBetChanged,
		i18nDerived,
		uiTheme,
		type LayoutUiProps,
	} from 'components-ui-pixi';

	import { getContext } from '../../game/context';
	import { BAR_FONT } from '../../game/fonts';
	import { BUY_ICON } from '../../game/buyIcon';
	import { BOARD_SIZES } from '../../game/constants';
	import { BAR_KIT, type KitDisc, type KitPlate } from '../../game/barKit';
	import { twoLines } from '../../game/twoLines';
	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import BarSlice from './BarSlice.svelte';
	import {
		AUTO_ROUNDS,
		barGroup,
		consoleK,
		fieldOf,
		plateK,
		type BarMode,
		type Disc,
		type Rect,
	} from './mummyBarGeometry';

	const props: LayoutUiProps = $props();
	const context = getContext();
	const pixiApp = getContextApp();

	// ── the kit's word / mark colours (game/barKit.ts) ──────────────────────────────────────────────────────
	const C = BAR_KIT.colors;
	// Righteous (static/fonts, OFL; Stone's font D 12-13) — CJK labels fall through to the system's
	const FONT = BAR_FONT;

	// ── state that decides what is drawn ──────────────────────────────────────────────────────────────────
	const idle = $derived(context.stateXstateDerived.isIdle());
	const autoRunning = $derived(stateBetDerived.hasAutoBetCounter());
	// A replay the game has not taken over (the ReplayIntro card starts the round, there is no replay-again
	// control) still shows THIS bar — menu, the replay card's six rows, Turbo — with every betting control gone
	// (uiTheme.customLayoutOwnsReplay; Delft Tulips port 2026-12-04)
	const bareReplay = $derived(!stateReplay.enabled && stateUi.config.mode === 'replay');
	const replay = $derived(stateReplay.enabled || bareReplay);
	const replaySpin = $derived(replay && !bareReplay);
	const activation = $derived(stateBetDerived.activeBetMode()?.type === 'activate');
	const hideBuy = $derived(uiTheme.buyBonusHideInFreeSpins && stateUi.freeSpinCounterShow);
	const cannotAfford = $derived(!stateBetDerived.isBetCostAvailable());
	const explains = $derived(stateConfig.explainInsufficientBalance);
	// Engine [174] (Stake review of Delft Tulips, 2026-12-03: "all required information is clearly visible during
	// the replay"): ReplayIntro.svelte publishes Mode / Base Bet / Cost Multiplier / Total Bet Cost / Payout
	// Multiplier / Total Win in stateReplay.summary; while a replay is on screen they take the plates' place.
	const replaySummary = $derived(replay ? stateReplay.summary : []);
	const hasSummary = $derived(replaySummary.length > 0);
	const mode: BarMode = $derived(hasSummary ? 'replay' : stateUi.freeSpinCounterShow || replay ? 'fg' : 'base');

	// ── where the group stands (mummyBarGeometry.ts, shared with game/stageLayout.ts and the props row) ──────
	const box = $derived(context.stateLayoutDerived.mainLayoutStandard());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const group = $derived(barGroup(canvas, box, mode, replaySpin));
	const portrait = $derived(group.portrait);
	// the layout's plates, re-shared when a long amount needs it (plateFit, Engine [219])
	const G = $derived.by(() => plateFit.G);
	const s = $derived(group.s);
	const gx = $derived(group.gx);
	const gy = $derived(group.gy);
	const PANEL = $derived(G.PANEL);
	const SPIN = $derived(G.SPIN);
	const BUY = $derived(G.BUY);
	const CAP = $derived(G.CAPTION);
	const AMT = $derived(G.AMOUNT);
	const showBuy = $derived(mode === 'base' && !hideBuy && !replay);
	const showSteppers = $derived(mode === 'base' && !replay);
	const showPlates = $derived(mode !== 'replay');

	let autoPanel = $state(false);
	// both pop-ups fade in over ~70 ms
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
	// the control under a finger or a held mouse button: drawn a step smaller
	let pressed = $state<string | null>(null);
	const down = (k: string) => () => (pressed = k);
	const up = () => (pressed = null);
	const over = (k: string) => (e: { pointerType?: string }) => {
		if (e.pointerType !== 'touch') hover = k;
	};
	const out = () => (hover = null);

	// ── words ──────────────────────────────────────────────────────────────────────────────────────────────
	// `_weight` is the bar's old Nunito weight per call (700 / 800 / 900), kept so the calls read as before: Righteous
	// is single-weight (game/fonts.ts), and a heavier request would only be a canvas faux bold, so every word is 400
	const text = (size: number, fill: number, _weight = '800') => ({
		fontFamily: FONT,
		fontWeight: '400' as const,
		fontSize: size,
		fill,
	});

	// ── ink metrics: the plates centre their words' INK, not pixi's line boxes (Hairpin v14) ──────────────
	// Measured with the face's own metrics (canvas measureText: actual ascent / descent / width) and pixi's font
	// ascent (where pixi puts the baseline in a Text), so a caption and its figure sit as one block in the middle
	// of the plate's field whatever the language.
	let fontsTick = $state(0);
	$effect(() => {
		if (typeof document !== 'undefined') void document.fonts?.ready.then(() => fontsTick++);
	});
	const measureCtx = typeof document !== 'undefined' ? document.createElement('canvas').getContext('2d') : null;
	type Ink = { w: number; asc: number; desc: number; fontAsc: number };
	const inkOf = (str: string, size: number, weight = '800'): Ink => {
		void fontsTick;
		const font = fontStringFromTextStyle(new TextStyle(text(size, 0, weight)));
		const fontAsc = CanvasTextMetrics.measureFont(font).ascent;
		if (!measureCtx) return { w: str.length * size * 0.55, asc: size * 0.7, desc: 0, fontAsc };
		measureCtx.font = font;
		const m = measureCtx.measureText(str);
		return { w: m.width, asc: m.actualBoundingBoxAscent, desc: Math.max(0, m.actualBoundingBoxDescent), fontAsc };
	};
	// every figure is centred on its digits' ink (a comma's tail and the dollar sign's overshoot hang into the field's margin),
	// so the block does not move when a count-up gains a comma
	const REF_AMOUNT = '0';
	type PlateText = { cx: number; capBase: number; amtBase: number; cs: number; as: number; capTop: number; amtTop: number };
	/**
	 * A caption over a figure inside a plate's text field `f`: both as large as `capSize` / `amtSize` allow, each
	 * shrunk on its own to the field's width (a long figure never runs onto the frame: Engine [219]), the pair
	 * shrunk together to the field's height, the ink block centred in the field.
	 */
	const plateText = (f: Rect, cap: string, amt: string, capSize: number, amtSize: number, maxAs = 1): PlateText => {
		const c = inkOf(cap, capSize, '700');
		const a = inkOf(amt, amtSize);
		const ref = inkOf(REF_AMOUNT, amtSize);
		const gap = amtSize * 0.14;
		const v = Math.min(1, f.h / Math.max(1, c.asc + c.desc + gap + ref.asc));
		const room = f.w - amtSize * 0.2;
		const cs = Math.min(v, room / Math.max(1, c.w));
		const as = Math.min(v, maxAs, room / Math.max(1, a.w));
		const g = gap * Math.min(cs, as);
		const total = (c.asc + c.desc) * cs + g + (ref.asc + ref.desc) * as;
		const top = f.y + f.h / 2 - total / 2;
		const capBase = top + c.asc * cs;
		const amtBase = capBase + c.desc * cs + g + ref.asc * as;
		return { cx: f.x + f.w / 2, capBase, amtBase, cs, as, capTop: -c.fontAsc, amtTop: -a.fontAsc };
	};

	// ── the kit's drawings, sized from their own textures ──────────────────────────────────────────────────
	/** a disc drawing (round button, Spin) of radius `r`: the texture -> bar scale, its size and centre offset */
	const discArt = (e: KitDisc, r: number) => {
		const k = (2 * r) / Math.max(1, e.size[0] - e.pad.l - e.pad.r);
		return { k, w: e.size[0] * k, h: e.size[1] * k, ox: ((e.pad.l - e.pad.r) / 2) * -k, oy: ((e.pad.t - e.pad.b) / 2) * -k, face: (e.face * e.size[0] * k) / 2 };
	};
	const PLATE = BAR_KIT.plate as KitPlate;
	const PLATE_LIT = BAR_KIT.plateLit as KitPlate;
	const PLATE_K = $derived(plateK(PLATE, G.BAL.h));
	const SUM_K = $derived(plateK(PLATE, G.SUM.h));
	const CONSOLE_K = consoleK();
	const plateField = (r: Rect): Rect => fieldOf({ x: 0, y: 0, w: r.w, h: r.h }, PLATE, PLATE_K);

	// ── readouts ───────────────────────────────────────────────────────────────────────────────────────────
	const balanceTween = new Tween(stateBet.balanceAmount);
	$effect(() => {
		balanceTween.set(stateBet.balanceAmount);
	});
	const winTween = new Tween(stateBet.winBookEventAmount);
	$effect(() => {
		winTween.set(stateBet.winBookEventAmount);
	});
	const balanceText = $derived(numberToCurrencyString(balanceTween.current));
	const showWin = $derived(stateBet.winBookEventAmount > 0);
	// house-rules D10: WIN is always on the bar, at 0 between wins (four decimals for a win, decided once from its final amount)
	const winText = $derived(showWin ? bookEventAmountToCountUpString(winTween.current, stateBet.winBookEventAmount) : numberToCurrencyString(0));
	const winFinalText = $derived(showWin ? bookEventAmountToCountUpString(stateBet.winBookEventAmount, stateBet.winBookEventAmount) : numberToCurrencyString(0));
	const betText = $derived(numberToCurrencyString(stateBetDerived.betCost()));

	// ── long amounts (Engine [219]: MX$399,400,000.00 balances, MX$1,000,000.00 bets; Hairpin v14) ──────────
	// The three figures shrink TOGETHER, never one alone: when a figure does not fit its plate at full size the
	// plates' combined width is shared out by what each figure needs (landscape: BALANCE, WIN, BET; portrait:
	// BALANCE and BET share their row, WIN may widen up to the bar's width), and if even that is not enough all
	// three are drawn at one scale (`k`). The − button slides with BET; + and Spin never move. WIN is sized for
	// the win's FINAL figure, so a count-up does not re-share the plates every frame.
	const share = (D: number[], nat: number[], fixed: number) => {
		const need = nat.map((w) => fixed + w);
		if (need.every((n, i) => n <= D[i])) return { w: D, k: 1, same: true };
		const T = D.reduce((a, b) => a + b, 0);
		if (need.reduce((a, b) => a + b, 0) <= T) {
			const extra = need.reduce((a, n, i) => a + Math.max(0, n - D[i]), 0);
			const spare = need.reduce((a, n, i) => a + Math.max(0, D[i] - n), 0);
			return { w: D.map((d, i) => (need[i] > d ? need[i] : d - ((d - need[i]) * extra) / Math.max(1e-6, spare))), k: 1, same: false };
		}
		const k = Math.max(0.05, (T - fixed * D.length) / Math.max(1, nat.reduce((a, b) => a + b, 0)));
		return { w: nat.map((w) => fixed + w * k), k, same: false };
	};
	const plateFit = $derived.by(() => {
		const G0 = group.G;
		if (G0.mode === 'replay' || replay) return { G: G0, k: 1 };
		const k0 = plateK(PLATE, G0.BAL.h);
		// a plate's width beyond its figure: the frame either side of the field, and plateText's air (0.2 x AMT)
		const fixed = (PLATE.field.l - PLATE.pad.l + PLATE.field.r - PLATE.pad.r) * k0 + G0.AMOUNT * 0.2;
		const nat = (str: string) => inkOf(str, G0.AMOUNT).w;
		const wB = nat(balanceText);
		const wW = nat(winFinalText);
		const wT = nat(betText);
		if (!G0.portrait) {
			const r = share([G0.BAL.w, G0.WIN.w, G0.BET.w], [wB, wW, wT], fixed);
			if (r.same) return { G: G0, k: 1 };
			const [b, w, t] = r.w;
			const gapBW = G0.WIN.x - (G0.BAL.x + G0.BAL.w);
			const d1 = b + w - G0.BAL.w - G0.WIN.w;
			return {
				G: {
					...G0,
					BAL: { ...G0.BAL, w: b },
					WIN: { ...G0.WIN, x: G0.BAL.x + b + gapBW, w },
					MINUS: { ...G0.MINUS, x: G0.MINUS.x + d1 },
					BET: { ...G0.BET, x: G0.BET.x + d1, w: t },
				},
				k: r.k,
			};
		}
		const row = share([G0.BAL.w, G0.BET.w], [wB, wT], fixed);
		const winW = Math.min(G0.W, Math.max(G0.WIN.w, fixed + wW));
		const kW = Math.min(1, (winW - fixed) / Math.max(1, wW));
		if (row.same && winW === G0.WIN.w) return { G: G0, k: 1 };
		const gap = G0.BET.x - (G0.BAL.x + G0.BAL.w);
		const [b, t] = row.w;
		return {
			G: {
				...G0,
				BAL: { ...G0.BAL, w: b },
				BET: { ...G0.BET, x: G0.BAL.x + b + gap, w: t },
				WIN: { ...G0.WIN, x: G0.W / 2 - winW / 2, w: winW },
			},
			k: Math.min(row.k, kW),
		};
	});
	const balText = $derived(plateText(plateField(G.BAL), i18nDerived.balance(), replay ? '—' : balanceText, CAP, AMT, plateFit.k));
	const winPlateText = $derived(plateText(plateField(G.WIN), i18nDerived.win(), winText, CAP, AMT, plateFit.k));
	const betPlateText = $derived(plateText(plateField(G.BET), i18nDerived.betAmount(), betText, CAP, AMT, plateFit.k));

	// ── stake − / + (ButtonIncrease / ButtonDecrease's rules) ──────────────────────────────────────────────
	const options = $derived([...stateConfig.betAmountOptions].sort((a, b) => a - b));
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
		{ dir: -1 as const, d: G.MINUS, dis: downDisabled, rep: downRepeat, k: 'minus' },
		{ dir: 1 as const, d: G.PLUS, dis: upDisabled, rep: upRepeat, k: 'plus' },
	]);

	// While the feature-buy menu is open the bar fades out over ~0.12 s and the menu's own bet pill
	// (BuyMenuBetPill) takes over, as the reference does.
	const buyMenuOpen = $derived(stateModal.modal?.name === 'buyBonus');
	const barFade = new Tween(1, { duration: 120 });
	$effect(() => {
		barFade.set(buyMenuOpen ? 0 : 1);
	});

	const betLit = $derived(idle && !replay && (hover === 'bet' || pressed === 'bet'));
	// the stake list opens as a DOM panel beside the BET plate (ui/InlineBetMenu.svelte)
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

	// ── the BUY BONUS sign (ButtonBuyBonus's rules) ─────────────────────────────────────────────────────────
	const buyDisabled = $derived(!idle);
	const pressBuy = () => {
		if (buyDisabled) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		if (activation) stateBet.activeBetModeKey = 'BASE';
		else stateModal.modal = { name: 'buyBonus' };
	};
	const buyLit = $derived(!buyDisabled && (hover === 'buy' || pressed === 'buy'));
	/** the sign drawn into BUY (its opaque shape fills the box), relative to BUY's centre */
	const buyArt = $derived.by(() => {
		const e = BAR_KIT.buy;
		const k = BUY.w / Math.max(1, e.size[0] - e.pad.l - e.pad.r);
		const x0 = -BUY.w / 2 - e.pad.l * k;
		const y0 = -BUY.h / 2 - e.pad.t * k;
		return { k, w: e.size[0] * k, h: e.size[1] * k, cx: x0 + (e.size[0] * k) / 2, cy: y0 + (e.size[1] * k) / 2, x0, y0 };
	});
	// BUY BONUS (social: the shared i18n's own word) in the player's language, on the kit's label band: two lines
	// (twoLines: BUY / BONUS; a label without a space breaks between words), the ink block centred in the band,
	// each line centred on its own, as large as the band lets it
	const buyLabel = $derived.by(() => {
		const e = BAR_KIT.buy;
		const L = e.label;
		const band = {
			x: buyArt.x0 + L.x * buyArt.w + (L.w * buyArt.w) / 2,
			y: buyArt.y0 + L.y * buyArt.h + (L.h * buyArt.h) / 2,
			w: L.w * buyArt.w,
			h: L.h * buyArt.h,
		};
		const raw = i18nDerived.buyBonus();
		const parts = e.lines > 1 ? twoLines(raw) : [raw];
		const size = 40;
		const gap = size * 0.18;
		const ms = parts.map((p) => ({ str: p, m: inkOf(p, size) }));
		const inkH = ms.reduce((a, { m }) => a + m.asc + m.desc, 0) + gap * (ms.length - 1);
		const inkW = Math.max(1, ...ms.map(({ m }) => m.w));
		const sc = Math.min((band.h * (ms.length > 1 ? 0.9 : 0.7)) / Math.max(1, inkH), (band.w * 0.92) / inkW);
		let y = band.y - (inkH * sc) / 2;
		const lines = ms.map(({ str, m }) => {
			const base = y + m.asc * sc;
			y = base + (m.desc + gap) * sc;
			return { str, base, top: -m.fontAsc };
		});
		return { size, sc, lines, band };
	});
	/** the theme glyph above the band, when the kit's sign has room for it (barKit buy.drawsIcon) */
	const buyIcon = $derived.by(() => {
		const top = buyArt.y0 + buyArt.h * 0.12;
		const bottom = buyLabel.band.y - buyLabel.band.h / 2;
		const size = Math.max(1, Math.min((bottom - top) * 0.95, buyArt.w * 0.55));
		return { y: (top + bottom) / 2, size };
	});

	// ── autoplay: an inline rounds panel, started from the spin button ───────────────────────────────────────
	const AUTO_OPTIONS: AutoSpinsText[] = [...AUTO_ROUNDS].filter((o) => o in AUTO_SPINS_TEXT_OPTION_MAP) as AutoSpinsText[];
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
		// Rounds only, as in the reference: no loss or single-win limit (decided 2026-11-07). Set explicitly so
		// nothing left over can cap a run.
		stateBet.autoSpinsLossLimitAmount = Infinity;
		stateBet.autoSpinsSingleWinLimitAmount = Infinity;
		if (stateBetDerived.activeBetMode().type === 'buy') stateBet.activeBetModeKey = 'BASE';
		autoPanel = false;
		context.eventEmitter.broadcast({ type: 'autoBet' });
	};
	$effect(() => {
		if (!idle) autoPanel = false;
	});

	// ── turbo (ButtonTurbo's rules: cycleTurbo through the theme's tiers) ──────────────────────────────────
	const turbo2 = $derived(stateBet.isTurbo && uiTheme.turboTiers > 1 && stateBet.turboLevel > 1);
	const pressTurbo = () => {
		if (stateBet.isSpaceHold) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		cycleTurbo();
	};
	// pressing Spin while the reels run plays the rest of the round at turbo speed
	context.eventEmitter.subscribeOnMount({
		stopButtonClick: () => stateBetDerived.updateIsTurbo(true, { persistent: false }),
		stopButtonEnable: () => stateBetDerived.updateIsTurbo(false, { persistent: false }),
	});
	// a replay's turbo stands in Auto Spin's slot (landscape); portrait's replay layout closes it up beside Spin
	const TURBO = $derived(G.TURBO);

	// ── menu ───────────────────────────────────────────────────────────────────────────────────────────────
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

	// ── the two pop-ups (menu, autoplay rounds): opaque panels in the kit's colours ─────────────────────────
	// On a phone held upright the pop-ups came out ~175 px wide (D2 item 7): there they are drawn 1.6x, still
	// rising from the bar.
	const POP = $derived(portrait ? 1.6 : 1);
	/** where both pop-ups rise from: the console's top, or (portrait) the bar's top */
	const riseY = $derived(PANEL ? PANEL.y : G.TOP);
	const MENU = { w: 380, row: 70 };
	const MENU_ROWS = 5;
	const menuTop = $derived(riseY - 16 - (MENU.row * MENU_ROWS + 24) * POP);
	const AUTO_P = { w: 488, h: 288 };
	// the pop-ups' painted kit (12-09): the frame stands POP_RIM out round a panel's box, its 90 px corner slice drawn
	// at POP_K; the tiles' and START's rims at about 10 / 14 units
	const POP_RIM = 22;
	const POP_K = 0.42;
	const TILE_K = 0.45;
	const CTA_K = 0.4;
	const autoAt = $derived(
		portrait
			? { x: G.W / 2 - (AUTO_P.w * POP) / 2, y: riseY - 16 - AUTO_P.h * POP }
			: { x: (PANEL ? PANEL.x + PANEL.w : G.W) - AUTO_P.w, y: riseY - 16 - AUTO_P.h },
	);
	// volume sliders: drag along the track, 0..100
	let dragging = $state<'sfx' | 'music' | null>(null);
	const SLIDER = { x0: 96, x1: 340 };
	const sliders = $derived([
		{ k: 'sfx' as const, glyph: '🔊', value: stateSound.volumeValueSoundEffect },
		{ k: 'music' as const, glyph: '♪', value: stateSound.volumeValueMusic },
	]);
	const menuRows = $derived([
		{ k: 'gameRules' as const, label: i18nDerived.info(), glyph: 'i', icon: BAR_KIT.icons.info },
		{ k: 'payTable' as const, label: i18nDerived.payTable(), glyph: '≡', icon: BAR_KIT.icons.paytable },
		{ k: 'settings' as const, label: i18nDerived.settings(), glyph: '⚙', icon: BAR_KIT.icons.settings },
	]);
	const setVolume = (which: 'sfx' | 'music', localX: number) => {
		const v = Math.round(Math.max(0, Math.min(1, (localX - SLIDER.x0) / (SLIDER.x1 - SLIDER.x0))) * 100);
		if (which === 'sfx') stateSound.volumeValueSoundEffect = v;
		else stateSound.volumeValueMusic = v;
	};

	// ── spin icon rotation: turns while the reels run, rests upright after ──────────────────────────────────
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

	// ── replay: the card's six rows on one plate, a 3 x 2 grid at every size ───────────────────────────────
	// column by column, so each column reads as a pair: mode / base bet, cost multiplier / total cost, payout
	// multiplier / total win (Wild Alchemy's bar does the same; 3 x 2 keeps the type readable on Popout S too)
	const sumField = $derived(fieldOf(G.SUM, PLATE, SUM_K));
	const SUM_COLS = 3;
	const sumRows = $derived(Math.max(1, Math.ceil(replaySummary.length / SUM_COLS)));
	const sumCellW = $derived(sumField.w / SUM_COLS);
	const sumPitch = $derived(sumField.h / sumRows);
	// caption + value as large as a row's pitch allows (caption 0.4 of it, value 0.56)
	const SUM_CAP = $derived(Math.min(portrait ? 34 : 24, sumPitch * 0.4));
	const SUM_VAL = $derived(Math.min(portrait ? 46 : 32, sumPitch * 0.56));
	const sumCaptionScale = $derived(
		Math.min(1, ...replaySummary.map((row) => (sumCellW - 18) / Math.max(1, inkOf(row.label, SUM_CAP, '700').w))),
	);
	const sumValueScale = (value: string) => Math.min(1, (sumCellW - 18) / Math.max(1, inkOf(value, SUM_VAL).w));
	const sumCell = (i: number) => {
		const col = Math.floor(i / sumRows);
		const row = i % sumRows;
		const cy = sumField.y + sumPitch * (row + 0.5);
		return { x: sumField.x + sumCellW * (col + 0.5), captionY: cy - sumPitch * 0.21, valueY: cy + sumPitch * 0.19 };
	};

	// ── touch circles: a little past the drawn disc, cut flat halfway to a neighbour ─────────────────────────
	// (self-check 12-07 [193], found on Starboard Sweetheart's bar: two whole touch discs overlapped and the later
	// one took the other's rim.) Every neighbour in the control row — round button, Spin or plate — cuts a round
	// button's circle at the middle of the gap between their drawings.
	const HIT_EXTRA = 18;
	type Cut = { l?: number; r?: number };
	const cutsFor = (d: Disc): Cut => {
		const discs = [G.MENU, G.AUTO, TURBO, SPIN, ...(showSteppers ? [G.MINUS, G.PLUS] : [])].filter((o) => o !== d && Math.abs(o.y - d.y) < 1);
		const rects = [...(showPlates ? [G.BAL, G.WIN, G.BET] : [G.SUM]), ...(showBuy ? [BUY] : [])].filter((q) => q.y < d.y && q.y + q.h > d.y);
		const reach = d.r + HIT_EXTRA;
		const cut: Cut = {};
		const side = (dx: number, edgeGap: number) => {
			const c = d.r + edgeGap / 2;
			if (c >= reach) return;
			if (dx > 0) cut.r = Math.min(cut.r ?? reach, c);
			else cut.l = Math.min(cut.l ?? reach, c);
		};
		for (const o of discs) side(o.x - d.x, Math.abs(o.x - d.x) - d.r - o.r);
		for (const q of rects) {
			if (q.x >= d.x) side(1, q.x - (d.x + d.r));
			else if (q.x + q.w <= d.x) side(-1, d.x - d.r - (q.x + q.w));
		}
		return cut;
	};
	const hitDisc = (g: PixiGraphics, r: number, c: Cut = {}) => {
		g.clear();
		const pts: number[] = [];
		for (let i = 0; i < 48; i++) {
			const a = (i / 48) * Math.PI * 2;
			pts.push(Math.max(-(c.l ?? r), Math.min(c.r ?? r, Math.cos(a) * r)), Math.sin(a) * r);
		}
		g.poly(pts).fill({ color: 0x000000, alpha: 0.001 });
	};

	// ── vector icons: the placeholders until the kit's painted icons are in (BAR_KIT.icons null) ─────────────
	// One arrow of the refresh mark: a crescent that is a hairline at its tail and thickens towards a broad
	// triangular head. Angles in radians, y down; a0 -> a1 runs anticlockwise on screen (a1 < a0).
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
	// the refresh mark; `play` adds the centred triangle shown while the autoplay panel is open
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
	const drawAutoIcon = (g: PixiGraphics, r: number, color: number) => drawSpinIcon(g, r, color, true);
	// a slanted bolt with sharp tips: wide shoulder up right, long tail down left
	const drawBolt = (g: PixiGraphics, r: number, color: number) => {
		g.clear();
		const p = [0.12, -1, 0.62, -1, 0.22, -0.18, 0.58, -0.18, -0.32, 1, -0.06, 0.14, -0.44, 0.14];
		g.poly(p.map((v) => v * r));
		g.fill({ color });
	};
	// menu: three bars, an X while the menu is open (`f` = the face's radius)
	const drawMenuIcon = (g: PixiGraphics, f: number, open: boolean, color: number) => {
		g.clear();
		if (open) {
			const q = f * 0.48;
			g.moveTo(-q, -q).lineTo(q, q).moveTo(q, -q).lineTo(-q, q);
			g.stroke({ width: f * 0.2, color, cap: 'round' });
			return;
		}
		const w = f * 1.2;
		const h = f * 0.18;
		for (const y of [-f * 0.4, 0, f * 0.4]) g.roundRect(-w / 2, y - h / 2, w, h, h / 2);
		g.fill({ color });
	};
	// − and +: round-capped bars about the face's own centre (a glyph sits low in its line box)
	const drawSign = (g: PixiGraphics, f: number, plus: boolean, color: number) => {
		g.clear();
		const q = f * 0.55;
		g.moveTo(-q, 0).lineTo(q, 0);
		if (plus) g.moveTo(0, -q).lineTo(0, q);
		g.stroke({ width: f * 0.24, color, cap: 'round' });
	};
	// ∞, drawn: a type ∞ (Righteous has one; Nunito had none) sits small and low beside the figures. A lemniscate `w` wide.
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
	// a loudspeaker, `size` tall, centred: cone + two sound arcs (replaces the 🔊 emoji in the menu)
	const drawSpeaker = (g: PixiGraphics, size: number, color: number) => {
		g.clear();
		const k = size / 24;
		g.poly([-11, -4, -6, -4, 0, -10, 0, 10, -6, 4, -11, 4].map((v) => v * k));
		g.fill({ color });
		for (const r of [5.5, 10]) {
			const a = 0.75;
			g.moveTo((2 + Math.cos(-a) * r) * k, Math.sin(-a) * r * k);
			g.arc(2 * k, 0, r * k, -a, a);
			g.stroke({ width: 2.4 * k, color, cap: 'round' });
		}
	};
	// The theme glyph (game/buyIcon.ts, 100 units = `size`): its paths are M/L(/Z) only, so they are read as
	// point lists — pixi's GraphicsPath.transform() warns "unknown transform action closePath" on Z.
	const pathPoints = (d: string, k: number) => (d.match(/-?\d*\.?\d+/g) ?? []).map((v) => Number(v) * k);
	const drawBuyIcon = (g: PixiGraphics, size: number, ink: number, cut: number) => {
		g.clear();
		const k = size / 100;
		for (const sh of BUY_ICON) {
			const c = sh.fill === 'ink' ? ink : cut;
			if ('c' in sh) {
				g.circle(sh.c[0] * k, sh.c[1] * k, sh.c[2] * k);
				g.fill({ color: c });
			} else if ('s' in sh) {
				const p = pathPoints(sh.s, k);
				g.moveTo(p[0], p[1]);
				for (let i = 2; i < p.length; i += 2) g.lineTo(p[i], p[i + 1]);
				g.stroke({ width: sh.w * k, color: c, cap: 'round', join: 'round' });
			} else {
				g.poly(pathPoints(sh.d, k), true);
				g.fill({ color: c });
			}
		}
	};
	/** texture loaded? (a kit slot whose file failed would otherwise draw nothing, silently) */
	const has = (key: string | null) => !!key && !!(pixiApp.stateApp.loadedAssets?.[key] as Texture | undefined);
</script>

<!-- a round button's drawing: the normal face, or its lit drawing on hover / press (never a white box) -->
{#snippet disc(slot: KitDisc, litSlot: KitDisc, r: number, lit: boolean, tint: number)}
	{@const art = discArt(slot, r)}
	{@const lart = discArt(litSlot, r)}
	<Sprite key={slot.key} anchor={0.5} x={art.ox} y={art.oy} width={art.w} height={art.h} visible={!lit} {tint} />
	<Sprite key={litSlot.key} anchor={0.5} x={lart.ox} y={lart.oy} width={lart.w} height={lart.h} visible={lit} {tint} />
{/snippet}

<!-- a painted icon across a face (BAR_KIT.icons), when the kit has one -->
{#snippet faceIcon(key: string | null, f: number, alpha: number)}
	{#if key && has(key)}
		<Sprite {key} anchor={0.5} width={f * 1.56} height={f * 1.56} {alpha} />
	{/if}
{/snippet}

<!-- a caption over a figure on a readout plate (positions from plateText) -->
{#snippet plateWords(L: PlateText, cap: string, amt: string, capFill: number, amtFill: number)}
	<Container x={L.cx} y={L.capBase} scale={L.cs}>
		<Text anchor={{ x: 0.5, y: 0 }} y={L.capTop} text={cap} style={text(CAP, capFill, '700')} />
	</Container>
	<Container x={L.cx} y={L.amtBase} scale={L.as}>
		<Text anchor={{ x: 0.5, y: 0 }} y={L.amtTop} text={amt} style={text(AMT, amtFill)} />
	</Container>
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

<!-- a click anywhere else closes the menu / autoplay panel.
     Hypno: mounted for good and only switched on while a panel is open.
     pixi-svelte adds every node with addChild and nothing here sorts by
     zIndex, so the template's {#if open} version was appended ABOVE the bar
     the moment a panel opened: it swallowed the presses on the autoplay
     panel's round counts and on Spin, so autoplay could not be started.
     Mounted once, it stays below the bar and both panels. -->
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
			<!-- ── console (landscape): the kit's strip, its end caps never stretched ── -->
			<Container label="bar:console" visible={!!PANEL}>
				{#if PANEL}
					<BarSlice part={BAR_KIT.console} x={PANEL.x} y={PANEL.y} width={PANEL.w} height={PANEL.h} k={CONSOLE_K} />
				{/if}
			</Container>

			<!-- ── the BUY BONUS sign: its two lines written on the kit's label band ── -->
			<Container
				label="bar:buy"
				x={BUY.x + BUY.w / 2}
				y={BUY.y + BUY.h / 2}
				visible={showBuy}
				eventMode={showBuy ? 'static' : 'none'}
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
				<Rectangle anchor={0.5} width={BUY.w} height={BUY.h} alpha={0.001} backgroundColor={0x000000} />
				<Container scale={pressed === 'buy' && !buyDisabled ? 0.95 : 1}>
					<Sprite key={BAR_KIT.buy.key} anchor={0.5} x={buyArt.cx} y={buyArt.cy} width={buyArt.w} height={buyArt.h} visible={!buyLit} />
					<Sprite key={BAR_KIT.buyLit.key} anchor={0.5} x={buyArt.cx} y={buyArt.cy} width={buyArt.w} height={buyArt.h} visible={buyLit} />
					<Container visible={BAR_KIT.buy.drawsIcon} y={buyIcon.y}>
						<Graphics draw={(g: PixiGraphics) => drawBuyIcon(g, buyIcon.size, C.buyLabel, C.panel)} />
					</Container>
					{#each buyLabel.lines as line, i (i)}
						<Container x={buyLabel.band.x} y={line.base} scale={buyLabel.sc}>
							<Text anchor={{ x: 0.5, y: 0 }} y={line.top} text={line.str} style={text(buyLabel.size, buyLit ? C.buyLabelLit : C.buyLabel)} />
						</Container>
					{/each}
					{#if activation}
						<!-- an activation is running: the sign turns it off -->
						<Container y={buyArt.y0 + buyArt.h * 0.88}>
							<Graphics
								draw={(g: PixiGraphics) => {
									g.clear();
									g.roundRect(-44, -15, 88, 30, 15);
									g.fill({ color: C.turboOnFace });
								}}
							/>
							<Text anchor={0.5} text="ON" style={text(20, C.onDark)} />
						</Container>
					{/if}
				</Container>
			</Container>

			<!-- ── menu ── -->
			<Container
				label="bar:menu"
				x={G.MENU.x}
				y={G.MENU.y}
				eventMode="static"
				cursor="pointer"
				onpointerover={over('menu')}
				onpointerout={() => {
					out();
					up();
				}}
				onpointerdown={down('menu')}
				onpointerup={() => {
					up();
					pressMenu();
				}}
			>
				<Graphics draw={(g: PixiGraphics) => hitDisc(g, G.MENU.r + HIT_EXTRA, cutsFor(G.MENU))} />
				<Container scale={pressed === 'menu' ? 0.94 : 1}>
					{@const lit = hover === 'menu' || pressed === 'menu' || stateUi.menuOpen}
					{@const f = discArt(BAR_KIT.round, G.MENU.r).face}
					{@render disc(BAR_KIT.round, BAR_KIT.roundLit, G.MENU.r, lit, 0xffffff)}
					{#if has(stateUi.menuOpen ? (BAR_KIT.icons.menuClose?.key ?? null) : (BAR_KIT.icons.menu?.key ?? null))}
						{@render faceIcon(stateUi.menuOpen ? (BAR_KIT.icons.menuClose?.key ?? null) : (BAR_KIT.icons.menu?.key ?? null), f, 1)}
					{:else}
						<Graphics draw={(g: PixiGraphics) => drawMenuIcon(g, f, stateUi.menuOpen, lit ? C.iconLit : C.icon)} />
					{/if}
				</Container>
			</Container>

			<!-- ── BALANCE / WIN / BET plates ── -->
			<Container label="bar:balance" x={G.BAL.x} y={G.BAL.y} visible={showPlates}>
				<BarSlice part={PLATE} x={0} y={0} width={G.BAL.w} height={G.BAL.h} k={PLATE_K} />
				{@render plateWords(balText, i18nDerived.balance(), replay ? '—' : balanceText, C.caption, C.figure)}
			</Container>
			<!-- WIN is always there; while a win shows the plate's lit drawing is shown and the figure turns gold -->
			<Container label="bar:win" x={G.WIN.x} y={G.WIN.y} visible={showPlates}>
				<BarSlice part={PLATE} x={0} y={0} width={G.WIN.w} height={G.WIN.h} k={PLATE_K} visible={!showWin} />
				<BarSlice part={PLATE_LIT} x={0} y={0} width={G.WIN.w} height={G.WIN.h} k={PLATE_K} visible={showWin} />
				{@render plateWords(winPlateText, i18nDerived.win(), winText, C.caption, showWin ? C.winFigure : C.figure)}
			</Container>
			<Container
				label="bar:bet"
				x={G.BET.x}
				y={G.BET.y}
				visible={showPlates}
				eventMode={showPlates ? 'static' : 'none'}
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
				<Rectangle width={G.BET.w} height={G.BET.h} alpha={0.001} backgroundColor={0x000000} />
				<!-- hover: the plate's lit drawing, never a pale block -->
				<BarSlice part={PLATE} x={0} y={0} width={G.BET.w} height={G.BET.h} k={PLATE_K} visible={!betLit} />
				<BarSlice part={PLATE_LIT} x={0} y={0} width={G.BET.w} height={G.BET.h} k={PLATE_K} visible={betLit} />
				{@render plateWords(betPlateText, i18nDerived.betAmount(), betText, C.caption, C.figure)}
			</Container>

			<!-- ── replay: mode, base bet, multiplier, real cost, payout, total win (mounted for good) ── -->
			<Container label="bar:replay-summary" visible={hasSummary}>
				<BarSlice part={PLATE} x={G.SUM.x} y={G.SUM.y} width={G.SUM.w} height={G.SUM.h} k={SUM_K} />
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						for (let c = 1; c < SUM_COLS; c++) {
							const x = sumField.x + sumCellW * c;
							g.moveTo(x, sumField.y + sumField.h * 0.08);
							g.lineTo(x, sumField.y + sumField.h * 0.92);
						}
						g.stroke({ width: 2, color: C.caption, alpha: 0.4 });
					}}
				/>
				{#each replaySummary as row, i (i)}
					{@const cell = sumCell(i)}
					<Container x={cell.x} y={cell.captionY} scale={sumCaptionScale}>
						<Text anchor={0.5} text={row.label} style={text(SUM_CAP, C.caption, '700')} />
					</Container>
					<Container x={cell.x} y={cell.valueY} scale={sumValueScale(row.value)}>
						<Text anchor={0.5} text={row.value} style={text(SUM_VAL, row.tone === 'win' ? C.winFigure : C.figure)} />
					</Container>
				{/each}
			</Container>

			<!-- ── stake − / + ── -->
			{#each steppers as c (c.k)}
				<Container
					label={`bar:${c.k}`}
					x={c.d.x}
					y={c.d.y}
					visible={showSteppers}
					eventMode={showSteppers ? 'static' : 'none'}
					cursor={c.dis ? 'default' : 'pointer'}
					alpha={c.dis ? 0.4 : 1}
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
					<Graphics draw={(g: PixiGraphics) => hitDisc(g, c.d.r + HIT_EXTRA, cutsFor(c.d))} />
					<Container scale={pressed === c.k && !c.dis ? 0.94 : 1}>
						{@const lit = !c.dis && (hover === c.k || pressed === c.k)}
						{@const f = discArt(BAR_KIT.round, c.d.r).face}
						{@const iconKey = c.dir > 0 ? (BAR_KIT.icons.plus?.key ?? null) : (BAR_KIT.icons.minus?.key ?? null)}
						{@render disc(BAR_KIT.round, BAR_KIT.roundLit, c.d.r, lit, 0xffffff)}
						{#if has(iconKey)}
							{@render faceIcon(iconKey, f, 1)}
						{:else}
							<Graphics draw={(g: PixiGraphics) => drawSign(g, f, c.dir > 0, lit ? C.iconLit : C.icon)} />
						{/if}
					</Container>
				</Container>
			{/each}

			<!-- ── Spin ── -->
			{#if bareReplay}
				<!-- nothing to press: the round plays from the replay card, which comes back after each run -->
			{:else if replay}
				<Container label="bar:spin" x={SPIN.x} y={SPIN.y} scale={0.9}>
					<ButtonReplay anchor={0.5} />
				</Container>
			{:else}
				<ButtonBetProvider>
					{#snippet children({ key, onpress })}
						{@const stopping = key === 'stop_default' || key === 'stop_disabled'}
						<!-- Hypno: a player who cannot afford the bet is TOLD SO
						     (stateConfig.explainInsufficientBalance, #222), so the disc
						     stays pressable then, as the shared ButtonBet does — the
						     template dropped the press, leaving a grey disc and no word
						     why on the button route (Space already explained). -->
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
						{@const lit = (hover === 'spin' || pressed === 'spin') && !dis}
						{@const art = discArt(BAR_KIT.spin, SPIN.r)}
						<!-- nor while the bar's menu is open (12-07: Space started a round behind it), nor where the jurisdiction
						     turns the spacebar off -->
						<OnHotkey hotkey="Space" disabled={stateConfig.jurisdiction.disabledSpacebar || stateModal.modal !== null || stateUi.menuOpen || (cannotAfford && !explains)} onpress={press} />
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
								if (!dis) press();
							}}
						>
							<Graphics draw={(g: PixiGraphics) => hitDisc(g, SPIN.r)} />
							<Container scale={pressed === 'spin' && !dis ? 0.95 : 1}>
								<!-- hover / press: the button's own lit drawing, never a white box -->
								{@render disc(BAR_KIT.spin, BAR_KIT.spinLit, SPIN.r, lit, 0xffffff)}
								{#if autoRunning}
									{@const well = art.face}
									{#if stateBet.autoSpinsCounter === Infinity}
										<Graphics y={-well * 0.12} draw={(g: PixiGraphics) => drawInfinity(g, well * 1.15, lit ? C.onSpinLit : C.onSpin)} />
									{:else}
										<Text
											y={-well * 0.12}
											anchor={0.5}
											text={String(stateBet.autoSpinsCounter)}
											style={text(stateBet.autoSpinsCounter > 99 ? well * 0.62 : well * 0.82, lit ? C.onSpinLit : C.onSpin, '900')}
										/>
									{/if}
									{#if autoRunSize === '∞'}
										<Graphics y={well * 0.62} draw={(g: PixiGraphics) => drawInfinity(g, well * 0.42, C.onSpinSub)} />
									{:else}
										<Text y={well * 0.62} anchor={0.5} text={autoRunSize} style={text(well * 0.32, C.onSpinSub, '900')} />
									{/if}
								{:else if has((BAR_KIT.icons.spin?.key ?? null))}
									<Container rotation={spinAngle}>
										{@render faceIcon((BAR_KIT.icons.spin?.key ?? null), art.face, stopping || dis ? 0.5 : 1)}
									</Container>
								{:else}
									<Container rotation={spinAngle}>
										<Graphics
											draw={(g: PixiGraphics) =>
												drawSpinIcon(g, art.face * 0.62, stopping || dis ? C.iconMuted : lit ? C.onSpinLit : C.onSpin, autoPanel && !stopping)}
										/>
									</Container>
								{/if}
							</Container>
						</Container>
					{/snippet}
				</ButtonBetProvider>
			{/if}

			<!-- ── autoplay + turbo ── -->
			<Container
				label="bar:auto"
				x={G.AUTO.x}
				y={G.AUTO.y}
				visible={!replay}
				eventMode={replay ? 'none' : 'static'}
				cursor={autoDisabled && !autoRunning ? 'default' : 'pointer'}
				alpha={autoDisabled && !autoRunning ? 0.45 : 1}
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
				<Graphics draw={(g: PixiGraphics) => hitDisc(g, G.AUTO.r + HIT_EXTRA, cutsFor(G.AUTO))} />
				<Container scale={pressed === 'auto' ? 0.94 : 1}>
					<!-- hover / press / the panel open: the lit drawing; a run dims the face warm -->
					{@const lit = !(autoDisabled && !autoRunning) && (hover === 'auto' || pressed === 'auto' || autoPanel)}
					{@const f = discArt(BAR_KIT.round, G.AUTO.r).face}
					{@render disc(BAR_KIT.round, BAR_KIT.roundLit, G.AUTO.r, lit, autoRunning ? 0xd9b9a6 : 0xffffff)}
					{#if has((BAR_KIT.icons.auto?.key ?? null))}
						{@render faceIcon((BAR_KIT.icons.auto?.key ?? null), f, autoRunning ? 0.75 : 1)}
					{:else}
						<Graphics draw={(g: PixiGraphics) => drawAutoIcon(g, f * 0.62, autoRunning ? C.iconMuted : lit ? C.iconLit : C.icon)} />
					{/if}
				</Container>
			</Container>
			<Container
				label="bar:turbo"
				x={TURBO.x}
				y={TURBO.y}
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
				<!-- in a replay Turbo stands alone (Auto Spin's slot): its circle is cut only by what stands beside it -->
				<Graphics draw={(g: PixiGraphics) => hitDisc(g, TURBO.r + HIT_EXTRA, cutsFor(TURBO))} />
				<Container scale={pressed === 'turbo' ? 0.94 : 1}>
					{@const lit = hover === 'turbo' || pressed === 'turbo'}
					{@const f = discArt(BAR_KIT.round, TURBO.r).face}
					{@render disc(BAR_KIT.round, BAR_KIT.roundLit, TURBO.r, lit, 0xffffff)}
					<!-- ON: a dark face inside the ring, gold bolt(s); turbo 2 shows TWO bolts, as the rules page says -->
					<Graphics
						visible={stateBet.isTurbo}
						draw={(g: PixiGraphics) => {
							g.clear();
							g.circle(0, 0, f * 1.02);
							g.fill({ color: C.turboOnFace });
						}}
					/>
					{#if has((BAR_KIT.icons.turbo?.key ?? null)) && !turbo2}
						{@render faceIcon((BAR_KIT.icons.turbo?.key ?? null), f, 1)}
					{:else if turbo2 && has((BAR_KIT.icons.turbo2?.key ?? null))}
						{@render faceIcon((BAR_KIT.icons.turbo2?.key ?? null), f, 1)}
					{:else if turbo2}
						<Container x={-f * 0.3}>
							<Graphics draw={(g: PixiGraphics) => drawBolt(g, f * 0.62, C.turboBolt)} />
						</Container>
						<Container x={f * 0.3}>
							<Graphics draw={(g: PixiGraphics) => drawBolt(g, f * 0.62, C.turboBolt)} />
						</Container>
					{:else}
						<Graphics draw={(g: PixiGraphics) => drawBolt(g, f * 0.78, stateBet.isTurbo ? C.turboBolt : lit ? C.iconLit : C.icon)} />
					{/if}
				</Container>
			</Container>

			<!-- ── autoplay rounds panel ── -->
			{#if autoPanel}
				<Container label="bar:autoPanel" x={autoAt.x} y={autoAt.y} scale={POP} eventMode="static" alpha={panelFade} onpointerup={(e) => e.stopPropagation()}>
					<!-- the painted pop-up frame round the panel (BAR_KIT.popPanel), opaque cream field -->
					<BarSlice part={BAR_KIT.popPanel} x={-POP_RIM} y={-POP_RIM} width={AUTO_P.w + 2 * POP_RIM} height={AUTO_P.h + 2 * POP_RIM} k={POP_K} />
					<Text x={AUTO_P.w / 2} y={30} anchor={0.5} text={i18nDerived.autoSpin()} style={text(26, C.panelText)} />
					<Text x={AUTO_P.w / 2} y={58} anchor={0.5} text={stateI18nDerived.translate('ROUNDS')} style={text(18, C.panelSub, '700')} />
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
							<!-- painted tiles; under the pointer the words turn red (never a grey box) -->
							<BarSlice part={sel ? BAR_KIT.popTileSel : BAR_KIT.popTile} x={0} y={0} width={148} height={56} k={TILE_K} />
							{#if o === '∞'}
								<!-- drawn: a type ∞ sits small and low (see drawInfinity) -->
								<Graphics x={74} y={28} draw={(g: PixiGraphics) => drawInfinity(g, 34, sel ? C.tileSelText : hover === `r${o}` ? C.tileSel : C.panelText)} />
							{:else}
								<Text x={74} y={28} anchor={0.5} text={o} style={text(22, sel ? C.tileSelText : hover === `r${o}` ? C.tileSel : C.panelText)} />
							{/if}
						</Container>
					{/each}
					<Container
						x={328}
						y={216}
						eventMode="static"
						cursor="pointer"
						onpointerover={over('rSTART')}
						onpointerout={out}
						onpointertap={(e) => {
							e.stopPropagation();
							startAuto();
						}}
					>
						<BarSlice part={hover === 'rSTART' ? BAR_KIT.popCtaLit : BAR_KIT.popCta} x={0} y={0} width={148} height={56} k={CTA_K} />
						<Text x={74} y={28} anchor={0.5} text="START" style={text(22, C.tileSelText)} />
					</Container>
				</Container>
			{/if}
		</Container>
	</MainContainer>
</Container>

<!-- ── menu panel: rises out of the bar above the menu button ─────────────────────────────────────────────── -->
{#if stateUi.menuOpen}
	<Container zIndex={3}>
		<MainContainer standard>
			<Container x={gx} y={gy} scale={s}>
				<Container label="bar:menuPanel" x={G.MENU_X0} y={menuTop} scale={POP} eventMode="static" alpha={panelFade}>
					<!-- the painted pop-up frame (BAR_KIT.popPanel): its cream field is opaque (D2 item 5) -->
					<BarSlice part={BAR_KIT.popPanel} x={-POP_RIM} y={-POP_RIM} width={MENU.w + 2 * POP_RIM} height={MENU.row * MENU_ROWS + 24 + 2 * POP_RIM} k={POP_K} />
					{#each menuRows as row, i (row.k)}
						<Container
							y={12 + i * MENU.row}
							eventMode="static"
							cursor="pointer"
							onpointerover={over(row.k)}
							onpointerout={out}
							onpointerup={() => openModal(row.k)}
						>
							<Rectangle width={MENU.w} height={MENU.row} alpha={hover === row.k ? 0.18 : 0.001} backgroundColor={C.tileSel} />
							{#if has(row.icon?.key ?? null)}
								<Sprite key={row.icon!.key} anchor={0.5} x={44} y={MENU.row / 2} width={50} height={50} />
							{:else}
								<Text x={44} y={MENU.row / 2} anchor={0.5} text={row.glyph} style={text(28, C.panelText)} />
							{/if}
							<Text x={86} y={MENU.row / 2} anchor={{ x: 0, y: 0.5 }} text={row.label} style={text(24, hover === row.k ? C.tileSel : C.panelText, '700')} />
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
							onpointermove={(e) => {
								if (dragging === sl.k) setVolume(sl.k, e.getLocalPosition(e.currentTarget).x);
							}}
							onpointerup={() => (dragging = null)}
							onpointerupoutside={() => (dragging = null)}
						>
							<Rectangle width={MENU.w} height={MENU.row} alpha={0.001} backgroundColor={0x000000} />
							{#if sl.k === 'sfx'}
								<!-- Hypno: drawn, not the 🔊 emoji — an emoji renders as a grey
								     colour picture that differs per OS, beside white text glyphs -->
								{#if has(BAR_KIT.icons.sound?.key ?? null)}
									<Sprite key={BAR_KIT.icons.sound!.key} anchor={0.5} x={44} y={MENU.row / 2} width={50} height={50} />
								{:else}
									<Container x={44} y={MENU.row / 2}>
										<Graphics draw={(g: PixiGraphics) => drawSpeaker(g, 26, C.panelText)} />
									</Container>
								{/if}
							{:else if has(BAR_KIT.icons.music?.key ?? null)}
								<!-- Fishnet 12-13 (A21): the painted note, not a type ♪ -->
								<Sprite key={BAR_KIT.icons.music!.key} anchor={0.5} x={44} y={MENU.row / 2} width={46} height={46} />
							{:else}
								<Text x={44} y={MENU.row / 2} anchor={0.5} text={sl.glyph} style={text(24, C.panelText)} />
							{/if}
							{#if has(BAR_KIT.slider?.track.key ?? null)}
								<!-- Fishnet 12-13 (A21): the painted groove, fill and knob (barKit.slider), 18 units tall -->
								{@const knobX = SLIDER.x0 + ((SLIDER.x1 - SLIDER.x0) * sl.value) / 100}
								<BarSlice part={BAR_KIT.slider.track} x={SLIDER.x0 - 6} y={MENU.row / 2 - 9} width={SLIDER.x1 - SLIDER.x0 + 12} height={18} k={18 / BAR_KIT.slider.track.size[1]} />
								<BarSlice part={BAR_KIT.slider.fill} x={SLIDER.x0 - 6} y={MENU.row / 2 - 9} width={Math.max(18, knobX - SLIDER.x0 + 12)} height={18} k={18 / BAR_KIT.slider.fill.size[1]} />
								<Sprite key={BAR_KIT.slider.knob.key} anchor={0.5} x={knobX} y={MENU.row / 2} width={34} height={34} />
							{:else}
							<Graphics
								draw={(g: PixiGraphics) => {
									g.clear();
									const y = MENU.row / 2;
									g.roundRect(SLIDER.x0, y - 4, SLIDER.x1 - SLIDER.x0, 8, 4);
									g.fill({ color: C.sliderTrack });
									const x = SLIDER.x0 + ((SLIDER.x1 - SLIDER.x0) * sl.value) / 100;
									g.roundRect(SLIDER.x0, y - 4, x - SLIDER.x0, 8, 4);
									g.fill({ color: C.sliderFill });
									g.circle(x, y, 13);
									g.fill({ color: C.sliderKnob });
									g.stroke({ width: 3, color: C.sliderKnobRim });
								}}
							/>
							{/if}
						</Container>
					{/each}
				</Container>
			</Container>
		</MainContainer>
	</Container>
{/if}
