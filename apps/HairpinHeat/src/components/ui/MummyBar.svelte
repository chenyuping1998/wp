<script lang="ts">
	// THE BET BAR. 1206 re-layout (third rejection: "Poor bet UI bar"; Stone 12-06: lay it out like Sumo Monkey's
	// approved bar; brief design/FRONTEND_BRIEF_1206_BAR.md). Every figure stands on its own readout plate —
	// caption over amount, centred, at sizes the brief measured for (mummyBarGeometry.ts header) — and every
	// control says what it is:
	//
	//   landscape  console: menu · BALANCE · WIN · − BET + · Spin · Auto Spin · Turbo
	//   portrait   menu · WIN / auto · − · Spin · + · turbo / BALANCE · BET
	// BUY BONUS stands in the scene since 12-29: beside the board, or right of the driver (buySignBox).
	//
	// WIN is always there ($0.00 between wins; the figure turns racing red while a win shows, its plate lights).
	// − and + are round buttons either side of BET (the stake ladder's rules: dead at either end, in a round, in
	// the free games); BET itself still opens the stake list (InlineBetMenu). In the free games the buy button
	// goes and BET takes the stake buttons' room, so no button is left standing alone. Art only through the
	// hh* keys of hud_1206/ (assetsBounty.ts) and their numbers in hud_1206/slices.json.
	//
	// Kept from bar v3 (house-rules D2 items 1-11, Dragon Tide 80395e5e → Wild Alchemy → Hairpin Heat): the
	// click-catcher mounted for good (item 1), hover lights a control's own drawing and never greys it (item 3),
	// Spin stays pressable when the balance is short so the player is told why (item 4), the menu's speaker is
	// drawn and its panel opaque (item 5), the group stands on the SCREEN's floor (item 6), portrait pop-ups 1.6x
	// (item 7), ∞ drawn (item 8), a replay keeps this bar with its six rows (item 11); the group is FITTED into
	// what the housing and the side figure leave free (mummyBarGeometry.barGroup keep-out zones); the shared
	// Auto Spin panel (Shift+A) opens this bar's own rounds panel; every word in the player's language (Arabic
	// as one RTL run); pop-out S (tiny) grows the readouts and moves the replay rows beside the housing.
	import { Tween } from 'svelte/motion';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Graphics, Rectangle, Sprite, Text, REM, getContextApp } from 'pixi-svelte';
	import HudSlice from './HudSlice.svelte';
	import {
		CanvasTextMetrics,
		TextStyle,
		fontStringFromTextStyle,
		type Texture,
		type Graphics as PixiGraphics,
		type FederatedPointerEvent,
	} from 'pixi.js';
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
	import { BUY_ICON, type BuyIconFill } from '../../game/buyIcon';
	import { barFootprint } from '../../game/barFootprint.svelte';
	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import { inlineBetLayout } from '../../game/inlineBetLayout';
	import { castTopStd, housingRect, landscapeLogoBox } from '../../game/cornerLogo';
	import { canvasLine, gameText } from '../../game/i18nText';
	import { twoLines } from '../../game/twoLines';
	import { BONE, GOLD, GOLD_LIGHT, INK, PARCHMENT, VERMILION, WINE, LEATHER, WARM_GREY } from '../../game/palette';
	import { HOLDER_ART, meterGeom, socketFill, SOCKET_INDICES } from '../../game/meterArt';
	import {
		AUTO_ROUNDS,
		consoleK,
		plateK,
		barGroup,
		barBoost,
		buySignBox,
		fieldOf,
		isTinyLandscape,
		TINY_TEXT,
		type BarKeepOut,
		type BarMode,
		type Disc,
		type HudSlices,
		type Rect,
		type SliceEntry,
	} from './mummyBarGeometry';

	// `slices`: the hud_1206 kit's measurements (game/hudSlices.svelte.ts); MummyBarGate mounts the bar once they are in
	const props: LayoutUiProps & { slices: HudSlices } = $props();
	const HUD_SLICES = $derived(props.slices);
	const CONSOLE_K = $derived(consoleK(HUD_SLICES));
	const PLATE_K = $derived(plateK(HUD_SLICES));
	const context = getContext();
	const pixiApp = getContextApp();

	// ── palette (game/palette.ts) ─────────────────────────────────────────────
	// The 12-06 plates, button faces, pop-up field and option tiles are CREAM, so the words on them are ink and
	// racing blue (the bar v3 gold captions / cream figures were for a dark console). Spin's face is red: cream marks.
	const CAPTION = WINE; // BALANCE / WIN / BET captions and the replay rows' captions
	const VALUE = INK; // figures
	const WIN_LIVE = VERMILION; // the WIN figure while a win shows (the racing-red the numbers on the multiplier plates wear)
	const SPIN_MARK = BONE; // the arrows / autoplay count on Spin's red face
	const SPIN_MARK_LIT = 0xfff6dc;
	const SUB = WINE; // pop-up subtitles
	const SEL_TEXT = BONE; // words on a selected (racing-red) option tile
	const MUTED = WARM_GREY; // a control that cannot act right now, warm not grey
	const TRACK = WINE;
	const FONT = BAR_LABEL_FONT; // Saira — the game's face (fonts.ts); variable 300..700
	const BOLD = '700';
	const SEMI = '600';

	// ── state that decides what is drawn ──────────────────────────────────────
	const idle = $derived(context.stateXstateDerived.isIdle());
	const autoRunning = $derived(stateBetDerived.hasAutoBetCounter());
	// A replay the game has not taken over still shows THIS bar with every betting
	// control gone (uiTheme.customLayoutOwnsReplay). Hairpin Heat takes its replays over
	// (ResumeBet.svelte sets stateReplay.enabled); bareReplay stays as Dragon's guard.
	const bareReplay = $derived(!stateReplay.enabled && stateUi.config.mode === 'replay');
	const replay = $derived(stateReplay.enabled || bareReplay);
	const hideBuy = $derived(uiTheme.buyBonusHideInFreeSpins && stateUi.freeSpinCounterShow);
	const cannotAfford = $derived(!stateBetDerived.isBetCostAvailable());
	const explains = $derived(stateConfig.explainInsufficientBalance);
	// Engine [174] (and Stake's Deadwood review 2026-10-04): once the replay card is dismissed the player must
	// still see the mode, the multiplier and the real cost. ReplayIntro.svelte publishes the rows in
	// stateReplay.summary; they take the readouts' place.
	const replaySummary = $derived(replay ? stateReplay.summary : []);
	const hasSummary = $derived(replaySummary.length > 0);
	const mode: BarMode = $derived(hasSummary ? 'replay' : stateUi.freeSpinCounterShow || replay ? 'fg' : 'base');

	// ── where the group stands ─────────────────────────────────────────────────
	// The board keeps its size (it is sized off uiTheme.barHeight in game/stateGame.svelte.ts), so the bar gives
	// way to it: no piece may reach into the housing's ink, and — while the side figure stands in its band —
	// none may reach above the figure's soles there.
	//
	// The soles: the figure stands on std.height − uiTheme.barHeight − CAST_DIAL_RISE, and the boots and contact
	// shadow reach CAST_SOLE below that line. Mirrors the side figure's placement — change both together.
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
			const soles = toY(box.height - uiTheme.barHeight * barBoost(canvas, box.width, HUD_SLICES) - CAST_DIAL_RISE + CAST_SOLE);
			zones.push({ x0: housing.right, x1: canvas.width, floor: soles + gap });
		}
		return zones;
	});
	const group = $derived(barGroup(canvas, box, keepOut, mode, HUD_SLICES));
	const portrait = $derived(group.portrait);
	// the layout's plates, re-shared when a long amount needs it (plateFit, Engine [219])
	const G = $derived.by(() => plateFit.G);
	const s = $derived(group.s);
	const gx = $derived(group.gx);
	const gy = $derived(group.gy);
	// what the width alone would have allowed: the pop-ups are drawn back up by
	// what the keep-out fit took off, so a fitted bar does not shrink its menus
	const sWide = $derived(Math.min(1, (box.width - 32) / G.W));
	const PANEL = $derived(G.PANEL);
	const MID = $derived(G.MID);
	const SPIN = $derived(G.SPIN);
	// a replay's turbo stands beside the replay roundel (landscape: where Auto Spin was)
	const TURBO = $derived(replay && !portrait ? G.AUTO : G.TURBO);
	/** where the menu panel / autoplay panel rise from: the console's top, or (portrait) the bar's top */
	const riseY = $derived(PANEL ? PANEL.y : G.TOP);
	// touch targets reach a little past the drawn disc, never into the next one's
	const hitR = (d: Disc) => d.r + (portrait ? 7 : 4);

	// ── the BUY BONUS sign's place (12-29): beside the board, not in the bar (mummyBarGeometry buySignBox) ──
	/** group units -> canvas px */
	const toPx = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
	const toPy = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
	const signPx = $derived.by((): Rect => {
		const logo = portrait ? null : landscapeLogoBox(context);
		// the layout's own plates (group.G), never the ones a long amount re-shares (G = plateFit.G): the sign never moves in
		// play, and plateFit itself reads BUY, so anything of G here would be a loop
		const W = group.G.WIN;
		return buySignBox(
			{
				portrait,
				canvas,
				housing: housingRect(context),
				logoBottom: Math.max(REM * 2, logo ? logo.y + logo.height / 2 : 0),
				barTop: toPy(group.G.PANEL?.y ?? 0),
				win: { right: toPx(W.x + W.w), top: toPy(W.y), bottom: toPy(W.y + W.h) },
				barRight: toPx(group.G.W),
			},
			HUD_SLICES,
		);
	});
	// drawn inside the bar's group (it fades with the bar), so back into group units
	const BUY = $derived.by((): Rect => {
		const u = s * box.scale;
		return {
			x: ((signPx.x - canvas.width / 2) / box.scale + box.width / 2 - gx) / s,
			y: ((signPx.y - canvas.height / 2) / box.scale + box.height / 2 - gy) / s,
			w: signPx.w / u,
			h: signPx.h / u,
		};
	});

	const showBuy = $derived(mode === 'base' && !hideBuy);
	const showSteppers = $derived(mode === 'base');
	const showPlates = $derived(mode !== 'replay');

	// Tell whoever needs it where the bar stands (game/barFootprint.svelte.ts), canvas px.
	$effect(() => {
		const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
		const px = (x: number) => canvas.width / 2 + (gx + x * s - box.width / 2) * box.scale;
		const right = housingRect(context).right;
		const discs = [SPIN, G.MENU, TURBO, ...(replay ? [] : [G.AUTO]), ...(showSteppers ? [G.MINUS, G.PLUS] : [])];
		const rects: Rect[] = [...(PANEL ? [PANEL] : []), ...(showPlates ? [G.BAL, G.WIN, G.BET] : [G.SUM])];
		const boxes = [
			...discs.map((d) => ({ x0: d.x - d.r, x1: d.x + d.r, top: d.y - d.r })),
			...rects.map((r) => ({ x0: r.x, x1: r.x + r.w, top: r.y })),
		];
		const beside = boxes.filter((b) => px(b.x1) > right);
		barFootprint.scale = s;
		barFootprint.consoleTop = py(PANEL ? PANEL.y : Math.min(G.BAL.y, G.BET.y));
		barFootprint.sideTop = beside.length ? Math.min(...beside.map((b) => py(b.top))) : canvas.height;
		barFootprint.right = Math.max(...boxes.map((b) => px(b.x1)));
		// the bar's left end: hudLayout puts the free-game counter left of it
		barFootprint.left = PANEL ? px(PANEL.x) : Math.min(...boxes.map((b) => px(b.x0)));
		// portrait: the driver keeps clear of the sign beside him (Cast.svelte)
		barFootprint.signLeft = portrait && showBuy ? signPx.x : 0;
		// the bar's highest point (landscape: console or Spin; portrait: WIN and the menu button, the side figure
		// stands on it)
		barFootprint.top = PANEL ? Math.min(py(PANEL.y), py(SPIN.y - SPIN.r)) : Math.min(...boxes.map((b) => py(b.top)));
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
	const text = (size: number, fill: number, weight: string = BOLD) => ({
		fontFamily: FONT,
		fontWeight: weight as '700',
		fontSize: size,
		fill,
	});
	// the readouts on a pop-out S window grow, as far as their plates let them
	const tiny = $derived(!portrait && isTinyLandscape(canvas));
	const TX = $derived(tiny ? TINY_TEXT : 1);
	const rtext = (size: number, fill: number) => text(Math.round(size * TX), fill);

	// ── ink metrics: the plates centre their words' INK, not pixi's line boxes ──
	// Measured with the face's own metrics (canvas measureText: actual ascent / descent / width) and pixi's
	// font ascent (where pixi puts the baseline in a Text), so a caption and its figure sit as one block in the
	// middle of the plate's field whatever the language (an Arabic caption has a descender, capitals do not).
	let fontsTick = $state(0);
	$effect(() => {
		if (typeof document !== 'undefined') void document.fonts?.ready.then(() => fontsTick++);
	});
	const measureCtx = typeof document !== 'undefined' ? document.createElement('canvas').getContext('2d') : null;
	type Ink = { w: number; asc: number; desc: number; fontAsc: number };
	const inkOf = (str: string, size: number): Ink => {
		void fontsTick;
		const font = fontStringFromTextStyle(new TextStyle(text(size, 0)));
		const fontAsc = CanvasTextMetrics.measureFont(font).ascent;
		if (!measureCtx) return { w: str.length * size * 0.55, asc: size * 0.7, desc: 0, fontAsc };
		measureCtx.font = font;
		const m = measureCtx.measureText(str);
		return { w: m.width, asc: m.actualBoundingBoxAscent, desc: Math.max(0, m.actualBoundingBoxDescent), fontAsc };
	};
	/**
	 * Every figure is centred on its DIGITS' ink (cap top of the caption to the figures' baseline): that is the
	 * block the eye reads and what ui_center_audit's plate scan measures through the digits. A comma's tail and
	 * the '$' overshoot hang into the field's margin, so the block does not move when a count-up gains a comma.
	 */
	const REF_AMOUNT = '0';
	type PlateText = { cx: number; capBase: number; amtBase: number; cs: number; as: number; capTop: number; amtTop: number };
	/**
	 * A caption over a figure, inside a plate's text field `f`: both as large as `capSize` / `amtSize` allow,
	 * each shrunk on its own to the field's width (a long figure never runs onto the frame: Engine [219]), the
	 * pair shrunk together to the field's height, the ink block centred in the field.
	 */
	const plateText = (f: Rect, cap: string, amt: string, capSize: number, amtSize: number, maxAs = 1): PlateText => {
		const c = inkOf(cap, capSize);
		const a = inkOf(amt, amtSize);
		const ref = inkOf(REF_AMOUNT, amtSize);
		const gap = amtSize * 0.14;
		// the caption, the gap and the figures' height must fit; a comma's tail may use the field's bottom margin
		// (on pop-out S, where TINY_TEXT pushes the type up to the plate's limit, never the whole field: the
		// block keeps a margin above and below; elsewhere the sizes leave that margin by themselves)
		const v = Math.min(1, (f.h * (tiny ? 0.9 : 1)) / Math.max(1, c.asc + c.desc + gap + ref.asc));
		// a little air either side, so a long figure never runs into the plate's frame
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

	// ── textures (sizes read from the loaded art: a re-cut PNG keeps its proportions) ──
	const tex = (key: string) => {
		const t = pixiApp.stateApp.loadedAssets?.[key] as Texture | undefined;
		return t && t.width > 1 ? { w: t.width, h: t.height } : { w: 1, h: 1 };
	};
	/** a disc drawing (round button, Spin) `d` across: its width and height, and its lit twin at the same texel scale */
	const discArt = (key: string, litKey: string, d: number) => {
		const n = tex(key);
		const l = tex(litKey);
		const k = d / n.w;
		return { w: d, h: n.h * k, lw: l.w * k, lh: l.h * k };
	};
	const roundArt = (r: number) => discArt('hhRoundBtn', 'hhRoundBtnLit', r * 2);
	/** the empty face's radius, where the icon goes */
	const roundFace = (r: number) => r * HUD_SLICES.round_btn.face;
	const spinFace = $derived(SPIN.r * HUD_SLICES.spin_btn.face);
	const spinArt = $derived(discArt('hhSpinBtn', 'hhSpinBtnLit', SPIN.r * 2));
	/** the drawn icons (hud/icon_*.png, 256 canvas, ~82 % filled) across this much of the face */
	const ICON_OF_FACE = 1.56;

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
	// up to four decimals for a win (WIN_MAX_FRACTION_DIGITS), decided once from the win's final amount
	const winText = $derived(bookEventAmountToCountUpString(winTween.current, stateBet.winBookEventAmount));
	const showWin = $derived(stateBet.winBookEventAmount > 0);
	const betText = $derived(numberToCurrencyString(stateBetDerived.betCost()));
	const CAP = $derived((portrait ? 37 : 31) * TX);
	const AMT = $derived((portrait ? 60 : 50) * TX);
	const plateField = (r: Rect): Rect => fieldOf({ x: 0, y: 0, w: r.w, h: r.h }, HUD_SLICES.readout_plate, PLATE_K);

	// ── long amounts (Engine [219]: MX$399,400,000.00 balances, MX$1,000,000.00 bets) ──
	// The three figures shrink TOGETHER, never one alone: when a figure does not fit its plate at full size,
	// the plates' combined width is shared out by what each figure needs (landscape: BALANCE, WIN, BET; portrait:
	// BALANCE and BET share their row, WIN widens over its own row: 12-29 never onto the BUY BONUS sign where that
	// stands beside it, the menu button slides left out of its way), and if even that is not enough all
	// three are drawn at one scale (`k`). The − button slides with BET; the + button and Spin never move. WIN is
	// sized for the win's FINAL figure, so a count-up does not re-share the plates on every frame. Ordinary
	// amounts fit the layout's own plates and change nothing.
	const winFinalText = $derived(bookEventAmountToCountUpString(stateBet.winBookEventAmount, stateBet.winBookEventAmount));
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
		const e = HUD_SLICES.readout_plate;
		// a plate's width beyond its figure: the frame either side of the field, and plateText's air (0.2 x AMT)
		const fixed = ((e.field?.l ?? e.l) + (e.field?.r ?? e.r)) * PLATE_K + AMT * 0.2;
		const nat = (str: string) => inkOf(str, AMT).w;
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
		const { MENU, WIN } = G0;
		const AIR = 12;
		const leftEnd = MENU.r * 2 + AIR;
		const rightEnd = showBuy && BUY.y + BUY.h > WIN.y ? Math.max(WIN.x + WIN.w, BUY.x - AIR) : G0.W;
		const winW = Math.min(rightEnd - leftEnd, Math.max(WIN.w, fixed + wW));
		const winX = Math.max(leftEnd, Math.min(G0.W / 2 - winW / 2, rightEnd - winW));
		const kW = Math.min(1, (winW - fixed) / Math.max(1, wW));
		if (row.same && winW === G0.WIN.w) return { G: G0, k: 1 };
		const gap = G0.BET.x - (G0.BAL.x + G0.BAL.w);
		const [b, t] = row.w;
		return {
			G: {
				...G0,
				BAL: { ...G0.BAL, w: b },
				BET: { ...G0.BET, x: G0.BAL.x + b + gap, w: t },
				WIN: { ...WIN, x: winX, w: winW },
				MENU: { ...MENU, x: Math.min(MENU.x, winX - AIR - MENU.r) },
			},
			k: Math.min(row.k, kW),
		};
	});
	const balText = $derived(plateText(plateField(G.BAL), say(i18nDerived.balance()), replay ? '—' : balanceText, CAP, AMT, plateFit.k));
	const winPlateText = $derived(plateText(plateField(G.WIN), say(i18nDerived.win()), winText, CAP, AMT, plateFit.k));
	const betPlateText = $derived(plateText(plateField(G.BET), say(i18nDerived.betAmount()), betText, CAP, AMT, plateFit.k));

	// ── replay: the card's six rows stay on the bar ──────────────────────────
	// Pop-out S puts every row but the mode on side panels (sideSummary, below), so the plate keeps only the
	// mode, drawn large.
	const consoleRows = $derived.by(() => (sideSummary ? replaySummary.slice(0, 1) : replaySummary));
	const sumField = $derived(fieldOf(G.SUM, HUD_SLICES.readout_plate, PLATE_K));
	const sumCols = $derived.by(() =>
		portrait ? 3 : Math.max(1, Math.min(consoleRows.length, Math.floor(sumField.w / 140))),
	);
	const sumRows = $derived(Math.max(1, Math.ceil(consoleRows.length / sumCols)));
	const sumCellW = $derived(sumField.w / sumCols);
	const SUM_CAP = $derived.by(() => (sideSummary ? 30 : sumRows === 1 ? 22 : 24));
	const SUM_VAL = $derived.by(() => (sideSummary ? 42 : sumRows === 1 ? 32 : 34));
	// one caption size for the whole plate: the one the longest caption needs
	const sumCaptionScale = $derived(
		Math.min(1, ...consoleRows.map((row) => (sumCellW - 16) / Math.max(1, inkOf(say(row.label), Math.round(SUM_CAP * TX)).w))),
	);
	const sumValueScale = (value: string) => Math.min(1, (sumCellW - 16) / Math.max(1, inkOf(value, Math.round(SUM_VAL * TX)).w));
	const sumCell = (i: number) => {
		const col = i % sumCols;
		const row = Math.floor(i / sumCols);
		const mid = sumField.y + sumField.h / 2;
		const pitch = sumField.h / sumRows;
		const cy = sumRows === 1 ? mid : mid + (row - (sumRows - 1) / 2) * pitch;
		const x = sumField.x + sumCellW * (col + 0.5);
		if (sideSummary) return { x, captionY: cy - 24, valueY: cy + 18 };
		return { x, captionY: sumRows === 1 ? cy - 20 : cy - 19, valueY: sumRows === 1 ? cy + 15 : cy + 15 };
	};

	// ── stake − / + (ButtonIncrease / ButtonDecrease's rules) ──────────────────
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
		{ dir: -1 as const, d: G.MINUS, dis: downDisabled, rep: downRepeat, k: 'minus', icon: 'bbIconDecrease' },
		{ dir: 1 as const, d: G.PLUS, dis: upDisabled, rep: upRepeat, k: 'plus', icon: 'bbIconIncrease' },
	]);

	// While the feature-buy menu is open the bar fades out over ~0.12 s (the menu carries its own stake
	// stepper, ui/BetStepper.svelte).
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

	// ── buy button (ButtonBuyBonus's rules; this game has no 'activate' mode) ──
	// what the region switches off (authenticate's jurisdiction block): the control stays, dimmed, and does nothing
	const region = $derived(stateConfig.jurisdiction);
	const buyDisabled = $derived(!idle || region.disabledBuyFeature);
	const pressBuy = () => {
		if (buyDisabled) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateModal.modal = { name: 'buyBonus' };
	};
	const buyLit = $derived(!buyDisabled && (hover === 'buy' || pressed === 'buy'));
	// the drawing fitted into BUY at its own proportion; the lit twin at the same texel scale
	const buyArt = $derived.by(() => {
		const n = tex('hhBuyBtn');
		const l = tex('hhBuyBtnLit');
		const k = Math.min(BUY.w / n.w, BUY.h / n.h);
		return { w: n.w * k, h: n.h * k, lw: l.w * k, lh: l.h * k };
	});
	// BUY BONUS (PLAY BONUS in social play) on the drawn plaque, ink, as large as the plaque lets it. The 12-07
	// upright sign (slices.json buy_btn.lines 2) takes it on two lines (twoLines: BUY / BONUS); the ink block of
	// the lines is centred in the plaque, each line centred on its own.
	const buyLabel = $derived.by(() => {
		const L = HUD_SLICES.buy_btn.label;
		const band = { x: -buyArt.w / 2 + L.x * buyArt.w, y: -buyArt.h / 2 + L.y * buyArt.h, w: L.w * buyArt.w, h: L.h * buyArt.h };
		const raw = i18nDerived.buyBonus();
		const parts = (HUD_SLICES.buy_btn.lines ?? 1) > 1 ? twoLines(raw) : [raw];
		const size = 40;
		const gap = size * 0.2;
		const ms = parts.map((p) => ({ str: say(p), m: inkOf(say(p), size) }));
		const inkH = ms.reduce((a, { m }) => a + m.asc + m.desc, 0) + gap * (ms.length - 1);
		const inkW = Math.max(1, ...ms.map(({ m }) => m.w));
		const fillH = ms.length > 1 ? 0.78 : 0.66;
		const sc = Math.min((band.h * fillH) / Math.max(1, inkH), (band.w * 0.92) / inkW);
		let y = band.y - (inkH * sc) / 2;
		const lines = ms.map(({ str, m }) => {
			const base = y + m.asc * sc;
			y = base + (m.desc + gap) * sc;
			return { str, base, top: -m.fontAsc };
		});
		return { size, x: band.x, sc, lines, band, str: ms.map((l) => l.str).join(' ') };
	});
	// the placeholder sign had no picture: the chequered flag above the ribbon (drawsIcon); the 12-06 art draws its car
	const buyIcon = $derived.by(() => {
		const top = -buyArt.h / 2 + buyArt.h * 0.14;
		const bottom = buyLabel.band.y - buyLabel.band.h / 2;
		const size = Math.max(1, Math.min((bottom - top) * 0.95, buyArt.w * 0.55));
		return { y: (top + bottom) / 2, size };
	});

	// ── autoplay: an inline rounds panel, started from the spin button ────────
	const AUTO_OPTIONS: AutoSpinsText[] = [...AUTO_ROUNDS].filter(
		(o) => o in AUTO_SPINS_TEXT_OPTION_MAP,
	) as AutoSpinsText[];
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
		if (stateBet.isSpaceHold || region.disabledTurbo) return;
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

	// ── the two pop-ups (autoplay rounds, menu): hud_1206 popup frame + option tiles ──
	// The frame's text field is a cream area inside a racing-blue band, so the words are ink. Its border is drawn
	// at a fixed depth (POP_FIELD_INSET units to the field), whatever size the texture was cut at.
	const POP_FIELD_INSET = 24;
	const popSlice = $derived(HUD_SLICES.popup_frame);
	const POP_K = $derived(POP_FIELD_INSET / Math.max(1, popSlice.field?.l ?? popSlice.l));
	const popIn = $derived({
		l: (popSlice.field?.l ?? popSlice.l) * POP_K,
		r: (popSlice.field?.r ?? popSlice.r) * POP_K,
		t: (popSlice.field?.t ?? popSlice.t) * POP_K,
		b: (popSlice.field?.b ?? popSlice.b) * POP_K,
	});
	// option tiles: the depth that leaves a TILE_FIELD_MIN-unit high field in a TILE_H tile
	const TILE = { w: 148, h: 60, pitchX: 156, pitchY: 66 };
	const TILE_FIELD_MIN = 28;
	const tileK = (e: SliceEntry) => {
		const f = e.field ?? { l: e.l, r: e.r, t: e.t, b: e.b };
		return Math.min(TILE.h / Math.max(1, e.size?.[1] ?? 146), (TILE.h - TILE_FIELD_MIN) / Math.max(1, f.t + f.b));
	};
	const TILE_K = $derived(tileK(HUD_SLICES.option_tile));
	const TILE_SEL_K = $derived(tileK(HUD_SLICES.option_tile_sel));
	/** a tile's text centre: the middle of its field */
	const tileMid = (e: SliceEntry, k: number) => {
		const f = e.field ?? { l: e.l, r: e.r, t: e.t, b: e.b };
		return { x: f.l * k + (TILE.w - (f.l + f.r) * k) / 2, y: f.t * k + (TILE.h - (f.t + f.b) * k) / 2 };
	};
	// autoplay panel content (title, subtitle, 3 x 3 tiles), then the frame round it
	const AUTO_CONTENT = { w: TILE.pitchX * 2 + TILE.w, h: 80 + TILE.pitchY * 2 + TILE.h + 4 };
	const AUTO_PANEL = $derived({ w: AUTO_CONTENT.w + popIn.l + popIn.r, h: AUTO_CONTENT.h + popIn.t + popIn.b });
	const MENU_ROW = 70;
	const MENU_ROWS = 5;
	const MENU_CONTENT = { w: 380, h: MENU_ROW * MENU_ROWS };
	const MENU_PANEL = $derived({ w: MENU_CONTENT.w + popIn.l + popIn.r, h: MENU_CONTENT.h + popIn.t + popIn.b });
	// On a phone held upright the pop-ups would come out ~175 px wide (D2 item 7): there they are drawn 1.6x.
	// In landscape they are drawn back up by whatever the keep-out fit took off the bar.
	const POP = $derived(portrait ? 1.6 : Math.min(1.5, sWide / Math.max(0.01, s)));
	// Pop-out S (400x225): the two pop-ups as large as the screen above the console allows (6 px margins),
	// never smaller than POP. Group units <- canvas px, for those limits:
	const groupX = (cx: number) => ((cx - canvas.width / 2) / box.scale + box.width / 2 - gx) / s;
	const groupY = (cy: number) => ((cy - canvas.height / 2) / box.scale + box.height / 2 - gy) / s;
	const popAuto = $derived(
		tiny ? Math.max(POP, Math.min((riseY - 16 - groupY(6)) / AUTO_PANEL.h, (G.W - groupX(6)) / AUTO_PANEL.w)) : POP,
	);
	const popMenu = $derived(
		tiny
			? Math.max(POP, Math.min((riseY - 16 - groupY(6)) / MENU_PANEL.h, (groupX(canvas.width - 6) - G.MENU_X0) / MENU_PANEL.w))
			: POP,
	);
	const menuTop = $derived(riseY - 16 - MENU_PANEL.h * popMenu);
	const autoAt = $derived(
		portrait
			? { x: G.W / 2 - (AUTO_PANEL.w * popAuto) / 2, y: riseY - 16 - AUTO_PANEL.h * popAuto }
			: { x: G.W - AUTO_PANEL.w * popAuto, y: riseY - 16 - AUTO_PANEL.h * popAuto },
	);
	// A pop-up that would half cover the BUY BONUS sign takes its place: the sign fades out until the pop-up closes
	// (12-29; the sign stands where the menu panel rises in landscape, and beside the autoplay panel in portrait).
	const popRect = $derived(
		stateUi.menuOpen
			? { x: G.MENU_X0, y: menuTop, w: MENU_PANEL.w * popMenu, h: MENU_PANEL.h * popMenu }
			: autoPanel
				? { x: autoAt.x, y: autoAt.y, w: AUTO_PANEL.w * popAuto, h: AUTO_PANEL.h * popAuto }
				: null,
	);
	// the stake list is a DOM panel (ui/InlineBetMenu.svelte): its box as laid out there, canvas px like signPx
	const stakeRect = $derived.by(() => {
		if (stateModal.modal?.name !== 'betAmountMenu') return null;
		const a = inlineBetAnchor.measure?.() ?? { left: canvas.width * 0.5, top: canvas.height - 90, width: 80, height: 60 };
		const b = inlineBetLayout(a, { width: canvas.width, height: canvas.height });
		return { x: b.left, y: b.top, w: b.width, h: b.height };
	});
	type Box = { x: number; y: number; w: number; h: number };
	const overlaps = (a: Box | null, b: Box) => !!a && a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
	const signCovered = $derived(overlaps(popRect, BUY) || overlaps(stakeRect, signPx));
	// While a round plays the sign goes into shade and stays solid: at 0.45 alpha the garage behind a sign this size
	// showed through it on every spin.
	const signShade = new Tween(0, { duration: 140 });
	$effect(() => {
		signShade.set(buyDisabled ? 1 : 0);
	});
	const signTint = $derived(Math.round(255 * (1 - 0.42 * signShade.current)) * 0x010101);
	const signFade = new Tween(1, { duration: 90 });
	$effect(() => {
		signFade.set(signCovered ? 0 : 1);
	});
	// volume sliders: drag along the track, 0..100 (content units)
	let dragging = $state<'sfx' | 'music' | null>(null);
	const SLIDER = { x0: 88, x1: 352 };
	// 12-11 (preflight A21): the track is the EXTRA LAP meter's painted holder (game/meterArt.ts), a lit pip per 10 %;
	// the value runs across its ten sockets (VOL x0..x1), the knob is the round button's painted disc
	const VOL_METER = meterGeom(SLIDER.x0, MENU_ROW / 2 - ((SLIDER.x1 - SLIDER.x0) * HOLDER_ART.h) / HOLDER_ART.w / 2, SLIDER.x1 - SLIDER.x0);
	const VOL = { x0: VOL_METER.pipX(0) - VOL_METER.pipW / 2, x1: VOL_METER.pipX(9) + VOL_METER.pipW / 2 };
	const sliders = $derived([
		{ k: 'sfx' as const, value: stateSound.volumeValueSoundEffect },
		{ k: 'music' as const, value: stateSound.volumeValueMusic },
	]);
	// the HUD's drawn icons (hud/icon_*.png, full colour with ink outlines: they read on the cream field)
	const menuRows = $derived([
		{ k: 'gameRules' as const, label: i18nDerived.info(), icon: 'bbIconInfo' },
		{ k: 'payTable' as const, label: i18nDerived.payTable(), icon: 'bbIconPayTable' },
		{ k: 'settings' as const, label: i18nDerived.settings(), icon: 'bbIconSettings' },
	]);
	const setVolume = (which: 'sfx' | 'music', localX: number) => {
		const v = Math.round(Math.max(0, Math.min(1, (localX - VOL.x0) / (VOL.x1 - VOL.x0))) * 100);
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

	// ── replay on small landscape windows: side panels ────────────────────
	// At 400x225 the six rows in one row came out with 4 px captions and 8-10 px values (self-check 2026-11-17
	// [243]); in a ~30 px console there is no room for a second row without shrinking the board. So wherever
	// the one-row captions would be drawn under 10 px, the plate keeps only the mode and the other rows move
	// beside the housing, on panels like the bar's pop-ups (canvas px):
	//   · both bands free (no side figure, pop-out S): left = what the round cost (base bet, cost multiplier,
	//     total bet cost), right = what it paid (payout multiplier, total win);
	//   · a side figure in the right band (800x450): all five on the left, under the corner logo.
	// Null where neither fits: the one-row plate then stays as it was.
	const SIDE = { margin: 4, minW: 60, maxItem: 54, minItem: 34 };
	// the panels are the pop-up frame drawn thin (SIDE_K); the words stay inside its cream field, 1 px in
	const SIDE_K = $derived(Math.min(0.06, POP_K));
	const sideIn = $derived({
		l: (popSlice.field?.l ?? popSlice.l) * SIDE_K + 1,
		r: (popSlice.field?.r ?? popSlice.r) * SIDE_K + 1,
		t: (popSlice.field?.t ?? popSlice.t) * SIDE_K + 1,
		b: (popSlice.field?.b ?? popSlice.b) * SIDE_K + 1,
	});
	const sideSummary = $derived.by(() => {
		if (portrait || !PANEL || !hasSummary || replaySummary.length < 3) return null;
		const unit = s * box.scale;
		if (!tiny && 22 * unit >= 10) return null;
		const housing = housingRect(context);
		const py = (y: number) => canvas.height / 2 + (gy + y * s - box.height / 2) * box.scale;
		const consoleTop = py(PANEL.y);
		// in a landscape replay the replay roundel and turbo stand on the console's right
		const rightFloor = Math.min(consoleTop, py(SPIN.y - SPIN.r), py(TURBO.y - TURBO.r));
		const left = { x0: SIDE.margin, x1: housing.left - SIDE.margin };
		const right = { x0: housing.right + SIDE.margin, x1: canvas.width - SIDE.margin };
		if (left.x1 - left.x0 < SIDE.minW) return null;
		// under the clock (GameClock: REM * 2 tall) or the corner logo, over the console
		const logo = landscapeLogoBox(context);
		const leftTop = Math.max(REM * 2, logo ? logo.y + logo.height / 2 : 0) + SIDE.margin;
		const rest = replaySummary.slice(1).map((row, k) => ({ ...row, k: k + 1 }));
		// the side figure is drawn only in a band of 130 px or more (Cast.svelte MIN_BAND; its band is a little
		// narrower than this, so this errs towards "a figure stands there")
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
			...bands.map((band) => (band.bottom - band.top - sideIn.t - sideIn.b) / band.rows.length),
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
				const h = item * band.rows.length + sideIn.t + sideIn.b;
				const y0 = Math.min(band.bottom - h, Math.max(band.top, mid - h / 2));
				const cx = band.x0 + sideIn.l + (band.x1 - band.x0 - sideIn.l - sideIn.r) / 2;
				return { x0: band.x0, y0, w: band.x1 - band.x0, h, cx, rows: band.rows };
			}),
		};
	});
	const sideInner = $derived(sideSummary ? Math.min(...sideSummary.cols.map((c) => c.w)) - sideIn.l - sideIn.r : 1);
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

	// ── drawing helpers ────────────────────────────────────────────────────────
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
	// Spin's refresh mark: two anticlockwise crescents; `play` adds the centred triangle shown while the
	// autoplay panel is open (pressing Spin then starts the run).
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
	// ∞, drawn: Saira has no ∞ and a fallback face's sat small and low beside the figures. A lemniscate `w` wide.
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
	// A quaver for the music row, ink like the drawn icons' outlines (no glyph: a font's ♪ would come from
	// whatever face the OS has).
	const drawNote = (g: PixiGraphics, size: number) => {
		g.clear();
		const k = size / 24;
		g.ellipse(-4 * k, 7 * k, 5 * k, 3.8 * k);
		g.fill({ color: INK });
		g.moveTo(0.6 * k, 7 * k);
		g.lineTo(0.6 * k, -10 * k);
		g.quadraticCurveTo(6 * k, -6 * k, 8 * k, -1 * k);
		g.stroke({ width: 2.8 * k, color: INK, cap: 'round', join: 'round' });
	};
	// Replay: one long anticlockwise arrow round a small play triangle.
	const drawReplayIcon = (g: PixiGraphics, r: number, color: number) => {
		g.clear();
		crescent(g, r, Math.PI * 0.3, -Math.PI * 1.2, r * 0.5, color);
		const tr = r * 0.42;
		g.poly([-tr * 0.55, -tr, tr * 0.95, 0, -tr * 0.55, tr]);
		g.fill({ color });
	};
	// The placeholder buy sign's chequered flag (game/buyIcon.ts, 100 units = `size`). Its paths are M/L(/Z)
	// only, so they are read as point lists and drawn scaled — pixi's GraphicsPath.transform() warns
	// "unknown transform action closePath" on Z.
	const pathPoints = (d: string, k: number) => (d.match(/-?\d*\.?\d+/g) ?? []).map((v) => Number(v) * k);
	const drawBuyIcon = (g: PixiGraphics, size: number, fills: Record<BuyIconFill, number>) => {
		g.clear();
		const k = size / 100;
		for (const sh of BUY_ICON) {
			const c = fills[sh.fill];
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
	const BUY_FILLS = { ink: INK, tile: PARCHMENT, accent: GOLD };
	const hitDisc = (g: PixiGraphics, r: number) => {
		g.clear();
		g.circle(0, 0, r);
		g.fill({ color: 0x000000, alpha: 0.001 });
	};
</script>

<!-- a round button's drawing: the normal face, or its lit drawing on hover / press (never a white box) -->
{#snippet roundButton(r: number, lit: boolean, tint: number)}
	{@const art = roundArt(r)}
	<Sprite key="hhRoundBtn" anchor={0.5} width={art.w} height={art.h} visible={!lit} {tint} />
	<Sprite key="hhRoundBtnLit" anchor={0.5} width={art.lw} height={art.lh} visible={lit} />
{/snippet}

<!-- the same button switched ON (turbo, a run of auto spins): its face is turquoise, brighter under a pointer (house-rules D12) -->
{#snippet roundButtonOn(r: number, on: boolean, lit: boolean)}
	{@const art = roundArt(r)}
	<Sprite key="hhRoundBtnOn" anchor={0.5} width={art.w} height={art.h} visible={on && !lit} />
	<Sprite key="hhRoundBtnOnLit" anchor={0.5} width={art.lw} height={art.lh} visible={on && lit} />
{/snippet}

<!-- a drawn icon (hud/icon_*.png) on a round button's face; full colour, so never tinted (disabled = alpha) -->
{#snippet faceIcon(r: number, key: string, alpha: number)}
	{@const size = roundFace(r) * ICON_OF_FACE}
	<Sprite {key} anchor={0.5} width={size} height={size} {alpha} />
{/snippet}

<!-- a caption over a figure on a readout plate (positions from plateText) -->
{#snippet plateWords(L: PlateText, cap: string, amt: string, capFill: number, amtFill: number)}
	<Container x={L.cx} y={L.capBase} scale={L.cs}>
		<Text anchor={{ x: 0.5, y: 0 }} y={L.capTop} text={cap} style={text(CAP, capFill)} />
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
			<!-- ── console (landscape): the 12-06 racing-blue strip, its checker end blocks never stretched ── -->
			<Container label="bar:console" visible={!!PANEL}>
				{#if PANEL}
					<HudSlice key="hhBarConsole" x={PANEL.x} y={PANEL.y} width={PANEL.w} height={PANEL.h} slice={HUD_SLICES.bar_console} k={CONSOLE_K} />
				{/if}
			</Container>

			<!-- ── buy button: the drawn racing car over a plaque with its name; stands beside the board (signPx) ── -->
			<Container
				label="bar:buy"
				x={BUY.x + BUY.w / 2}
				y={BUY.y + BUY.h / 2}
				visible={showBuy && signFade.current > 0.01}
				eventMode={showBuy && !signCovered ? 'static' : 'none'}
				cursor={buyDisabled ? 'default' : 'pointer'}
				alpha={signFade.current}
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
					<Sprite key="hhBuyBtn" anchor={0.5} width={buyArt.w} height={buyArt.h} visible={!buyLit} tint={signTint} />
					<Sprite key="hhBuyBtnLit" anchor={0.5} width={buyArt.lw} height={buyArt.lh} visible={buyLit} />
					<Container visible={HUD_SLICES.buy_btn.drawsIcon} y={buyIcon.y}>
						<Graphics draw={(g: PixiGraphics) => drawBuyIcon(g, buyIcon.size, BUY_FILLS)} />
					</Container>
					{#each buyLabel.lines as line, i (i)}
						<Container x={buyLabel.x} y={line.base} scale={buyLabel.sc}>
							<Text anchor={{ x: 0.5, y: 0 }} y={line.top} text={line.str} style={text(buyLabel.size, INK)} />
						</Container>
					{/each}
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
				<Graphics draw={(g: PixiGraphics) => hitDisc(g, hitR(G.MENU))} />
				<Container scale={pressed === 'menu' ? 0.94 : 1}>
					{@render roundButton(G.MENU.r, hover === 'menu' || pressed === 'menu' || stateUi.menuOpen, 0xffffff)}
					{@render faceIcon(G.MENU.r, stateUi.menuOpen ? 'bbIconMenuExit' : 'bbIconMenu', 1)}
				</Container>
			</Container>

			<!-- ── BALANCE / WIN / BET plates ── -->
			<Container label="bar:balance" x={G.BAL.x} y={G.BAL.y} visible={showPlates}>
				<HudSlice key="hhReadoutPlate" x={0} y={0} width={G.BAL.w} height={G.BAL.h} slice={HUD_SLICES.readout_plate} k={PLATE_K} />
				{@render plateWords(balText, say(i18nDerived.balance()), replay ? '—' : balanceText, CAPTION, VALUE)}
			</Container>
			<!-- WIN is always there; while a win shows its plate lights (the glow behind it, a warm tint) and the figure
			     turns racing red -->
			<Container label="bar:win" x={G.WIN.x} y={G.WIN.y} visible={showPlates}>
				<!-- the warm halo only in landscape: in portrait the side figure stands right on this plate, and a bar effect
				     never reaches the figure (the tinted plate and the red figure carry the win there) -->
				<Sprite key="fxGlow" anchor={0.5} x={G.WIN.w / 2} y={G.WIN.h / 2} width={G.WIN.w * 1.5} height={G.WIN.h * 1.7} tint={0xffc24a} blendMode="add" alpha={showWin && !portrait ? 0.5 : 0} />
				<HudSlice key="hhReadoutPlate" x={0} y={0} width={G.WIN.w} height={G.WIN.h} slice={HUD_SLICES.readout_plate} k={PLATE_K} tint={showWin ? 0xfff1c9 : 0xffffff} />
				{@render plateWords(winPlateText, say(i18nDerived.win()), winText, CAPTION, showWin ? WIN_LIVE : VALUE)}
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
				<!-- hover warms the plate and puts a soft gold light behind it; never a pale block (self-check H3) -->
				<Rectangle width={G.BET.w} height={G.BET.h} alpha={0.001} backgroundColor={0x000000} />
				<Sprite key="fxGlow" anchor={0.5} x={G.BET.w / 2} y={G.BET.h / 2} width={G.BET.w * 1.6} height={G.BET.h * 1.7} tint={0xffc24a} blendMode="add" alpha={betLit ? 0.45 : 0} />
				<HudSlice key="hhReadoutPlate" x={0} y={0} width={G.BET.w} height={G.BET.h} slice={HUD_SLICES.readout_plate} k={PLATE_K} tint={betLit ? 0xffe7a8 : 0xffffff} />
				{@render plateWords(betPlateText, say(i18nDerived.betAmount()), betText, CAPTION, VALUE)}
			</Container>

			<!-- ── replay: mode, base bet, multiplier, real cost, payout, total win, on one plate
			     (mounted for good, switched by `visible`) ── -->
			<Container label="bar:replay-summary" visible={hasSummary}>
				<HudSlice key="hhReadoutPlate" x={G.SUM.x} y={G.SUM.y} width={G.SUM.w} height={G.SUM.h} slice={HUD_SLICES.readout_plate} k={PLATE_K} />
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						const mid = sumField.y + sumField.h / 2;
						for (let c = 1; c < sumCols; c++) {
							const x = sumField.x + sumCellW * c;
							g.moveTo(x, mid - sumField.h * 0.42);
							g.lineTo(x, mid + sumField.h * 0.42);
						}
						for (let r = 1; r < sumRows; r++) {
							const y = sumField.y + (sumField.h / sumRows) * r;
							g.moveTo(sumField.x + 12, y);
							g.lineTo(sumField.x + sumField.w - 12, y);
						}
						g.stroke({ width: 2, color: WINE, alpha: 0.45 });
					}}
				/>
				{#each consoleRows as row, i (i)}
					{@const cell = sumCell(i)}
					<Container x={cell.x} y={cell.captionY} scale={sumCaptionScale}>
						<Text anchor={0.5} text={say(row.label)} style={rtext(SUM_CAP, CAPTION)} />
					</Container>
					<Container x={cell.x} y={cell.valueY} scale={sumValueScale(row.value)}>
						<Text anchor={0.5} text={row.value} style={rtext(SUM_VAL, row.tone === 'win' ? WIN_LIVE : VALUE)} />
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
					<Graphics draw={(g: PixiGraphics) => hitDisc(g, hitR(c.d))} />
					<Container scale={pressed === c.k && !c.dis ? 0.94 : 1}>
						{@render roundButton(c.d.r, !c.dis && (hover === c.k || pressed === c.k), 0xffffff)}
						{@render faceIcon(c.d.r, c.icon, 1)}
					</Container>
				</Container>
			{/each}

			<!-- ── Spin ── -->
			{#if bareReplay}
				<!-- nothing to press: the round plays once from the replay card -->
			{:else if replay}
				<!-- replay again: the same button with a replay mark. The shared ButtonReplay's rules (dead while
				     the round runs; a press re-seeds the round through stateReplay.startRequested, ResumeBet.svelte). -->
				{@const replayDead = stateReplay.running}
				{@const replayLit = (hover === 'replay' || pressed === 'replay') && !replayDead}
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
						<Sprite key="hhSpinBtn" anchor={0.5} width={spinArt.w} height={spinArt.h} visible={!replayLit} />
						<Sprite key="hhSpinBtnLit" anchor={0.5} width={spinArt.lw} height={spinArt.lh} visible={replayLit} />
						<Graphics draw={(g: PixiGraphics) => drawReplayIcon(g, spinFace * 0.52, replayDead ? MUTED : replayLit ? SPIN_MARK_LIT : SPIN_MARK)} />
					</Container>
				</Container>
			{:else}
				<ButtonBetProvider>
					{#snippet children({ key, onpress })}
						{@const stopping = key === 'stop_default' || key === 'stop_disabled'}
						<!-- a player who cannot afford the bet is TOLD SO (D2 item 4,
						     stateConfig.explainInsufficientBalance, [222]): the button stays
						     pressable then and opens the notice, as the shared ButtonBet does -->
						{@const explainsShort = key === 'spin_disabled' && cannotAfford && explains && idle}
						{@const dis = (key === 'spin_disabled' && !explainsShort) || key === 'stop_disabled'}
						{@const press = () => {
							if (stopping && region.disabledSlamstop) return;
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
						<!-- Engine [228]: Space is harmless inside a panel. With the autoplay
						     or menu panel open it only closes the panel; it used to start
						     autoplay (the panel's preselected rounds) or place a bet with the
						     menu still open (self-check 2026-11-12). Pressing Spin with the
						     autoplay panel open still starts it: that is the panel's own
						     confirm, a deliberate click. -->
						<OnHotkey
							hotkey="Space"
							disabled={region.disabledSpacebar || stateModal.modal !== null || stateUi.menuOpen || autoPanel || (cannotAfford && !explains)}
							onpress={press}
						/>
						<OnHotkey
							hotkey="Space"
							disabled={region.disabledSpacebar || stateModal.modal !== null || (!stateUi.menuOpen && !autoPanel)}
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
								<!-- hover / press: the button's own lit drawing (spin_btn_lit), never a white box -->
								<Sprite key="hhSpinBtn" anchor={0.5} width={spinArt.w} height={spinArt.h} visible={!lit} />
								<Sprite key="hhSpinBtnLit" anchor={0.5} width={spinArt.lw} height={spinArt.lh} visible={lit} />
								{#if autoRunning}
									{@const well = spinFace}
									{#if stateBet.autoSpinsCounter === Infinity}
										<Graphics y={-well * 0.12} draw={(g: PixiGraphics) => drawInfinity(g, well * 1.15, lit ? SPIN_MARK_LIT : SPIN_MARK)} />
									{:else}
										<Text
											y={-well * 0.12}
											anchor={0.5}
											text={String(stateBet.autoSpinsCounter)}
											style={text(stateBet.autoSpinsCounter > 99 ? well * 0.58 : well * 0.78, lit ? SPIN_MARK_LIT : SPIN_MARK)}
										/>
									{/if}
									{#if autoRunSize === '∞'}
										<Graphics y={well * 0.6} draw={(g: PixiGraphics) => drawInfinity(g, well * 0.42, GOLD_LIGHT)} />
									{:else}
										<Text y={well * 0.6} anchor={0.5} text={autoRunSize} style={text(well * 0.3, GOLD_LIGHT)} />
									{/if}
								{:else}
									<Container rotation={spinAngle}>
										<Graphics
											draw={(g: PixiGraphics) =>
												drawSpinIcon(
													g,
													spinFace * 0.52,
													stopping || dis ? MUTED : lit ? SPIN_MARK_LIT : SPIN_MARK,
													autoPanel && !stopping,
												)}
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
				<Graphics draw={(g: PixiGraphics) => hitDisc(g, hitR(G.AUTO))} />
				<Container scale={pressed === 'auto' ? 0.94 : 1}>
					<!-- hover / press / the panel open: the lit drawing; a run: the ON face -->
					{@render roundButton(G.AUTO.r, !(autoDisabled && !autoRunning) && (hover === 'auto' || pressed === 'auto' || autoPanel), 0xffffff)}
					{@render roundButtonOn(G.AUTO.r, autoRunning, hover === 'auto' || pressed === 'auto')}
					{@render faceIcon(G.AUTO.r, 'bbIconAutoSpin', 1)}
				</Container>
			</Container>
			<Container
				label="bar:turbo"
				x={TURBO.x}
				y={TURBO.y}
				eventMode="static"
				cursor={region.disabledTurbo ? 'default' : 'pointer'}
				alpha={region.disabledTurbo ? 0.45 : 1}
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
				<Graphics draw={(g: PixiGraphics) => hitDisc(g, hitR(TURBO))} />
				<Container scale={pressed === 'turbo' ? 0.94 : 1}>
					{@render roundButton(TURBO.r, hover === 'turbo' || pressed === 'turbo', 0xffffff)}
					{@render roundButtonOn(TURBO.r, stateBet.isTurbo, hover === 'turbo' || pressed === 'turbo')}
					{@render faceIcon(TURBO.r, 'bbIconTurbo', 1)}
				</Container>
			</Container>

			<!-- ── autoplay rounds panel ── -->
			{#if autoPanel}
				<Container
					label="bar:autoPanel"
					x={autoAt.x}
					y={autoAt.y}
					scale={popAuto}
					eventMode="static"
					alpha={panelFade}
					onpointerup={(e) => e.stopPropagation()}
				>
					<HudSlice key="hhPopupFrame" x={0} y={0} width={AUTO_PANEL.w} height={AUTO_PANEL.h} slice={popSlice} k={POP_K} />
					<Container x={popIn.l} y={popIn.t}>
						<Text x={AUTO_CONTENT.w / 2} y={22} anchor={0.5} text={say(i18nDerived.autoSpin())} style={text(28, INK)} />
						<Text
							x={AUTO_CONTENT.w / 2}
							y={54}
							anchor={0.5}
							text={say(stateI18nDerived.translate('NUMBER OF ROUNDS'))}
							style={text(22, SUB, SEMI)}
						/>
						{#each [...AUTO_OPTIONS, 'START' as const] as o, i (o)}
							{@const isStart = o === 'START'}
							{@const sel = isStart || stateUi.autoSpinsText === o}
							{@const hov = hover === `r${o}`}
							{@const e = sel ? HUD_SLICES.option_tile_sel : HUD_SLICES.option_tile}
							{@const k = sel ? TILE_SEL_K : TILE_K}
							{@const mid = tileMid(e, k)}
							<Container
								x={(i % 3) * TILE.pitchX}
								y={80 + Math.floor(i / 3) * TILE.pitchY}
								eventMode="static"
								cursor="pointer"
								onpointerover={over(`r${o}`)}
								onpointerout={out}
								onpointertap={(ev) => {
									ev.stopPropagation();
									if (isStart) startAuto();
									else pickRounds(o as AutoSpinsText);
								}}
							>
								<Rectangle width={TILE.w} height={TILE.h} alpha={0.001} backgroundColor={0x000000} />
								<!-- selected / START: the racing-red tile, cream words; hover warms a plain tile, brightens a red one -->
								<HudSlice key="hhOptionTile" x={0} y={0} width={TILE.w} height={TILE.h} slice={HUD_SLICES.option_tile} k={TILE_K} visible={!sel} tint={hov ? 0xffe08a : 0xffffff} />
								<HudSlice key="hhOptionTileSel" x={0} y={0} width={TILE.w} height={TILE.h} slice={HUD_SLICES.option_tile_sel} k={TILE_SEL_K} visible={sel} tint={hov ? 0xffd7b0 : 0xffffff} />
								{#if o === '∞'}
									<!-- drawn: Saira has no ∞ (see drawInfinity) -->
									<Graphics x={mid.x} y={mid.y} draw={(g: PixiGraphics) => drawInfinity(g, 34, sel ? SEL_TEXT : INK)} />
								{:else}
									<Text x={mid.x} y={mid.y} anchor={0.5} text={isStart ? say(gameText('start')) : o} style={text(isStart ? 22 : 23, sel ? SEL_TEXT : INK)} />
								{/if}
							</Container>
						{/each}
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
			<HudSlice key="hhPopupFrame" x={col.x0} y={col.y0} width={col.w} height={col.h} slice={popSlice} k={SIDE_K} />
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					// a hairline between the rows, so each caption reads with its own value
					for (let j = 1; j < col.rows.length; j++) {
						const y = col.y0 + sideIn.t + j * sideSummary.item - 1;
						g.moveTo(col.x0 + sideIn.l + 2, y);
						g.lineTo(col.x0 + col.w - sideIn.r - 2, y);
					}
					g.stroke({ width: 1, color: WINE, alpha: 0.45 });
				}}
			/>
			{#each col.rows as row, j (row.k)}
				{@const top = col.y0 + sideIn.t + j * sideSummary.item}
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
					style={text(sideSummary.value, row.tone === 'win' ? WIN_LIVE : VALUE)}
				/>
			{/each}
		{/each}
	</Container>
{/if}

<!-- ── menu panel: rises out of the bar above the menu button ───────────── -->
{#if stateUi.menuOpen}
	<Container zIndex={3}>
		<MainContainer standard>
			<Container x={gx} y={gy} scale={s}>
				<Container label="bar:menuPanel" x={G.MENU_X0} y={menuTop} scale={popMenu} eventMode="static" alpha={panelFade}>
					<!-- opaque (D2 item 5): the frame's cream field hides the board -->
					<HudSlice key="hhPopupFrame" x={0} y={0} width={MENU_PANEL.w} height={MENU_PANEL.h} slice={popSlice} k={POP_K} />
					<Container x={popIn.l} y={popIn.t}>
						{#each menuRows as row, i (row.k)}
							<Container
								y={i * MENU_ROW}
								eventMode="static"
								cursor="pointer"
								onpointerover={over(row.k)}
								onpointerout={out}
								onpointerup={() => openModal(row.k)}
							>
								<Rectangle width={MENU_CONTENT.w} height={MENU_ROW} alpha={hover === row.k ? 0.22 : 0.001} backgroundColor={GOLD} />
								<Sprite key={row.icon} anchor={0.5} x={34} y={MENU_ROW / 2} width={52} height={52} />
								<Text
									x={74}
									y={MENU_ROW / 2}
									anchor={{ x: 0, y: 0.5 }}
									text={say(row.label)}
									style={text(tiny ? 29 : 25, hover === row.k ? WINE : INK)}
								/>
							</Container>
						{/each}
						{#each sliders as sl, j (sl.k)}
							{@const ry = (3 + j) * MENU_ROW}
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
								<Rectangle width={MENU_CONTENT.w} height={MENU_ROW} alpha={0.001} backgroundColor={0x000000} />
								{#if sl.k === 'sfx'}
									<!-- the HUD's own drawn speaker, not the 🔊 emoji (D2 item 5) -->
									<Sprite key="bbIconSoundOn" anchor={0.5} x={34} y={MENU_ROW / 2} width={48} height={48} />
								{:else}
									<Container x={34} y={MENU_ROW / 2}>
										<Graphics draw={(g: PixiGraphics) => drawNote(g, 32)} />
									</Container>
								{/if}
								<Sprite key="bbMeterHolder" x={SLIDER.x0} y={MENU_ROW / 2 - VOL_METER.h / 2} width={SLIDER.x1 - SLIDER.x0} height={VOL_METER.h} />
								{#each SOCKET_INDICES as i (i)}
									<Sprite
										key="bbMeterPipLit"
										anchor={0.5}
										x={VOL_METER.pipX(i)}
										y={VOL_METER.pipY}
										width={VOL_METER.pipW}
										height={VOL_METER.pipH}
										alpha={socketFill(i, sl.value)}
									/>
								{/each}
								<Sprite key="hhRoundBtn" anchor={0.5} x={VOL.x0 + ((VOL.x1 - VOL.x0) * sl.value) / 100} y={MENU_ROW / 2} width={34} height={(34 * 727) / 709} />
							</Container>
						{/each}
					</Container>
				</Container>
			</Container>
		</MainContainer>
	</Container>
{/if}
