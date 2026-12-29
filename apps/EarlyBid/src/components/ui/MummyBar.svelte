<script lang="ts">
	// THE BET BAR: the studio's painted-kit bar (house-rules D10; A21: no code-drawn plates).
	// The arrangement (mummyBarGeometry.ts header):
	//
	//   landscape  console: BUY BONUS plate · menu · BALANCE · WIN · − · BET · + · Spin · Auto Spin · Turbo
	//   portrait   menu · WIN · BUY BONUS plate / auto · − · Spin · + · turbo / BALANCE · BET
	//
	// Every figure stands on its own readout plate, caption over amount (house-rules D10 sizes). WIN is always
	// there ($0.00 between wins); while a win shows its plate is drawn lit and the figure turns gold. − and +
	// are round buttons either side of BET (the stake ladder's rules: dead at either end, in a round, in the free
	// games); BET itself still opens the stake list (InlineBetMenu). Free spins: no buy plate, no − / +. Every
	// texture, nine-slice margin and word colour comes from ONE table, game/barKit.ts; hover and press swap a
	// control's lit drawing in the same place at the same size (never a grey or white box).
	//
	// Kept from the v3 bar (house-rules D2 items 1-11 and the 12-07 fixes): the click-catcher mounted for good
	// (item 1); hover lights a control's own drawing (item 3); Spin stays pressable when the balance is short so the
	// player is told why (item 4); the menu's speaker is drawn and its panel opaque (item 5); the group stands on
	// the SCREEN's floor (item 6); portrait pop-ups 1.6x (item 7); ∞ drawn (item 8, here the painted ∞); a replay
	// keeps this bar with the replay card's six rows (item 11); touch circles of neighbouring buttons cut flat at
	// the midline; Space does nothing but close a panel while one is open (Engine [228]); the button containers carry
	// `bar:*` labels (the packaged-bar checks find the controls by them).
	//
	// This game's own wiring:
	//   · the board keeps its size (uiTheme.barHeight), so the group is FITTED round the housing and the side
	//     figure's soles (mummyBarGeometry.barGroup keep-out zones) and says where it stands (game/barFootprint);
	//     the pop-ups are drawn back up by what that fit took off, so they keep their size.
	//   · the replay-again button re-seeds the round through stateReplay.startRequested (ResumeBet.svelte).
	//   · the shared Auto Spin panel (Shift+A) is redirected to this bar's rounds panel; stateUi.barPanelOpen tells
	//     the shared space-hold that panel is open.
	//   · every word on the bar in the player's language (game/i18nText.ts; Arabic as one RTL run).
	//
	// Uses uiTheme.customLayout (components-ui-pixi): the package hands this component the same snippets every
	// built-in layout gets, and the shared behaviour pieces (ButtonBetProvider, cycleTurbo, createBetRepeat,
	// markBetChanged), so the rules certification already settled are the package's. Only the FACE is ours.
	import { CanvasTextMetrics, TextStyle, fontStringFromTextStyle } from 'pixi.js';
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
		cycleTurbo,
		createBetRepeat,
		markBetChanged,
		i18nDerived,
		uiTheme,
		type LayoutUiProps,
	} from 'components-ui-pixi';

	import { getContext } from '../../game/context';
	import { BAR_LABEL_FONT, BAR_LABEL_FONT_WEIGHT, BAR_VALUE_FONT, BAR_VALUE_FONT_WEIGHT } from '../../game/fonts';
	import { BAR_KIT, type KitDisc, type KitIcon, type KitPlate } from '../../game/barKit';
	import { showTier } from '../../game/showClock';
	import { twoLines } from '../../game/twoLines';
	import { barFootprint } from '../../game/barFootprint.svelte';
	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import { castTopStd, housingRect } from '../../game/cornerLogo';
	import { canvasLine, gameText } from '../../game/i18nText';
	import BarSlice from './BarSlice.svelte';
	import {
		AUTO_ROUNDS,
		barBoost,
		barGroup,
		barPieces,
		consoleK,
		fieldOf,
		plateK,
		type BarGeometry,
		type BarKeepOut,
		type BarMode,
		type Disc,
		type Rect,
		isTinyLandscape,
		P_CONSOLE_K,
	} from './mummyBarGeometry';

	const props: LayoutUiProps = $props();
	const context = getContext();
	const pixiApp = getContextApp();

	// ── the kit's word / mark colours (game/barKit.ts) ──────────────────────────────────────────────────────
	const C = BAR_KIT.colors;
	const I = BAR_KIT.icons;

	// ── state that decides what is drawn ──────────────────────────────────────────────────────────────────
	const idle = $derived(context.stateXstateDerived.isIdle());
	const autoRunning = $derived(stateBetDerived.hasAutoBetCounter());
	// A replay the game has not taken over still shows THIS bar with every betting control gone
	// (uiTheme.customLayoutOwnsReplay). This game does take its replays over (ResumeBet.svelte sets
	// stateReplay.enabled), so in practice this is the replay-again button's path; bareReplay stays as the guard.
	const bareReplay = $derived(!stateReplay.enabled && stateUi.config.mode === 'replay');
	const replay = $derived(stateReplay.enabled || bareReplay);
	const replaySpin = $derived(replay && !bareReplay);
	const hideBuy = $derived(uiTheme.buyBonusHideInFreeSpins && stateUi.freeSpinCounterShow);
	const cannotAfford = $derived(!stateBetDerived.isBetCostAvailable());
	const explains = $derived(stateConfig.explainInsufficientBalance);
	// Engine [174]: ReplayIntro.svelte publishes Mode / Base Bet / Cost Multiplier / Total Bet Cost / Payout
	// Multiplier / Total Win in stateReplay.summary; while a replay is on screen they take the plates' place.
	const replaySummary = $derived(replay ? stateReplay.summary : []);
	const hasSummary = $derived(replaySummary.length > 0);
	const mode: BarMode = $derived(hasSummary ? 'replay' : stateUi.freeSpinCounterShow || replay ? 'fg' : 'base');

	// ── where the group stands ─────────────────────────────────────────────────────────────────────────────
	// The board keeps its size (it is sized off uiTheme.barHeight in game/stateGame.svelte.ts), so the bar gives
	// way to it: no piece may reach into the housing's ink, and — while the side figure stands in its band — none
	// may reach above the figure's soles there.
	//
	// The figure's base goes a little under the bar's top edge (game/castPlacement.ts); the bar may come up to this much
	// above its own height there.
	const UNDER_CAST = 14;
	const box = $derived(context.stateLayoutDerived.mainLayoutStandard());
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const keepOut = $derived.by((): BarKeepOut[] => {
		const housing = housingRect(context);
		const gap = 8 * box.scale;
		const zones: BarKeepOut[] = [{ x0: housing.left - gap, x1: housing.right + gap, floor: housing.bottom + gap }];
		if (castTopStd(context, 0) !== null) {
			const toY = (y: number) => box.y + (y - box.height * box.anchor) * box.scale;
			const soles = toY(box.height - uiTheme.barHeight * barBoost(canvas, box.width) - UNDER_CAST);
			zones.push({ x0: housing.right, x1: canvas.width, floor: soles + gap });
		}
		return zones;
	});
	const group = $derived(barGroup(canvas, box, mode, replaySpin, keepOut));
	const portrait = $derived(group.portrait);
	// the layout's plates, re-shared when a long amount needs it (plateFit, Engine [219])
	const G = $derived.by(() => plateFit.G);
	const s = $derived(group.s);
	const gx = $derived(group.gx);
	const gy = $derived(group.gy);
	// what the width alone would have allowed: the pop-ups are drawn back up by what the keep-out fit took off,
	// so a fitted bar does not shrink its menus
	const sWide = $derived(Math.min(1, (box.width - 32) / group.G.W));
	const PANEL = $derived(G.PANEL);
	const SPIN = $derived(G.SPIN);
	const BUY = $derived(G.BUY);
	const CAP = $derived(G.CAPTION);
	const AMT = $derived(G.AMOUNT);
	const showBuy = $derived(mode === 'base' && !hideBuy && !replay);
	const showSteppers = $derived(mode === 'base' && !replay);
	const showPlates = $derived(mode !== 'replay');

	// Tell whoever needs it where the bar stands (game/barFootprint.svelte.ts): canvas px of the console's top (the
	// bar's top in portrait, which has no console), of the highest piece right of the housing (where the side
	// figure stands), and the fitted scale.
	$effect(() => {
		const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
		const px = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
		const right = housingRect(context).right;
		const tops = barPieces(G).filter((p) => px(p.x1) > right);
		barFootprint.scale = s;
		barFootprint.consoleTop = py(PANEL.y);
		barFootprint.sideTop = tops.length ? Math.min(...tops.map((p) => py(p.top))) : canvas.height;
	});

	let autoPanel = $state(false);
	// tell the shared space-hold the autoplay panel is open (Engine [228])
	$effect(() => {
		stateUi.barPanelOpen = autoPanel;
	});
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
	let hoveredAt = 0;
	const over = (k: string) => (e: { pointerType?: string }) => {
		if (e.pointerType === 'touch') return;
		if (hover !== k && performance.now() - hoveredAt > 80) context.eventEmitter.broadcast({ type: 'soundOnce', name: 'ui_hover' });
		hoveredAt = performance.now();
		hover = k;
	};
	const out = () => (hover = null);

	// ── words ──────────────────────────────────────────────────────────────────────────────────────────────
	// One face for words and figures (game/fonts.ts BAR_LABEL_FONT / BAR_VALUE_FONT). CJK, Arabic
	// and Devanagari labels fall through to the system's face for their script.
	const say = (str: string) => canvasLine(str);
	const text = (size: number, fill: number, figure = false) => ({
		fontFamily: figure ? BAR_VALUE_FONT : BAR_LABEL_FONT,
		fontWeight: (figure ? BAR_VALUE_FONT_WEIGHT : BAR_LABEL_FONT_WEIGHT) as '400',
		fontSize: size,
		fill,
	});

	// ── ink metrics: the plates centre their words' INK, not pixi's line boxes ──────────────
	// Measured with the face's own metrics (canvas measureText: actual ascent / descent / width) and pixi's font
	// ascent (where pixi puts the baseline in a Text), so a caption and its figure sit as one block in the middle
	// of the plate's field whatever the language.
	let fontsTick = $state(0);
	$effect(() => {
		if (typeof document !== 'undefined') void document.fonts?.ready.then(() => fontsTick++);
	});
	const measureCtx = typeof document !== 'undefined' ? document.createElement('canvas').getContext('2d') : null;
	type Ink = { w: number; asc: number; desc: number; fontAsc: number };
	const inkOf = (str: string, size: number, figure = false): Ink => {
		void fontsTick;
		const font = fontStringFromTextStyle(new TextStyle(text(size, 0, figure)));
		const fontAsc = CanvasTextMetrics.measureFont(font).ascent;
		if (!measureCtx) return { w: str.length * size * 0.6, asc: size * 0.72, desc: 0, fontAsc };
		measureCtx.font = font;
		const m = measureCtx.measureText(str);
		return { w: m.width, asc: m.actualBoundingBoxAscent, desc: Math.max(0, m.actualBoundingBoxDescent), fontAsc };
	};
	// every figure is centred on its digits' ink (a comma's tail and the dollar sign's overshoot hang into the
	// field's margin), so the block does not move when a count-up gains a comma
	const REF_AMOUNT = '0';
	/** what a figure leaves free inside its plate's rims, both sides together, x its font size: about 8 % of the plate a side */
	const FIGURE_AIR = $derived(isTinyLandscape(canvas) ? 0.5 : 0.8);
	type PlateText = { cx: number; capCx: number; capBase: number; amtBase: number; cs: number; as: number; capTop: number; amtTop: number };
	/**
	 * A caption over a figure inside a plate's text field `f`: both as large as `capSize` / `amtSize` allow, each
	 * shrunk on its own to the field's width (a long figure never runs onto the frame: Engine [219]), the pair
	 * shrunk together to the field's height, the ink block centred in the field.
	 */
	const plateText = (f: Rect, cap: string, amt: string, capSize: number, amtSize: number, maxAs: number): PlateText => {
		const c = inkOf(cap, capSize);
		const a = inkOf(amt, amtSize, true);
		const ref = inkOf(REF_AMOUNT, amtSize, true);
		const gap = amtSize * 0.14;
		const v = Math.min(1, f.h / Math.max(1, c.asc + c.desc + gap + ref.asc));
		const room = f.w - amtSize * 0.2;
		const cs = Math.min(v, room / Math.max(1, c.w));
		const as = Math.min(v, maxAs, (f.w - amtSize * FIGURE_AIR) / Math.max(1, a.w));
		const g = gap * Math.min(cs, as);
		const total = (c.asc + c.desc) * cs + g + (ref.asc + ref.desc) * as;
		const top = f.y + f.h / 2 - total / 2;
		const capBase = top + c.asc * cs;
		const amtBase = capBase + c.desc * cs + g + ref.asc * as;
		return { cx: f.x + f.w / 2, capCx: f.x + f.w / 2, capBase, amtBase, cs, as, capTop: -c.fontAsc, amtTop: -a.fontAsc };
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
		// quicker in turbo: the next amount must not overtake this one
		void winTween.set(stateBet.winBookEventAmount, { duration: [400, 280, 180][showTier()] });
	});
	const balanceText = $derived(numberToCurrencyString(balanceTween.current));
	const showWin = $derived(stateBet.winBookEventAmount > 0);
	// house-rules D10: WIN is always on the bar, at 0 between wins (the count-up's decimals decided once from its final amount)
	const winText = $derived(showWin ? bookEventAmountToCountUpString(winTween.current, stateBet.winBookEventAmount) : numberToCurrencyString(0));
	const winFinalText = $derived(showWin ? bookEventAmountToCountUpString(stateBet.winBookEventAmount, stateBet.winBookEventAmount) : numberToCurrencyString(0));
	const betText = $derived(numberToCurrencyString(stateBetDerived.betCost()));
	const capBalance = $derived(say(i18nDerived.balance()));
	const capWin = $derived(say(i18nDerived.win()));
	const capBet = $derived(say(i18nDerived.betAmount()));

	// ── long amounts (Engine [219]: MX$399,400,000.00 balances, MX$1,000,000.00 bets) ──────────
	// The three figures shrink TOGETHER, never one alone: when a figure does not fit its plate at full size the
	// plates' combined width is shared out by what each figure needs (landscape: BALANCE, WIN, BET; portrait:
	// BALANCE and BET share their row, WIN may widen into the WIN row's free columns), and if even that is not
	// enough all three are drawn at one scale (`k`). The − button slides with BET; + and Spin never move. WIN is
	// sized for the win's FINAL figure, so a count-up does not re-share the plates every frame.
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
	/**
	 * Pop-out S: the captions are as small as they may get there (Engine [195]), so a long one counts in the sharing too
	 * (GANANCIA, ВЫИГРЫШ on WIN's plate): all three captions grow to the same size, as large as the room beside the figures
	 * allows, and the figures give up to 8 % for it. Returns what `share` asks for (each plate's width without `fixed`)
	 * and the figures' scale. Figures too long for the plates as they are: the figures alone decide.
	 */
	const withCaptions = (G0: BarGeometry, k: number, D: number[], figures: number[], fixed: number) => {
		const caps = [capBalance, capWin, capBet].map((cap) => inkOf(cap, G0.CAPTION));
		const ref = inkOf(REF_AMOUNT, G0.AMOUNT, true);
		/** the plate width in which caption `i` stands at `c` of its full size: plateText's own sum, turned round */
		const need = (i: number, c: number) => {
			let w = D[i];
			for (let turn = 0; turn < 4; turn++) {
				const f = fieldOf({ x: 0, y: 0, w, h: G0.BAL.h }, PLATE, k);
				const ink = caps[i].asc + caps[i].desc + G0.AMOUNT * 0.14 + ref.asc;
				const v = Math.min(1, f.h / Math.max(1, ink));
				w = caps[i].w * v * c + f.x + G0.AMOUNT * 0.2 + (w - f.x - f.w);
			}
			return w - fixed;
		};
		const at = (c: number, k: number) => figures.map((w, i) => Math.max(w * k, need(i, c)));
		const room = D.reduce((a, b) => a + b, 0) - fixed * D.length;
		const fits = (c: number, k: number) => at(c, k).reduce((a, b) => a + b, 0) <= room;
		for (const k of [1, 0.96, 0.92]) {
			if (fits(1, k)) return { nat: at(1, k), k };
			if (k > 0.92 || !fits(0, k)) continue;
			let [lo, hi] = [0, 1];
			for (let turn = 0; turn < 12; turn++) {
				const c = (lo + hi) / 2;
				if (fits(c, k)) lo = c;
				else hi = c;
			}
			return { nat: at(lo, k), k };
		}
		return { nat: figures, k: 1 };
	};
	const plateFit = $derived.by(() => {
		const G0 = group.G;
		if (G0.mode === 'replay' || replay) return { G: G0, k: 1 };
		const k0 = plateK(PLATE, G0.BAL.h);
		// a plate's width beyond its figure: the frame either side of the field, and plateText's air
		const fixed = (PLATE.field.l - PLATE.pad.l + PLATE.field.r - PLATE.pad.r) * k0 + G0.AMOUNT * FIGURE_AIR;
		// pop-out S shares the plates at every amount: every digit counts as a 0 there, so a running balance does not nudge them
		const tiny = isTinyLandscape(canvas);
		const nat = (str: string) => inkOf(tiny ? str.replace(/\d/g, '0') : str, G0.AMOUNT, true).w;
		const wB = nat(balanceText);
		const wW = nat(winFinalText);
		const wT = nat(betText);
		if (!G0.portrait) {
			const D = [G0.BAL.w, G0.WIN.w, G0.BET.w];
			const figures = [wB, wW, wT];
			const ask = tiny ? withCaptions(G0, k0, D, figures, fixed) : { nat: figures, k: 1 };
			const r = share(D, ask.nat, fixed);
			if (r.same) return { G: G0, k: ask.k };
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
				k: Math.min(r.k, ask.k),
			};
		}
		const row = share([G0.BAL.w, G0.BET.w], [wB, wT], fixed);
		// WIN may widen as far as the menu button and the buy plate either side of it allow
		const winRoom = Math.min(G0.WIN.x + G0.WIN.w / 2 - (G0.MENU.x + G0.MENU.r + 10), G0.BUY.x - 10 - (G0.WIN.x + G0.WIN.w / 2)) * 2;
		const winW = Math.min(winRoom, Math.max(G0.WIN.w, fixed + wW));
		const kW = Math.min(1, (winW - fixed) / Math.max(1, wW));
		if (row.same && winW === G0.WIN.w) return { G: G0, k: 1 };
		const gap = G0.BET.x - (G0.BAL.x + G0.BAL.w);
		const [b, t] = row.w;
		return {
			G: {
				...G0,
				BAL: { ...G0.BAL, w: b },
				BET: { ...G0.BET, x: G0.BAL.x + b + gap, w: t },
				WIN: { ...G0.WIN, x: G0.WIN.x + G0.WIN.w / 2 - winW / 2, w: winW },
			},
			k: Math.min(row.k, kW),
		};
	});
	const balText = $derived(plateText(plateField(G.BAL), capBalance, replay ? '—' : balanceText, CAP, AMT, plateFit.k));
	const winPlateText = $derived(plateText(plateField(G.WIN), capWin, winText, CAP, AMT, plateFit.k));
	const betPlateText = $derived(plateText(plateField(G.BET), capBet, betText, CAP, AMT, plateFit.k));
	/** the arrow after BET's caption: the stake list opens from this plate. Left out where a long word needs the room. */
	const betArrow = $derived.by(() => {
		const cap = inkOf(capBet, CAP);
		const size = CAP * betPlateText.cs * 0.86;
		const x = betPlateText.capCx + (cap.w * betPlateText.cs) / 2 + size * 0.72;
		const f = plateField(G.BET);
		return { x, y: betPlateText.capBase - (cap.asc * betPlateText.cs) / 2, size, fits: x + size * 0.45 <= f.x + f.w };
	});

	// ── stake − / + (ButtonIncrease / ButtonDecrease's rules) ──────────────────────────────────────────────
	const options = $derived([...stateConfig.betAmountOptions].sort((a, b) => a - b));
	const biggest = $derived(options.length ? options[options.length - 1] : stateConfig.maxBet);
	const smallest = $derived(options.length ? options[0] : stateConfig.minBet);
	const canStep = $derived(options.length > 0 || stateConfig.stepBet > 0);
	const upDisabled = $derived(!idle || !canStep || stateBet.betAmount >= biggest || replay);
	const downDisabled = $derived(!idle || !canStep || stateBet.betAmount <= smallest || replay);
	const step = (dir: 1 | -1) => {
		if ((dir > 0 ? upDisabled : downDisabled) || !canStep) return;
		context.eventEmitter.broadcast({ type: 'soundOnce', name: dir > 0 ? 'ui_bet_up' : 'ui_bet_down' });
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
		{ dir: -1 as const, d: G.MINUS, dis: downDisabled, rep: downRepeat, k: 'minus', icon: I.minus },
		{ dir: 1 as const, d: G.PLUS, dis: upDisabled, rep: upRepeat, k: 'plus', icon: I.plus },
	]);

	// While the feature-buy menu is open the bar fades out over ~0.12 s (the menu carries its own stake stepper,
	// ui/BetStepper.svelte).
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

	// ── the BUY BONUS plate (ButtonBuyBonus's rules). WARM ROOM and PACKED ROOM are 'activate' modes: while one is on
	// the plate carries an ON tile, and pressing it still opens the feature menu, where the
	// boost is turned off or swapped for the other one ──────────────────────────────────────────────────────────
	const activation = $derived(stateBetDerived.activeBetMode()?.type === 'activate');
	/** what the region switches off (authenticate's jurisdiction block): the control stays, dimmed, and does nothing */
	const region = $derived(stateConfig.jurisdiction);
	const buyDisabled = $derived(!idle || region.disabledBuyFeature);
	const pressBuy = () => {
		if (buyDisabled) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateModal.modal = { name: 'buyBonus' };
	};
	const buyLit = $derived(!buyDisabled && (hover === 'buy' || pressed === 'buy'));
	/** the plate drawn into BUY (its opaque shape fills the box), relative to BUY's centre */
	const buyArt = $derived.by(() => {
		const e = BAR_KIT.buy;
		const k = BUY.w / Math.max(1, e.size[0] - e.pad.l - e.pad.r);
		const x0 = -BUY.w / 2 - e.pad.l * k;
		const y0 = -BUY.h / 2 - e.pad.t * k;
		return { k, w: e.size[0] * k, h: e.size[1] * k, cx: x0 + (e.size[0] * k) / 2, cy: y0 + (e.size[1] * k) / 2, x0, y0 };
	});
	// BUY BONUS (social: the shared i18n's own word) in the player's language, in the plate's paper field: two lines
	// (twoLines: BUY / BONUS; a label without a space breaks between words), the ink block centred in the field,
	// each line centred on its own, as large as the field lets it
	const buyLabel = $derived.by(() => {
		const e = BAR_KIT.buy;
		const L = e.label;
		const band = {
			x: buyArt.x0 + L.x * buyArt.w + (L.w * buyArt.w) / 2,
			y: buyArt.y0 + L.y * buyArt.h + (L.h * buyArt.h) / 2,
			w: L.w * buyArt.w,
			h: L.h * buyArt.h,
		};
		// a boost on: the words run in one line over the ON tile, so both stay large enough to read on a phone
		const live = activation ? { ...band, y: band.y - band.h * 0.22, h: band.h * 0.52 } : band;
		const raw = i18nDerived.buyBonus();
		const parts = (e.lines > 1 && !activation ? twoLines(raw) : [raw]).map(say);
		const size = 40;
		const gap = size * 0.18;
		const ms = parts.map((p) => ({ str: p, m: inkOf(p, size) }));
		const inkH = ms.reduce((a, { m }) => a + m.asc + m.desc, 0) + gap * (ms.length - 1);
		const inkW = Math.max(1, ...ms.map(({ m }) => m.w));
		const sc = Math.min((live.h * (ms.length > 1 ? (isTinyLandscape(canvas) ? 0.96 : 0.84) : 0.66)) / Math.max(1, inkH), (live.w * (activation ? 0.94 : 0.86)) / inkW);
		let y = live.y - (inkH * sc) / 2;
		const lines = ms.map(({ str, m }) => {
			const base = y + m.asc * sc;
			y = base + (m.desc + gap) * sc;
			return { str, base, top: -m.fontAsc };
		});
		return { size, sc, lines, band };
	});

	// ── autoplay: an inline rounds panel, started from the spin button ───────────────────────────────────────
	const AUTO_OPTIONS: AutoSpinsText[] = [...AUTO_ROUNDS].filter((o) => o in AUTO_SPINS_TEXT_OPTION_MAP) as AutoSpinsText[];
	const autoDisabled = $derived(region.disabledAutoplay || stateBet.isSpaceHold || (!idle && !autoRunning) || (cannotAfford && !explains));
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
	// The shared Auto Spin panel (components-ui-html ModalAutoSpin, with its loss and single-win limits) is still
	// reachable by the platform shortcut (Shift+A, components-ui-pixi EnableShortcuts). This bar's autoplay is
	// rounds only, so that route opens this bar's own panel instead.
	$effect(() => {
		if (stateModal.modal?.name !== 'autoSpin') return;
		stateModal.modal = null;
		if (idle && !replay && !autoDisabled) {
			stateUi.menuOpen = false;
			autoPanel = true;
			fadeIn();
		}
	});

	// ── turbo (ButtonTurbo's rules: cycleTurbo; two tiers here, uiTheme.turboTiers: off, turbo, super turbo) ─
	/** super turbo is on: two bolts in place of one */
	const turbo2 = $derived(stateBet.isTurbo && uiTheme.turboTiers > 1 && stateBet.turboLevel > 1);
	const pressTurbo = () => {
		if (stateBet.isSpaceHold || region.disabledTurbo) return;
		context.eventEmitter.broadcast({ type: 'soundOnce', name: 'ui_toggle' });
		cycleTurbo();
	};
	// pressing Spin while the reels run plays the rest of the round at turbo speed
	context.eventEmitter.subscribeOnMount({
		stopButtonClick: () => region.disabledSlamstop || stateBetDerived.updateIsTurbo(true, { persistent: false }),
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

	// ── the two pop-ups (menu, autoplay rounds) on the HUD's net-banner card (BAR_KIT.popPanel) ─────────────
	// On a phone held upright the pop-ups came out ~175 px wide (D2 item 7): there they are drawn 1.6x. In
	// landscape they are drawn back up by whatever the keep-out fit took off the bar.
	const POP_BASE = $derived(portrait ? 1.6 : Math.min(1.5, sWide / Math.max(0.01, s)));
	/** where both pop-ups rise from: the console's top, or (portrait) the bar's top */
	const riseY = $derived(PANEL.y);
	const MENU = { w: 380, row: 70 };
	const MENU_ROWS = 5;
	const MENU_H = MENU.row * MENU_ROWS + 24;
	const AUTO_P = { w: 488, h: 288 };
	// The card is drawn round each panel's box at POP_K (texture -> panel units): its paper field then starts
	// field x POP_K in from the card's edge, so the card stands POP_RIM out round the box and the box's words sit
	// on the sand. panel.png's eyelets sit in the stretch bands; at 0.55 the near-square menu stretches them ~1.6x
	// down its sides (the autoplay panel, 1.5:1, about 1.2x) — see the note at the top of game/barKit.ts.
	const POP_K = 0.55;
	const POP_RIM = Math.ceil(Math.max(BAR_KIT.popPanel.field.l, BAR_KIT.popPanel.field.r, BAR_KIT.popPanel.field.t, BAR_KIT.popPanel.field.b) * POP_K) + 2;
	const TILE_H = 56;
	const TILE_K = TILE_H / BAR_KIT.popTile.size[1];
	const CTA_K = TILE_H / BAR_KIT.popCta.size[1];
	// On a low window (pop-outs 400x225 and 800x450, a phone on its side) they grow until their rows' words are POP_WORD px
	// high, or the room above the console is used up: they were 3-4 px on 400x225 (Engine [195]).
	const POP_WORD = 12.5;
	const popRoom = $derived(riseY - 16 - (box.height / 2 - canvas.height / (2 * box.scale) - gy) / s - 14);
	const popFor = (height: number) =>
		portrait ? POP_BASE : Math.max(POP_BASE, Math.min(POP_WORD / (24 * box.scale * s), popRoom / (height + 2 * POP_RIM)));
	const POP_MENU = $derived(popFor(MENU_H));
	const POP_AUTO = $derived(popFor(AUTO_P.h));
	const menuAt = $derived({ x: G.MENU_X0 + POP_RIM * POP_MENU, y: riseY - 16 - (MENU_H + POP_RIM) * POP_MENU });
	const autoAt = $derived(
		portrait
			? { x: G.W / 2 - (AUTO_P.w * POP_AUTO) / 2, y: riseY - 16 - (AUTO_P.h + POP_RIM) * POP_AUTO }
			: { x: (PANEL.x + PANEL.w) - (AUTO_P.w + POP_RIM) * POP_AUTO, y: riseY - 16 - (AUTO_P.h + POP_RIM) * POP_AUTO },
	);
	// volume sliders: drag along the track, 0..100
	let dragging = $state<'sfx' | 'music' | null>(null);
	const SLIDER = { x0: 96, x1: 340 };
	const sliders = $derived([
		{ k: 'sfx' as const, value: stateSound.volumeValueSoundEffect, icon: I.sound },
		{ k: 'music' as const, value: stateSound.volumeValueMusic, icon: I.music },
	]);
	// every row and slider has the kit's painted icon: no type or emoji glyphs (A5 / A21)
	const menuRows = $derived([
		{ k: 'gameRules' as const, label: say(i18nDerived.info()), icon: I.info },
		{ k: 'payTable' as const, label: say(i18nDerived.payTable()), icon: I.paytable },
		{ k: 'settings' as const, label: say(i18nDerived.settings()), icon: I.settings },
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
	// multiplier / total win
	const sumField = $derived(fieldOf(G.SUM, PLATE, SUM_K));
	const SUM_COLS = 3;
	const sumRows = $derived(Math.max(1, Math.ceil(replaySummary.length / SUM_COLS)));
	const sumCellW = $derived(sumField.w / SUM_COLS);
	const sumPitch = $derived(sumField.h / sumRows);
	// caption + value as large as a row's pitch allows (caption 0.4 of it, value 0.56)
	const SUM_CAP = $derived(Math.min(portrait ? 34 : 24, sumPitch * 0.4));
	const SUM_VAL = $derived(Math.min(portrait ? 46 : 32, sumPitch * 0.56));
	const sumCaptionScale = $derived(
		Math.min(1, ...replaySummary.map((row) => (sumCellW - 18) / Math.max(1, inkOf(say(row.label), SUM_CAP).w))),
	);
	/** a value keeps this far off its column's left edge */
	const SUM_LEFT = 9;
	const sumValueScale = (value: string, i: number) => Math.min(1, (sumCellW - 9 - SUM_LEFT) / Math.max(1, inkOf(value, SUM_VAL, true).w));
	const sumValueX = (value: string, i: number) =>
		Math.max(0, SUM_LEFT + (inkOf(value, SUM_VAL, true).w * sumValueScale(value, i)) / 2 - sumCellW / 2);
	// pop-out S (400x225): caption and value stand on ONE line, or the captions come out 5 px high. Every word has the same
	// scale, and each column is as wide as its own words need (GRAND WHITE GLOVE beside a 1x).
	const sumInline = $derived(!portrait && isTinyLandscape(canvas));
	const LINE = { cap: 36, val: 42, gap: 18, pad: 14 };
	const lines = $derived.by(() => {
		const need = replaySummary.map((row) => inkOf(say(row.label), LINE.cap).w + LINE.gap + inkOf(row.value, LINE.val, true).w);
		const columns = Array.from({ length: SUM_COLS }, (_, c) => Math.max(1, ...need.slice(c * sumRows, (c + 1) * sumRows)));
		const room = sumField.w - 2 * LINE.pad * SUM_COLS;
		const total = columns.reduce((sum, w) => sum + w, 0);
		const k = Math.min(1, room / total);
		const spare = (room - total * k) / SUM_COLS;
		const edges = [sumField.x];
		columns.forEach((w, c) => edges.push(edges[c] + w * k + 2 * LINE.pad + spare));
		return { k, edges };
	});
	const sumLine = (i: number) => {
		const c = Math.floor(i / sumRows);
		return {
			y: sumField.y + sumPitch * ((i % sumRows) + 0.5),
			captionX: lines.edges[c] + LINE.pad,
			valueX: lines.edges[c + 1] - LINE.pad,
		};
	};
	const sumDivider = (c: number) => (sumInline ? lines.edges[c + 1] : sumField.x + sumCellW * (c + 1));
	const sumCell = (i: number) => {
		const col = Math.floor(i / sumRows);
		const row = i % sumRows;
		const cy = sumField.y + sumPitch * (row + 0.5);
		return { x: sumField.x + sumCellW * (col + 0.5), captionY: cy - sumPitch * 0.21, valueY: cy + sumPitch * 0.19 };
	};

	// ── touch circles: a little past the drawn disc, cut flat halfway to a neighbour ─────────────────────────
	// (self-check 12-07 [193]: two whole touch discs overlapped and the later one took the other's rim.) Every
	// neighbour in the same row — round button, Spin, plate or the buy plate — cuts a round button's circle at the
	// middle of the gap between their drawings.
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
	// an invisible hit area (alpha 0.001), not a drawing
	const hitDisc = (g: PixiGraphics, r: number, c: Cut = {}) => {
		g.clear();
		const pts: number[] = [];
		for (let i = 0; i < 48; i++) {
			const a = (i / 48) * Math.PI * 2;
			pts.push(Math.max(-(c.l ?? r), Math.min(c.r ?? r, Math.cos(a) * r)), Math.sin(a) * r);
		}
		g.poly(pts).fill({ color: 0x000000, alpha: 0.001 });
	};
	/** the icon's registry key (every BAR_KIT icon this bar draws is registered by barKitAssets) */
	const keyOf = (icon: KitIcon) => icon?.key ?? '';
</script>

<!-- a round button's drawing: the normal face, or its lit drawing on hover / press (never a white box) -->
{#snippet disc(slot: KitDisc, litSlot: KitDisc, r: number, lit: boolean)}
	{@const art = discArt(slot, r)}
	{@const lart = discArt(litSlot, r)}
	<Sprite key={slot.key} anchor={0.5} x={art.ox} y={art.oy} width={art.w} height={art.h} visible={!lit} />
	<Sprite key={litSlot.key} anchor={0.5} x={lart.ox} y={lart.oy} width={lart.w} height={lart.h} visible={lit} />
{/snippet}

<!-- a painted icon on a face of radius f: its square is drawn 1.56 f wide (0.78 of the face's diameter), and the
     mark fills ~0.78 of its square (BAR_KIT.icons), so the ink spans ~0.6 of the face -->
{#snippet faceIcon(icon: KitIcon, f: number, alpha: number, tint: number = 0xffffff)}
	<Sprite key={keyOf(icon)} anchor={0.5} width={f * 1.56} height={f * 1.56} {alpha} {tint} />
{/snippet}

<!-- a caption over a figure on a readout plate (positions from plateText) -->
{#snippet plateWords(L: PlateText, cap: string, amt: string, capFill: number, amtFill: number)}
	<Container x={L.capCx} y={L.capBase} scale={L.cs}>
		<Text anchor={{ x: 0.5, y: 0 }} y={L.capTop} text={cap} style={text(CAP, capFill)} />
	</Container>
	<Container x={L.cx} y={L.amtBase} scale={L.as}>
		<Text anchor={{ x: 0.5, y: 0 }} y={L.amtTop} text={amt} style={text(AMT, amtFill, true)} />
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

<!-- a click anywhere else closes the menu / autoplay panel. Mounted for good and only switched on while a panel
     is open (D2 item 1): pixi-svelte adds every node with addChild and nothing sorts by zIndex, so an {#if open}
     version was appended ABOVE the bar the moment a panel opened and swallowed the presses on the autoplay panel
     and on Spin. -->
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
			<!-- ── console: the kit's strip (landscape) or its upright panel (portrait), corners never stretched ── -->
			<Container label="bar:console">
				<BarSlice part={BAR_KIT.console} x={PANEL.x} y={PANEL.y} width={PANEL.w} height={PANEL.h} k={CONSOLE_K} visible={!portrait} />
				<BarSlice part={BAR_KIT.consoleTall} x={PANEL.x} y={PANEL.y} width={PANEL.w} height={PANEL.h} k={P_CONSOLE_K} visible={portrait} />
			</Container>

			<!-- ── the BUY BONUS plate: its two lines written in the plate's paper field ── -->
			<Container
				label="bar:buy"
				x={BUY.x + BUY.w / 2}
				y={BUY.y + BUY.h / 2}
				visible={showBuy}
				eventMode={showBuy ? 'static' : 'none'}
				cursor={buyDisabled ? 'default' : 'pointer'}
				tint={buyDisabled ? C.resting : 0xffffff}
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
					{#each buyLabel.lines as line, i (i)}
						<Container x={buyLabel.band.x} y={line.base} scale={buyLabel.sc}>
							<Text anchor={{ x: 0.5, y: 0 }} y={line.top} text={line.str} style={text(buyLabel.size, buyLit ? C.buyLabelLit : C.buyLabel)} />
						</Container>
					{/each}
					{#if activation}
						<!-- a boost (WARM ROOM / PACKED ROOM) is on: ON on the kit's option tile, over the plate's foot -->
						{@const th = buyLabel.band.h * 0.46}
						<Container x={buyLabel.band.x} y={buyLabel.band.y + buyLabel.band.h * 0.5 - th * 0.56}>
							<BarSlice part={BAR_KIT.popTile} x={-th * 1.5} y={-th / 2} width={th * 3} height={th} k={th / BAR_KIT.popTile.size[1]} />
							<Text anchor={0.5} text="ON" style={text(th * 0.74, C.onDark)} />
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
					{@render disc(BAR_KIT.round, BAR_KIT.roundLit, G.MENU.r, lit)}
					<!-- both marks mounted for good, switched by `visible` (an {#if} swap appends the new one on top) -->
					<Container visible={!stateUi.menuOpen}>{@render faceIcon(I.menu, f, 1)}</Container>
					<Container visible={stateUi.menuOpen}>{@render faceIcon(I.menuClose, f, 1)}</Container>
				</Container>
			</Container>

			<!-- ── BALANCE / WIN / BET plates ── -->
			<Container label="bar:balance" x={G.BAL.x} y={G.BAL.y} visible={showPlates}>
				<BarSlice part={PLATE} x={0} y={0} width={G.BAL.w} height={G.BAL.h} k={PLATE_K} />
				{@render plateWords(balText, capBalance, replay ? '—' : balanceText, C.caption, C.figure)}
			</Container>
			<!-- WIN is always there; while a win shows the plate's lit drawing is shown and the figure turns gold -->
			<Container label="bar:win" x={G.WIN.x} y={G.WIN.y} visible={showPlates}>
				<BarSlice part={PLATE} x={0} y={0} width={G.WIN.w} height={G.WIN.h} k={PLATE_K} visible={!showWin} />
				<BarSlice part={PLATE_LIT} x={0} y={0} width={G.WIN.w} height={G.WIN.h} k={PLATE_K} visible={showWin} />
				{@render plateWords(winPlateText, capWin, winText, C.caption, showWin ? C.winFigure : C.figure)}
			</Container>
			<!-- a readout at full strength at all times (house-rules D10: BET always legible); while the stake list can open, a
			     small arrow beside the caption says so -->
			<Container
				label="bar:bet"
				x={G.BET.x}
				y={G.BET.y}
				visible={showPlates}
				eventMode={showPlates ? 'static' : 'none'}
				cursor={idle && !replay ? 'pointer' : 'default'}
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
				{@render plateWords(betPlateText, capBet, betText, C.caption, C.figure)}
				<Sprite key={keyOf(I.play)} visible={showSteppers && betArrow.fits} anchor={0.5} x={betArrow.x} y={betArrow.y} width={betArrow.size} height={betArrow.size} rotation={-Math.PI / 2} tint={idle ? C.caption : C.resting} />
			</Container>

			<!-- ── replay: mode, base bet, multiplier, real cost, payout, total win (mounted for good) ── -->
			<Container label="bar:replay-summary" visible={hasSummary}>
				<BarSlice part={PLATE} x={G.SUM.x} y={G.SUM.y} width={G.SUM.w} height={G.SUM.h} k={SUM_K} />
				<!-- the kit's rod turned upright between the columns -->
				{#each Array.from({ length: SUM_COLS - 1 }, (_, c) => sumDivider(c)) as x, c (c)}
					<Sprite
						key={BAR_KIT.divider.key}
						anchor={0.5}
						{x}
						y={sumField.y + sumField.h * 0.5}
						rotation={Math.PI / 2}
						width={sumField.h * 0.84}
						height={6}
						alpha={0.8}
					/>
				{/each}
				{#each replaySummary as row, i (i)}
					{#if sumInline}
						{@const line = sumLine(i)}
						<Container x={line.captionX} y={line.y} scale={lines.k}>
							<Text anchor={{ x: 0, y: 0.5 }} text={say(row.label)} style={text(LINE.cap, C.caption)} />
						</Container>
						<Container x={line.valueX} y={line.y} scale={lines.k}>
							<Text anchor={{ x: 1, y: 0.5 }} text={row.value} style={text(LINE.val, row.tone === 'win' ? C.winFigure : C.figure, true)} />
						</Container>
					{:else}
						{@const cell = sumCell(i)}
						<Container x={cell.x} y={cell.captionY} scale={sumCaptionScale}>
							<Text anchor={0.5} text={say(row.label)} style={text(SUM_CAP, C.caption)} />
						</Container>
						<Container x={cell.x + sumValueX(row.value, i)} y={cell.valueY} scale={sumValueScale(row.value, i)}>
							<Text anchor={0.5} text={row.value} style={text(SUM_VAL, row.tone === 'win' ? C.winFigure : C.figure, true)} />
						</Container>
					{/if}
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
					tint={c.dis ? C.resting : 0xffffff}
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
						{@render disc(BAR_KIT.round, BAR_KIT.roundLit, c.d.r, lit)}
						{@render faceIcon(c.icon, f, 1)}
					</Container>
				</Container>
			{/each}

			<!-- ── Spin ── -->
			{#if bareReplay}
				<!-- nothing to press: the round plays from the replay card, which comes back after each run -->
			{:else if replay}
				<!-- replay again: Spin's own painting with the replay mark. The shared ButtonReplay's rules (dead while the
				     round runs; a press re-seeds the round through stateReplay.startRequested, ResumeBet.svelte) -->
				{@const replayDead = stateReplay.running}
				{@const replayLit = (hover === 'replay' || pressed === 'replay') && !replayDead}
				{@const art = discArt(BAR_KIT.spin, SPIN.r)}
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
					<Graphics draw={(g: PixiGraphics) => hitDisc(g, SPIN.r)} />
					<Container scale={pressed === 'replay' && !replayDead ? 0.95 : 1}>
						{@render disc(BAR_KIT.spin, BAR_KIT.spinLit, SPIN.r, replayLit)}
						{@render faceIcon(I.replay, art.face, replayDead ? 0.5 : 1)}
					</Container>
				</Container>
			{:else}
				<ButtonBetProvider>
					{#snippet children({ key, onpress })}
						{@const stopping = key === 'stop_default' || key === 'stop_disabled'}
						<!-- a player who cannot afford the bet is TOLD SO (D2 item 4, stateConfig.explainInsufficientBalance,
						     [222]): the disc stays pressable then and opens the notice, as the shared ButtonBet does -->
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
						<!-- Engine [228]: Space is harmless inside a panel. With the autoplay or menu panel open it only closes
						     the panel (it used to start autoplay, or a round with the menu still open: self-check 2026-11-12);
						     pressing Spin with the autoplay panel open still starts it — that is the panel's own confirm, a
						     deliberate click. Nor where the jurisdiction turns the spacebar off. -->
						<OnHotkey
							hotkey="Space"
							disabled={stateConfig.jurisdiction.disabledSpacebar || stateModal.modal !== null || stateUi.menuOpen || autoPanel || (cannotAfford && !explains)}
							onpress={press}
						/>
						<OnHotkey
							hotkey="Space"
							disabled={stateConfig.jurisdiction.disabledSpacebar || stateModal.modal !== null || (!stateUi.menuOpen && !autoPanel)}
							onpress={() => {
								stateUi.menuOpen = false;
								autoPanel = false;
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
								if (!dis) press();
							}}
						>
							<Graphics draw={(g: PixiGraphics) => hitDisc(g, SPIN.r)} />
							<Container scale={pressed === 'spin' && !dis ? 0.95 : 1}>
								{@const well = art.face}
								<!-- hover / press: the button's own lit drawing, never a white box -->
								{@render disc(BAR_KIT.spin, BAR_KIT.spinLit, SPIN.r, lit)}
								<!-- the marks stay mounted, switched by `visible` (an {#if} swap appends the new one on top) -->
								<Container visible={autoRunning}>
									<Container y={-well * 0.12} visible={stateBet.autoSpinsCounter === Infinity}>
										{@render faceIcon(I.infinity, well * 0.95, 1)}
									</Container>
									<Text
										y={-well * 0.12}
										anchor={0.5}
										visible={stateBet.autoSpinsCounter !== Infinity}
										text={String(stateBet.autoSpinsCounter)}
										style={text(stateBet.autoSpinsCounter > 99 ? well * 0.62 : well * 0.82, lit ? C.onSpinLit : C.onSpin, true)}
									/>
									<Container y={well * 0.62} visible={autoRunSize === '∞'}>
										{@render faceIcon(I.infinity, well * 0.35, 1)}
									</Container>
									<Text
										y={well * 0.62}
										anchor={0.5}
										visible={autoRunSize !== '∞'}
										text={autoRunSize}
										style={text(well * 0.32, C.onSpinSub, true)}
									/>
								</Container>
								<!-- the autoplay panel open: a press starts the run, so Spin shows play -->
								<Container visible={!autoRunning && autoPanel && !stopping}>
									{@render faceIcon(I.play, art.face, 1)}
								</Container>
								<Container rotation={spinAngle} visible={!autoRunning && !(autoPanel && !stopping)}>
									{@render faceIcon(I.spin, art.face, stopping || dis ? 0.5 : 1)}
								</Container>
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
				tint={autoDisabled && !autoRunning ? C.resting : 0xffffff}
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
					<!-- hover / press / the panel open: the lit drawing; a run is ON: the yellow face, as turbo's -->
					{@const lit = !(autoDisabled && !autoRunning) && (hover === 'auto' || pressed === 'auto' || autoPanel)}
					{@const f = discArt(BAR_KIT.round, G.AUTO.r).face}
					<Container visible={!autoRunning}>
						{@render disc(BAR_KIT.round, BAR_KIT.roundLit, G.AUTO.r, lit)}
					</Container>
					<Container visible={autoRunning}>
						{@render disc(BAR_KIT.roundOn, BAR_KIT.roundOnLit, G.AUTO.r, lit)}
					</Container>
					{@render faceIcon(I.auto, f, 1, autoRunning ? C.iconOn : undefined)}
				</Container>
			</Container>
			<Container
				label="bar:turbo"
				x={TURBO.x}
				y={TURBO.y}
				eventMode="static"
				cursor={region.disabledTurbo ? 'default' : 'pointer'}
				tint={region.disabledTurbo ? C.resting : 0xffffff}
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
					<!-- ON: turbo is a yellow face (BAR_KIT.roundOn) with the bolt in ink, super turbo a red one (roundOn2);
					     all stay mounted (an {#if} swap would append the new disc over the bolt) -->
					<Container visible={!stateBet.isTurbo}>
						{@render disc(BAR_KIT.round, BAR_KIT.roundLit, TURBO.r, lit)}
					</Container>
					<Container visible={stateBet.isTurbo && !turbo2}>
						{@render disc(BAR_KIT.roundOn, BAR_KIT.roundOnLit, TURBO.r, lit)}
					</Container>
					<Container visible={turbo2}>
						{@render disc(BAR_KIT.roundOn2, BAR_KIT.roundOn2Lit, TURBO.r, lit)}
					</Container>
					<Container visible={!turbo2}>{@render faceIcon(I.turbo, f, 1, stateBet.isTurbo ? C.iconOn : undefined)}</Container>
					<Container visible={turbo2}>{@render faceIcon(I.turbo2, f, 1)}</Container>
				</Container>
			</Container>

			<!-- ── autoplay rounds panel ── -->
			{#if autoPanel}
				<Container label="bar:autoPanel" x={autoAt.x} y={autoAt.y} scale={POP_AUTO} eventMode="static" alpha={panelFade} onpointerup={(e) => e.stopPropagation()}>
					<!-- the painted card round the panel (BAR_KIT.popPanel): its paper field is opaque -->
					<BarSlice part={BAR_KIT.popPanel} x={-POP_RIM} y={-POP_RIM} width={AUTO_P.w + 2 * POP_RIM} height={AUTO_P.h + 2 * POP_RIM} k={POP_K} />
					<Text x={AUTO_P.w / 2} y={26} anchor={0.5} text={say(i18nDerived.autoSpin())} style={text(28, C.panelText)} />
					<Text x={AUTO_P.w / 2} y={58} anchor={0.5} text={say(stateI18nDerived.translate('NUMBER OF ROUNDS'))} style={text(22, C.panelSub)} />
					{#each AUTO_OPTIONS as o, i (o)}
						{@const cx = 16 + (i % 3) * 156}
						{@const cy = 84 + Math.floor(i / 3) * 66}
						{@const sel = stateUi.autoSpinsText === o}
						{@const hot = hover === `r${o}`}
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
							<!-- painted tiles: rest / under the pointer (lighter) / selected; all mounted, switched by `visible` -->
							<BarSlice part={BAR_KIT.popTile} x={0} y={0} width={148} height={TILE_H} k={TILE_K} visible={!sel && !hot} />
							<BarSlice part={BAR_KIT.popTileHover} x={0} y={0} width={148} height={TILE_H} k={TILE_K} visible={!sel && hot} />
							<BarSlice part={BAR_KIT.popTileSel} x={0} y={0} width={148} height={TILE_H} k={TILE_K} visible={sel} />
							{#if o === '∞'}
								<Container x={74} y={TILE_H / 2}>{@render faceIcon(I.infinity, 28, 1)}</Container>
							{:else}
								<Text x={74} y={TILE_H / 2} anchor={0.5} text={o} style={text(24, sel ? C.tileSelText : hot ? C.tileHoverText : C.tileText, true)} />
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
						<BarSlice part={BAR_KIT.popCta} x={0} y={0} width={148} height={TILE_H} k={CTA_K} visible={hover !== 'rSTART'} />
						<BarSlice part={BAR_KIT.popCtaLit} x={0} y={0} width={148} height={TILE_H} k={CTA_K} visible={hover === 'rSTART'} />
						<Text x={74} y={TILE_H / 2} anchor={0.5} text={say(gameText('start'))} style={text(22, C.ctaText)} />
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
				<Container label="bar:menuPanel" x={menuAt.x} y={menuAt.y} scale={POP_MENU} eventMode="static" alpha={panelFade}>
					<!-- the painted card (BAR_KIT.popPanel): its paper field is opaque (D2 item 5) -->
					<BarSlice part={BAR_KIT.popPanel} x={-POP_RIM} y={-POP_RIM} width={MENU.w + 2 * POP_RIM} height={MENU_H + 2 * POP_RIM} k={POP_K} />
					{#each menuRows as row, i (row.k)}
						{@const hot = hover === row.k}
						<Container
							y={12 + i * MENU.row}
							eventMode="static"
							cursor="pointer"
							onpointerover={over(row.k)}
							onpointerout={out}
							onpointerup={() => openModal(row.k)}
						>
							<!-- each row is a painted tile; under the pointer its lit drawing (never a tinted box) -->
							<BarSlice part={BAR_KIT.popTile} x={0} y={4} width={MENU.w} height={MENU.row - 8} k={(MENU.row - 8) / BAR_KIT.popTile.size[1]} visible={!hot} />
							<BarSlice part={BAR_KIT.popTileHover} x={0} y={4} width={MENU.w} height={MENU.row - 8} k={(MENU.row - 8) / BAR_KIT.popTile.size[1]} visible={hot} />
							<Container x={44} y={MENU.row / 2}>{@render faceIcon(row.icon, 32, 1)}</Container>
							<Text x={86} y={MENU.row / 2} anchor={{ x: 0, y: 0.5 }} text={row.label} style={text(24, hot ? C.tileHoverText : C.tileText)} />
						</Container>
					{/each}
					{#each sliders as sl, j (sl.k)}
						{@const ry = 12 + (3 + j) * MENU.row}
						{@const knobX = SLIDER.x0 + ((SLIDER.x1 - SLIDER.x0) * sl.value) / 100}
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
							<!-- the kit's painted speaker / note, not an emoji (D2 item 5, A5 / A21) -->
							<Container x={44} y={MENU.row / 2}>{@render faceIcon(sl.icon, 30, 1)}</Container>
							<!-- the painted groove, fill and knob (barKit.slider), 18 units tall -->
							<BarSlice part={BAR_KIT.slider.track} x={SLIDER.x0 - 6} y={MENU.row / 2 - 9} width={SLIDER.x1 - SLIDER.x0 + 12} height={18} k={18 / BAR_KIT.slider.track.size[1]} />
							<BarSlice part={BAR_KIT.slider.fill} x={SLIDER.x0 - 6} y={MENU.row / 2 - 9} width={Math.max(18, knobX - SLIDER.x0 + 12)} height={18} k={18 / BAR_KIT.slider.fill.size[1]} />
							<Sprite key={BAR_KIT.slider.knob.key} anchor={0.5} x={knobX} y={MENU.row / 2} width={34} height={34} />
						</Container>
					{/each}
				</Container>
			</Container>
		</MainContainer>
	</Container>
{/if}
