<script lang="ts">
	// THE BET BAR, v3: the connected console (collaborator yuping's "第三版",
	// Mummy Mayhem's MummyBar, origin/main f1f4992a), as Hypno Monkey runs it
	// (wp-hypno 71566881) — the buy tile, then one console holding the menu,
	// BALANCE and WIN (always shown since 12-07, house-rules D10), the BET box over its level
	// track, the ▲/▼ steppers, Spin, and Auto Spin over Turbo. Geometry in
	// (12-09, Stone 「照相撲猴重排」: now Sumo Monkey's arrangement — one console under the board, BALANCE / WIN /
	// the message line / BET each on its own labelled plate, − BET +; on a wide screen the buy tile hangs beside the
	// board as a sign, ./BuySign.svelte.)
	// ./mummyBarGeometry.ts, shared with game/stageLayout.ts so the board and the
	// cast stand clear of exactly what is drawn here.
	//
	// Pickle Panic (2026-11-10, Stone 「也拿來套用在酸黃瓜上」): the layout and
	// behaviour are v3's; the dress is this game's own, the one its old bar wore
	// (game/uiTheme.ts 'print' skin) — a paper console with an ink edge, a
	// dotted inner rule and a hard ink offset like every printed card here; the
	// mustard ring buttons with the green relish icons; the red-capped alarm
	// button for Spin; the Pickle Jar on a mustard buy tile; Bungee captions and
	// Anton figures. Hover lights a control in the game's own red or mustard,
	// never grey (house rule 2026-10-01).
	//
	// Carried over from Hypno's fixes to the template: the click-catcher is
	// mounted for good (an {#if} one is added above the bar by pixi-svelte and
	// swallows Spin and the autoplay panel), Spin stays pressable when the
	// balance is short so the player is told why, the menu's speaker is drawn
	// (no emoji) and its panel is opaque, and the bar stands on the SCREEN's
	// bottom. This workspace's shared state has one turbo tier, so Turbo is on /
	// off, as the old bar's was. The buy menu keeps its own stake control in its
	// header, so the console stays up under it (Mummy fades it out for a pill).
	//
	// The behaviour pieces are the shared package's (ButtonBetProvider decides
	// spin / stop, ButtonReplay drives replays, the stake-change cooldown) — only
	// the FACE is ours. Deep imports: this workspace's components-ui-pixi has no
	// customLayout hook, so the game mounts this bar itself (ui/PickleUI.svelte).
	import { Tween } from 'svelte/motion';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Graphics, Rectangle, Text, Sprite, getContextApp } from 'pixi-svelte';
	import NineSlice from './NineSlice.svelte';
	// 12-06 hand-drawn plates (diag vs Sumo: the whole bar was code-drawn paper roundRects). Texture px → bar units:
	// the enamel plate's olive frame is ~34 px and its bolts + inner corner sit inside 64 px, the bet box's ~24 / 64.
	const PLATE_SLICE = 64;
	const BAR_K = 0.5;
	const POPUP_K = 0.42;
	import { CanvasTextMetrics, TextStyle } from 'pixi.js';
	import type { Graphics as PixiGraphics, FederatedPointerEvent } from 'pixi.js';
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
	import { i18nDerived, uiTheme } from 'components-ui-pixi';
	import ButtonBetProvider from 'components-ui-pixi/src/components/ButtonBetProvider.svelte';
	import ButtonReplay from 'components-ui-pixi/src/components/ButtonReplay.svelte';
	import { createBetRepeat, markBetChanged } from 'components-ui-pixi/src/platformUx.svelte';
	import type { Snippet } from 'svelte';

	import { getContext } from '../../game/context';
	import { everyFrame } from '../../game/frameLoop';
	import { GAME_FONT, NUMBER_FONT } from '../../game/fonts';
	import { gameText } from '../../game/i18nText';
	import { winRoll } from '../../game/winRoll.svelte';
	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import { barGroup } from './mummyBarGeometry';

	const props: { gameName: Snippet; logo: Snippet; onroundspanel?: (open: boolean) => void } = $props();
	const context = getContext();
	const pixiApp = getContextApp();

	// ── palette: the game's print inks (game/uiTheme.ts 'print', the cards) ────
	const PAPER = 0xf5e6be;
	const PAPER_DEEP = 0xe8d4a2;
	const INK = 0x171c1a;
	const INK_SOFT = 0x4a4846;
	const RED = 0xc45240;
	const MUSTARD = 0xf0b838;
	const RELISH = 0x6f9f32;
	const RELISH_DARK = 0x3a6a28;
	// 12-29 (preflight A37, Static v33 "Poor bet UI bar"): a control that cannot be used darkens, solid. At half alpha the
	// kitchen and the console showed through it.
	const RESTING = 0x8f8a80;

	// ── geometry ── tables and placement in ./mummyBarGeometry.ts (WIDE /
	// PORTRAIT, barGroup), shared with game/stageLayout.ts
	const box = $derived(context.stateLayoutDerived.mainLayoutStandard());
	const group = $derived(barGroup(context.stateLayoutDerived.canvasSizes(), box));
	const portrait = $derived(group.portrait);
	const G = $derived(group.G);
	const s = $derived(group.s);
	const gx = $derived(group.gx);
	const gy = $derived(group.gy);

	const BUY = $derived(G.BUY);
	const PANEL = $derived(G.PANEL);
	const MID = $derived(G.MID);
	const MENU_X = $derived(G.MENU_X);
	const CELL_Y = $derived(G.CELL_Y);
	const CELL_H = $derived(G.CELL_H);
	const BETBOX = $derived({ x: G.BET.x, y: G.CELL_Y, w: G.BET.w, h: G.CELL_H });
	// the cream enamel plate (ppBarPlate) per readout, the slate (ppBetBox) for the console behind them
	const CELL_K = 0.42;
	const CELL_PAD = 30;
	// per-text fit: each caption / figure shrinks only as far as its own plate needs (German / Russian captions);
	// the measured width is divided by the scale already applied (pixi's text.width carries the Text's scale)
	const widths: Record<string, number> = $state({});
	const applied: Record<string, number> = {};
	const fit = (k: string, w: number) => (applied[k] = Math.min(1, (w - CELL_PAD) / Math.max(1, widths[k] ?? 1)));
	const measure = (k: string) => ({ width }: { width: number }) => (widths[k] = width / (applied[k] || 1));
	const SPIN = $derived(G.SPIN);
	const SMALL_R = $derived(G.SMALL_R);
	// touch targets reach past the drawn disc: ~44 CSS px on a phone either way
	const HIT_R = $derived(SMALL_R + 18);
	// ...but on the wide bar Auto Spin and Turbo stand 82 apart, so two whole discs overlapped and the later-added
	// Turbo took the bottom of Auto's ring (self-check 12-07 [193], found on Starboard Sweetheart's bar): when two
	// discs would meet, each is cut flat halfway to the other. Upright they stand 152 apart and stay whole.
	const hitDisc = (g: PixiGraphics, r: number, c: { l?: number; r?: number; t?: number; b?: number }) => {
		const pts: number[] = [];
		for (let i = 0; i < 48; i++) {
			const a = (i / 48) * Math.PI * 2;
			pts.push(Math.max(-(c.l ?? r), Math.min(c.r ?? r, Math.cos(a) * r)), Math.max(-(c.t ?? r), Math.min(c.b ?? r, Math.sin(a) * r)));
		}
		g.poly(pts).fill({ color: 0x000000, alpha: 0.001 });
	};
	const pairCut = $derived.by(() => {
		const dx = G.TURBO.x - G.AUTO.x;
		const dy = G.TURBO.y - G.AUTO.y;
		const half = Math.hypot(dx, dy) / 2;
		if (half >= HIT_R) return { auto: {}, turbo: {} };
		return Math.abs(dy) >= Math.abs(dx)
			? { auto: dy > 0 ? { b: half } : { t: half }, turbo: dy > 0 ? { t: half } : { b: half } }
			: { auto: dx > 0 ? { r: half } : { l: half }, turbo: dx > 0 ? { l: half } : { r: half } };
	});
	// the ring buttons' art (ui_button_*.png): the ring fills 236 of 256
	const RING = $derived((SMALL_R * 2 * 256) / 236);
	// the relish icons fill ~82% of their 256 canvas
	const SMALL_ICON = $derived(SMALL_R * 1.32);

	// ── state that decides how everything looks ───────────────────────────────
	const idle = $derived(context.stateXstateDerived.isIdle());
	const autoRunning = $derived(stateBetDerived.hasAutoBetCounter());
	const replay = $derived(stateReplay.enabled);
	const activation = $derived(stateBetDerived.activeBetMode()?.type === 'activate');
	const hideBuy = $derived(uiTheme.buyBonusHideInFreeSpins && stateUi.freeSpinCounterShow);
	const cannotAfford = $derived(!stateBetDerived.isBetCostAvailable());
	const explains = $derived(stateConfig.explainInsufficientBalance);

	let autoPanel = $state(false);
	// both pop-ups fade in over ~70 ms (the reference: three frames at 50 fps)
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
	// the drawn green icon on a lit (bright green) face: down to ink
	const LIT_ICON = 0x3a4a30;
	// the ring buttons' face under the cursor / a held press (the old bar's art)
	const ringKey = (k: string, on = false) =>
		pressed === k ? 'gbUiButtonPressV2' : on ? (hover === k ? 'gbUiButtonPrintOnHover' : 'gbUiButtonPrintOn') : hover === k ? 'gbUiButtonHoverV2' : 'gbUiButtonV2';

	// ── readouts ───────────────────────────────────────────────────────────────
	const balanceTween = new Tween(stateBet.balanceAmount);
	$effect(() => {
		balanceTween.set(stateBet.balanceAmount);
	});
	const winTween = new Tween(stateBet.winBookEventAmount);
	$effect(() => {
		// a base-game big win: hold, then roll with the plaque (game/winRoll.svelte.ts)
		if (winRoll.rolling) winTween.set(Math.max(winRoll.before, winRoll.amount), { duration: 0 });
		else winTween.set(winRoll.held ? Math.min(winRoll.before, stateBet.winBookEventAmount) : stateBet.winBookEventAmount);
	});
	const balanceText = $derived(numberToCurrencyString(balanceTween.current));
	const winText = $derived(bookEventAmountToCountUpString(winTween.current, stateBet.winBookEventAmount));
	const showWin = $derived(stateBet.winBookEventAmount > 0 && !(winRoll.held && winRoll.before === 0));
	// 12-07 (Tunnel Teller "Poor bet UI bar", as Hairpin 12-03 / 12-06; house-rules D10): WIN is always on the bar,
	// at 0 between wins, lit red while a win shows; BALANCE / WIN / BET captions 30 px (36 upright) where they were 21 / 20
	const winFigure = $derived(showWin ? winText : numberToCurrencyString(0));
	const readouts = $derived([
		{ k: 'bal', c: G.BAL, label: i18nDerived.balance(), value: replay ? '—' : balanceText, lit: false },
		{ k: 'win', c: G.WIN, label: i18nDerived.win(), value: winFigure, lit: showWin },
	]);
	// the message line (BarMessage.svelte writes it): a wide console only
	const message = $derived(uiTheme.barMessage ?? '');

	// ── replay: the card's six rows stay on the console (engine self-check [174]) ──
	// ReplayIntro.svelte writes them to stateReplay.summary, but nothing read it: after the card only BET was left
	// (Deadwood Express was rejected for exactly that, 10-04; found again by Starboard's self-check 12-07). While a
	// replay is on screen they stand where BALANCE / WIN / BET stand, each caption and its figure on ONE line (two
	// stacked lines per row came out under 6 px at 1000×452): three columns of two lines, the card's pairs (mode /
	// base bet, cost multiplier / total cost, payout multiplier / total win), on both tables. Each column is as wide as
	// its own lines need and they shrink together only when the span cannot hold them. Widths come from
	// CanvasTextMetrics, not from a rendered Text: pixi's text.width carries the Text's own scale (the [219] flip).
	// Ported from Tunnel Teller v18.
	const replayRows = $derived(replay ? stateReplay.summary : []);
	// 12-09: on the slate console the rows stand on half-height cream plates, 3 columns × 2 (Starboard Sweetheart's
	// 12-07 grid), over BALANCE … + ; each caption / figure fits its own plate
	// 12-09 (bar_checks: the German captions — KOSTENMULTIPLIKATOR, GESAMTKOSTEN DES EINSATZES — came out at 2 px on
	// three equal plates): each column is as wide as its own longest line needs, a figure only as wide as it is (at
	// most half its plate), the rest of the plate goes to the caption; the columns shrink together only when the
	// span cannot hold them
	const RP = 18;
	const RGAP = 12;
	const RG = $derived.by(() => {
		const x0 = G.BAL.x;
		const x1 = portrait ? G.BET.x + G.BET.w : G.INC.x + G.STEP_R;
		const gap = 10;
		const span = x1 - x0 - gap * 2;
		const need = [0, 1, 2].map((c) =>
			Math.max(...[0, 1].map((r) => (widths[`r${c * 2 + r}L`] ?? 0) + (widths[`r${c * 2 + r}V`] ?? 0) + RP * 2 + RGAP)),
		);
		const sum = need.reduce((a, b) => a + b, 0);
		const w = sum > span ? need.map((n) => (span * n) / sum) : need.map((n) => n + (span - sum) / 3);
		return { xs: [x0, x0 + w[0] + gap, x0 + w[0] + w[1] + gap * 2], w, h: (G.CELL_H - 6) / 2 };
	});
	const rowValueScale = (i: number, w: number) => Math.min(1, (w * 0.5 - RP) / Math.max(1, widths[`r${i}V`] ?? 1));
	const rowValueFit = (i: number, w: number) => (applied[`r${i}V`] = rowValueScale(i, w));
	const rowLabelFit = (i: number, w: number) =>
		(applied[`r${i}L`] = Math.min(1, (w - RP * 2 - RGAP - (widths[`r${i}V`] ?? 0) * rowValueScale(i, w)) / Math.max(1, widths[`r${i}L`] ?? 1)));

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
	// one press, one step (Stake review 2026-10-04): the shared repeat is inert
	const upRepeat = createBetRepeat(() => (upDisabled ? upRepeat.stop() : step(1)));
	const downRepeat = createBetRepeat(() => (downDisabled ? downRepeat.stop() : step(-1)));
	const steppers = $derived([
		{ dir: -1 as const, x: G.DEC.x, y: G.DEC.y, dis: downDisabled, rep: downRepeat, k: 'down' },
		{ dir: 1 as const, x: G.INC.x, y: G.INC.y, dis: upDisabled, rep: upRepeat, k: 'up' },
	]);
	// inside free spins the stake is fixed: − and + leave instead of standing there dimmed
	const inFeature = $derived(stateUi.freeSpinCounterShow);

	// BUY BONUS on two lines (12-07: one line in the ink tag read 5.6 px high at 1000x452); a name with no space stays one
	const buyLabel = $derived.by(() => {
		const t = i18nDerived.buyBonus().trim();
		const i = t.lastIndexOf(' ');
		return i > 0 ? `${t.slice(0, i)}\n${t.slice(i + 1)}` : t;
	});
	let buyLabelSize = $state({ w: 120, h: 66 });
	const buyLabelScale = $derived(BUY ? Math.min(1, (BUY.w - 44) / Math.max(1, buyLabelSize.w), (BUY.h * 0.4) / Math.max(1, buyLabelSize.h)) : 1);
	const betLit = $derived(idle && !replay && (hover === 'bet' || pressed === 'bet'));

	const openBetMenu = (event: FederatedPointerEvent) => {
		if (!idle || replay) return;
		autoPanel = false;
		stateUi.menuOpen = false;
		const target = event.currentTarget;
		inlineBetAnchor.measure = () => {
			const bounds = target.getBounds();
			const app = pixiApp.stateApp.pixiApplication!;
			const canvas = app.canvas.getBoundingClientRect();
			const sx = canvas.width / app.screen.width;
			const sy = canvas.height / app.screen.height;
			return { left: canvas.left + bounds.x * sx, top: canvas.top + bounds.y * sy, width: bounds.width * sx, height: bounds.height * sy };
		};
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		// the list opens over the bar: BET never hears its pointerout and stayed red behind it
		hover = null;
		stateModal.modal = { name: 'betAmountMenu' };
	};

	// ── buy tile (ButtonBuyBonus's rules) ──────────────────────────────────────
	// what the region switches off (authenticate's jurisdiction block): the control stays, dimmed, and does nothing
	const region = $derived(stateConfig.jurisdiction);
	const buyDisabled = $derived(!idle || region.disabledBuyFeature);
	// the tile leaves with a feature started from the keyboard: it never hears its pointerout
	$effect(() => {
		if (hideBuy && hover === 'buy') hover = null;
	});
	const pressBuy = () => {
		if (buyDisabled) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		if (activation) stateBet.activeBetModeKey = 'BASE';
		else stateModal.modal = { name: 'buyBonus' };
	};

	// ── autoplay: an inline rounds panel, started from the spin button ────────
	const AUTO_OPTIONS: AutoSpinsText[] = ['∞', '10', '25', '50', '100', '250', '500', '1000'].filter(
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
	// PickleUI drops the Space-hold while the rounds panel is open
	$effect(() => {
		props.onroundspanel?.(autoPanel);
	});
	// START in the player's language, one size down when the word is longer than its button
	let startWidth = $state(0);
	const startFit = $derived(Math.min(1, 128 / Math.max(1, startWidth)));

	// ── turbo (ButtonTurbo's rules: on / off) ──────────────────────────────────
	const pressTurbo = () => {
		if (stateBet.isSpaceHold || region.disabledTurbo) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateBetDerived.updateIsTurbo(!stateBet.isTurbo, { persistent: true });
	};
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
	// Pickle: on a phone held upright the template's pop-ups came out ~175px
	// wide with ~20px rows, under a thumb's reach; there they are drawn larger,
	// still rising from the console (menu) and over the controls row (autoplay)
	const POP = $derived(portrait ? 1.6 : 1);
	const MENU = $derived({ x: G.MENU_X0, w: 380, row: 70 });
	const MENU_ROWS = 5;
	const menuTop = $derived(PANEL.y - 16 - (MENU.row * MENU_ROWS + 24) * POP);
	// volume sliders: drag along the track, 0..100
	let dragging = $state<'sfx' | 'music' | null>(null);
	const SLIDER = { x0: 96, x1: 340 };
	const sliders = $derived([
		{ k: 'sfx' as const, value: stateSound.volumeValueSoundEffect },
		{ k: 'music' as const, value: stateSound.volumeValueMusic },
	]);
	const menuRows = $derived([
		{ k: 'gameRules' as const, label: i18nDerived.info(), icon: 'gbIconInfo' },
		{ k: 'payTable' as const, label: i18nDerived.payTable(), icon: 'gbIconPayTable' },
		{ k: 'settings' as const, label: i18nDerived.settings(), icon: 'gbIconSettings' },
	]);
	const setVolume = (which: 'sfx' | 'music', localX: number) => {
		const v = Math.round(Math.max(0, Math.min(1, (localX - SLIDER.x0) / (SLIDER.x1 - SLIDER.x0))) * 100);
		if (which === 'sfx') stateSound.volumeValueSoundEffect = v;
		else stateSound.volumeValueMusic = v;
	};

	// ── spin icon rotation: turns while the reels run, rests upright after ────
	let spinAngle = $state(0);
	const spinning = $derived(!idle);
	$effect(() => {
		let last = performance.now();
		return everyFrame(() => {
			const now=performance.now(),dt=Math.min(0.05,(now-last)/1000);last=now;
			if (spinning) spinAngle += 1.25*dt;
			else if (spinAngle % (Math.PI * 2) !== 0) {
				const rest = Math.ceil(spinAngle / (Math.PI * 2)) * Math.PI * 2;
				spinAngle = Math.min(rest, spinAngle + 3.75*dt);
			}
		});
	});
	// the alarm button's paper face sits a little under the disc's centre: the
	// red cap takes the top of the art (ui_spin_rest.webp, face centroid 274/512)
	const SPIN_FACE_Y = $derived(SPIN.r * 0.07);

	// ── drawing helpers ────────────────────────────────────────────────────────
	const caption = (size: number, fill: number) => ({ fontFamily: GAME_FONT, fontWeight: '400' as const, fontSize: size, fill });
	const figure = (size: number, fill: number) => ({ fontFamily: NUMBER_FONT, fontWeight: '400' as const, fontSize: size, fill });

	// ∞, drawn: neither Bungee nor Anton has the glyph, and the fallback face's
	// sits small and low beside the Anton figures. A lemniscate `w` wide.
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

	// a quaver for the music row, relish on ink like the icon set
	const drawNote = (g: PixiGraphics, size: number) => {
		g.clear();
		const k = size / 24;
		for (const [extra, c] of [
			[2.6, INK],
			[0, RELISH],
		] as const) {
			g.ellipse(-4 * k, 7 * k, 5 * k + extra * k * 0.5, 3.8 * k + extra * k * 0.5);
			g.fill({ color: c });
			g.moveTo(0.6 * k, 7 * k);
			g.lineTo(0.6 * k, -10 * k);
			g.quadraticCurveTo(6 * k, -6 * k, 8 * k, -1 * k);
			g.stroke({ width: (2.6 + extra) * k, color: c, cap: 'round', join: 'round' });
		}
	};
</script>

<Container x={20}>
	{@render props.gameName()}
</Container>
<Container x={context.stateLayoutDerived.canvasSizes().width - 20}>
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

<!-- a click anywhere else closes the menu / autoplay panel. Mounted for good
     and only switched on while a panel is open: pixi-svelte adds every node
     with addChild and nothing here sorts by zIndex, so an {#if open} version is
     appended ABOVE the bar the moment a panel opens and swallows the presses on
     the round counts and on Spin (the template's bug, fixed in Hypno first). -->
<Rectangle
	zIndex={1}
	visible={stateUi.menuOpen || autoPanel}
	eventMode={stateUi.menuOpen || autoPanel ? 'static' : 'none'}
	alpha={0.001}
	anchor={0.5}
	backgroundColor={0x000000}
	width={context.stateLayoutDerived.canvasSizes().width}
	height={context.stateLayoutDerived.canvasSizes().height}
	x={context.stateLayoutDerived.canvasSizes().width * 0.5}
	y={context.stateLayoutDerived.canvasSizes().height * 0.5}
	onpointerup={() => {
		stateUi.menuOpen = false;
		autoPanel = false;
		dragging = null;
	}}
/>

<Container zIndex={2}>
<MainContainer standard>
	<Container x={gx} y={gy} scale={s}>
		<!-- ── buy tile: the Pickle Jar on mustard (upright only; a wide screen hangs it beside the board, ./BuySign.svelte) -->
		{#if BUY && !replay && !hideBuy}
			<Container
				x={BUY.x + BUY.w / 2}
				y={BUY.y + BUY.h / 2}
				eventMode="static"
				cursor={buyDisabled ? 'default' : 'pointer'}
				tint={buyDisabled ? RESTING : 0xffffff}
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
				{#if hover === 'buy' && !buyDisabled}
					<Graphics
						draw={(g: PixiGraphics) => {
							g.clear();
							for (let k = 6; k >= 1; k--) {
								const e = k * 4;
								g.roundRect(-BUY.w / 2 - e, -BUY.h / 2 - e, BUY.w + e * 2, BUY.h + e * 2, BUY.r + e);
								g.fill({ color: RED, alpha: 0.1 });
							}
						}}
					/>
				{/if}
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						g.roundRect(-BUY.w / 2 + 7, -BUY.h / 2 + 7, BUY.w, BUY.h, BUY.r);
						g.fill({ color: INK, alpha: 0.42 });
						g.roundRect(-BUY.w / 2, -BUY.h / 2, BUY.w, BUY.h, BUY.r);
						g.fill({ color: pressed === 'buy' ? 0xd99a26 : hover === 'buy' && !buyDisabled ? 0xf6c95a : MUSTARD });
						g.stroke({ width: 6, color: INK });
						g.roundRect(-BUY.w / 2 + 10, -BUY.h / 2 + 10, BUY.w - 20, BUY.h - 20, BUY.r - 8);
						g.stroke({ width: 2, color: INK, alpha: 0.35 });
					}}
				/>
				<!-- p.webp: the jar, ~79% of its canvas; 12-07 smaller and raised so the label below it can be read -->
				<Sprite key="gbP" anchor={0.5} y={-BUY.h * 0.24} width={BUY.h * 0.56} height={BUY.h * 0.56} />
				{#if activation}
					<Container y={BUY.h / 2 - 22}>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								g.roundRect(-44, -15, 88, 30, 15);
								g.fill({ color: INK });
							}}
						/>
						<Text anchor={0.5} text="ON" style={caption(20, MUSTARD)} />
					</Container>
				{:else}
					<!-- 12-06: the jar's label is blank, so the plate never said what it was (Sumo's plate reads BUY
					     BONUS). The same ink tag as ON, sized to the words; social reads PLAY BONUS. -->
					<!-- 12-07: two lines on a taller tag (house-rules D10); the fit scale sits on a wrapper: pixi's text.width
					     includes the Text's own scale, so a scaled Text would report its shrunk width -->
					<Container y={BUY.h * 0.25}>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								g.roundRect(-(BUY.w - 22) / 2, -BUY.h * 0.22, BUY.w - 22, BUY.h * 0.44, 16);
								g.fill({ color: INK });
							}}
						/>
						<Container scale={buyLabelScale}>
							<Text
								anchor={0.5}
								text={buyLabel}
								style={{ ...caption(31, MUSTARD), align: 'center' as const, lineHeight: 29 }}
								onresize={({ width, height }) => (buyLabelSize = { w: width, h: height })}
							/>
						</Container>
					</Container>
				{/if}
			</Container>
		{/if}

		<!-- ── console ────────────────────────────────────────────────────── -->
		<Graphics
			draw={(g: PixiGraphics) => {
				g.clear();
				// the hard ink offset stays
				g.roundRect(PANEL.x + 7, PANEL.y + 7, PANEL.w, PANEL.h, PANEL.r);
				g.fill({ color: INK, alpha: 0.42 });
			}}
		/>
		<!-- 12-09: the console is the 12-06 hand-drawn slate in its bolted mustard frame (Sumo's dark beam); the
		     readouts stand on the cream enamel plates in front of it -->
		<NineSlice key="ppBetBox" x={PANEL.x} y={PANEL.y} width={PANEL.w} height={PANEL.h} slice={PLATE_SLICE} k={BAR_K} />

		<!-- menu: the relish bars, the relish cross while the menu is open -->
		<Container
			x={MENU_X}
			y={MID}
			eventMode="static"
			cursor="pointer"
			onpointerover={over('menu')}
			onpointerout={out}
			onpointerup={pressMenu}
		>
			<Rectangle anchor={0.5} width={G.MENU_R * 2 + 16} height={G.MENU_R * 2 + 16} alpha={0.001} backgroundColor={0x000000} />
			<!-- 12-09: on the slate the menu is a mustard ring button like Auto Spin and Turbo -->
			<Sprite key={ringKey('menu', stateUi.menuOpen)} anchor={0.5} width={(G.MENU_R * 2 * 256) / 236} height={(G.MENU_R * 2 * 256) / 236} />
			<Sprite key={stateUi.menuOpen ? 'gbIconMenuExit' : 'gbIconMenu'} anchor={0.5} width={G.MENU_R * 1.32} height={G.MENU_R * 1.32} />
		</Container>

		{#if replayRows.length}
			<!-- replay: the card's rows (mode, base bet, cost multiplier, total cost, payout multiplier, total win), each
			     on a half-height cream plate where BALANCE … + stand -->
			{#each replayRows as row, i (i)}
				<Container label="bar:replay-summary" x={RG.xs[Math.floor(i / 2)]} y={CELL_Y + (i % 2) * (RG.h + 6)}>
					<NineSlice key="ppBarPlate" x={0} y={0} width={RG.w[Math.floor(i / 2)]} height={RG.h} slice={PLATE_SLICE} k={0.3} />
					<Text
						x={RP}
						y={RG.h / 2}
						anchor={{ x: 0, y: 0.5 }}
						scale={rowLabelFit(i, RG.w[Math.floor(i / 2)])}
						text={row.label.toUpperCase()}
						style={caption(G.LABEL * 0.72, RELISH_DARK)}
						onresize={measure(`r${i}L`)}
					/>
					<Text
						x={RG.w[Math.floor(i / 2)] - RP}
						y={RG.h / 2}
						anchor={{ x: 1, y: 0.5 }}
						scale={rowValueFit(i, RG.w[Math.floor(i / 2)])}
						text={row.value}
						style={figure(G.VALUE * 0.72, row.tone === 'win' ? RED : INK)}
						onresize={measure(`r${i}V`)}
					/>
				</Container>
			{/each}
		{:else}
		<!-- BALANCE and WIN: each figure on its own labelled cream plate (Sumo), caption over amount, both centred;
		     WIN is always there (house-rules D10) and goes red while a win shows -->
		{#each readouts as cell (cell.k)}
			<Container x={cell.c.x} y={CELL_Y}>
				<NineSlice key="ppBarPlate" x={0} y={0} width={cell.c.w} height={CELL_H} slice={PLATE_SLICE} k={CELL_K} />
				<Text
					x={cell.c.w / 2}
					y={CELL_H * 0.32}
					anchor={0.5}
					scale={fit(`${cell.k}L`, cell.c.w)}
					text={cell.label}
					style={caption(G.LABEL, cell.lit ? RED : RELISH_DARK)}
					onresize={measure(`${cell.k}L`)}
				/>
				<Text
					x={cell.c.w / 2}
					y={CELL_H * 0.66}
					anchor={0.5}
					scale={fit(`${cell.k}V`, cell.c.w)}
					text={cell.value}
					style={figure(G.VALUE, cell.lit ? RED : INK)}
					onresize={measure(`${cell.k}V`)}
				/>
			</Container>
		{/each}

		<!-- the message line (BarMessage.svelte): what the game waits for, its one rule, GOOD LUCK, the free game -->
		{#if G.MSG}
			<Container x={G.MSG.x} y={CELL_Y}>
				<NineSlice key="ppBarPlate" x={0} y={0} width={G.MSG.w} height={CELL_H} slice={PLATE_SLICE} k={CELL_K} />
				<Text
					x={G.MSG.w / 2}
					y={CELL_H * 0.5}
					anchor={0.5}
					scale={fit('msg', G.MSG.w - 26)}
					text={message}
					style={{ ...caption(G.LABEL * 0.9, INK_SOFT), align: 'center' as const, lineHeight: G.LABEL * 1.02, wordWrap: true, wordWrapWidth: (G.MSG.w - CELL_PAD) / 0.86, breakWords: false }}
					onresize={measure('msg')}
				/>
			</Container>
		{/if}

		<!-- BET: the same cream plate, its face red while lit (never a grey box), caption, stake and the level track;
		     opens the amount list -->
		<Container
			x={BETBOX.x}
			y={BETBOX.y}
			eventMode="static"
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
			<NineSlice key="ppBarPlate" x={0} y={0} width={BETBOX.w} height={BETBOX.h} slice={PLATE_SLICE} k={CELL_K} />
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					if (betLit) {
						g.roundRect(14, 14, BETBOX.w - 28, BETBOX.h - 28, 8);
						g.fill({ color: RED });
					}
					// level track, inside the frame
					g.roundRect(24, BETBOX.h - 23, BETBOX.w - 48, 6, 3);
					g.fill({ color: betLit ? INK : PAPER_DEEP });
					g.roundRect(24, BETBOX.h - 23, Math.max(12, (BETBOX.w - 48) * levelFrac), 6, 3);
					g.fill({ color: betLit ? MUSTARD : RELISH });
				}}
			/>
			<Text
				x={BETBOX.w / 2}
				y={BETBOX.h * 0.28}
				anchor={0.5}
				scale={fit('betL', BETBOX.w)}
				text={i18nDerived.betAmount()}
				style={caption(G.LABEL, betLit ? PAPER : RELISH_DARK)}
				onresize={measure('betL')}
			/>
			<Text
				x={BETBOX.w / 2}
				y={BETBOX.h * 0.57}
				anchor={0.5}
				scale={fit('betV', BETBOX.w)}
				text={numberToCurrencyString(stateBetDerived.betCost())}
				style={figure(G.VALUE, betLit ? PAPER : INK)}
				onresize={measure('betV')}
			/>
		</Container>
		{/if}

		<!-- stake down / up either side of BET (upright: either side of Spin), mustard ring buttons with a relish − / + -->
		{#if !replay && !inFeature}
			{#each steppers as c (c.k)}
				<Container
					x={c.x}
					y={c.y}
					eventMode="static"
					cursor={c.dis ? 'default' : 'pointer'}
					tint={c.dis ? RESTING : 0xffffff}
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
					<Graphics
						draw={(g: PixiGraphics) => {
							g.clear();
							g.circle(0, 0, G.STEP_R + 14);
							g.fill({ color: 0x000000, alpha: 0.001 });
						}}
					/>
					<Sprite key={ringKey(c.k)} anchor={0.5} width={(G.STEP_R * 2 * 256) / 236} height={(G.STEP_R * 2 * 256) / 236} />
					<Sprite key={c.dir > 0 ? 'gbIconIncreaseV2' : 'gbIconDecreaseV2'} anchor={0.5} y={pressed === c.k ? 2 : 0} width={G.STEP_R * 1.5} height={G.STEP_R * 1.5} />
				</Container>
			{/each}
		{/if}

		<!-- ── spin: the red-capped alarm button ────────────────────────────── -->
		{#if replay}
			<Container x={SPIN.x} y={SPIN.y} scale={0.9}>
				<ButtonReplay anchor={0.5} />
			</Container>
		{:else}
			<ButtonBetProvider>
				{#snippet children({ key, onpress })}
					{@const stopping = key === 'stop_default' || key === 'stop_disabled'}
					<!-- a player who cannot afford the bet is TOLD SO
					     (stateConfig.explainInsufficientBalance, #222): the button
					     stays pressable then, as the shared ButtonBet does -->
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
					<!-- nor while the bar's menu is open (12-07: Space started a round behind it), nor where the jurisdiction
					     turns the spacebar off -->
					<OnHotkey hotkey="Space" disabled={stateConfig.jurisdiction.disabledSpacebar || stateModal.modal !== null || stateUi.menuOpen || autoPanel || (cannotAfford && !explains)} onpress={press} />
					<!-- 12-29 (Engine [228]/[104], as Static v34): with the rounds panel open Space only closes it; it used to start
					     the preselected rounds. Clicking Spin still starts them (the panel's own confirm). Kept after the hotkey
					     above, or the press that closes the panel would also bet. -->
					<OnHotkey hotkey="Space" disabled={stateConfig.jurisdiction.disabledSpacebar || stateModal.modal !== null || !autoPanel} onpress={() => (autoPanel = false)} />
					<Container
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
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								g.circle(0, 0, SPIN.r);
								g.fill({ color: 0x000000, alpha: 0.001 });
							}}
						/>
						<Sprite
							key={dis ? 'gbUiSpinDisabledV2' : pressed === 'spin' ? 'gbUiSpinPressV2' : hover === 'spin' ? 'gbUiSpinHoverV2' : 'gbUiSpinV2'}
							anchor={0.5}
							width={SPIN.r * 2.08}
							height={SPIN.r * 2.08}
						/>
						{#if autoRunning}
							<!-- the rounds left, and under them the run's size, on an ink tag -->
							<Container y={SPIN_FACE_Y}>
								<Graphics
									draw={(g: PixiGraphics) => {
										g.clear();
										const q = SPIN.r * 0.52;
										g.roundRect(-q, -q, q * 2, q * 2, SPIN.r * 0.14);
										g.fill({ color: hover === 'spin' ? RED : INK });
									}}
								/>
								{#if stateBet.autoSpinsCounter === Infinity}
									<Graphics y={-SPIN.r * 0.1} draw={(g: PixiGraphics) => drawInfinity(g, SPIN.r * 0.66, PAPER)} />
								{:else}
									<Text
										y={-SPIN.r * 0.1}
										anchor={0.5}
										text={String(stateBet.autoSpinsCounter)}
										style={figure(stateBet.autoSpinsCounter > 99 ? SPIN.r * 0.4 : SPIN.r * 0.52, PAPER)}
									/>
								{/if}
								{#if autoRunSize === '∞'}
									<Graphics y={SPIN.r * 0.34} draw={(g: PixiGraphics) => drawInfinity(g, SPIN.r * 0.22, MUSTARD)} />
								{:else}
									<Text y={SPIN.r * 0.35} anchor={0.5} text={autoRunSize} style={caption(SPIN.r * 0.15, MUSTARD)} />
								{/if}
							</Container>
						{:else}
							<Container y={SPIN_FACE_Y} rotation={spinAngle} tint={dis ? RESTING : 0xffffff}>
								<Sprite key="gbIconSpinV2" anchor={0.5} width={SPIN.r * 1.12} height={SPIN.r * 1.12} />
							</Container>
							{#if autoPanel && !stopping}
								<!-- autoplay armed: Spin now starts the run -->
								<Graphics
									draw={(g: PixiGraphics) => {
										g.clear();
										const tr = SPIN.r * 0.2;
										g.poly([-tr * 0.55, -tr, tr * 0.95, 0, -tr * 0.55, tr]);
										g.fill({ color: RED });
										g.stroke({ width: 4, color: INK, join: 'round' });
									}}
									y={SPIN_FACE_Y}
								/>
							{/if}
						{/if}
					</Container>
				{/snippet}
			</ButtonBetProvider>
		{/if}

		<!-- ── autoplay + turbo: the mustard ring buttons ─────────────────────── -->
		{#if !replay}
			<Container
				x={G.AUTO.x}
				y={G.AUTO.y}
				eventMode="static"
				cursor={autoDisabled && !autoRunning ? 'default' : 'pointer'}
				tint={autoDisabled && !autoRunning ? RESTING : 0xffffff}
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
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						hitDisc(g, HIT_R, pairCut.auto);
					}}
				/>
				<Sprite key={ringKey('auto', autoRunning || autoPanel)} anchor={0.5} width={RING} height={RING} />
				<Sprite key="gbIconAutoSpin" anchor={0.5} width={SMALL_ICON} height={SMALL_ICON} tint={autoRunning || autoPanel ? LIT_ICON : 0xffffff} />
			</Container>
		{/if}
		<Container
			x={replay && !portrait ? G.AUTO.x : G.TURBO.x}
			y={replay && !portrait ? MID : G.TURBO.y}
			eventMode="static"
			cursor={region.disabledTurbo ? 'default' : 'pointer'}
			tint={region.disabledTurbo ? RESTING : 0xffffff}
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
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					// in a replay Turbo stands alone in Auto Spin's place: whole disc
					hitDisc(g, HIT_R, replay && !portrait ? {} : pairCut.turbo);
				}}
			/>
			<Sprite key={ringKey('turbo', stateBet.isTurbo)} anchor={0.5} width={RING} height={RING} />
			<Sprite key="gbIconTurboV2" anchor={0.5} width={SMALL_ICON} height={SMALL_ICON} tint={stateBet.isTurbo ? LIT_ICON : 0xffffff} />
		</Container>

		<!-- ── autoplay rounds panel ──────────────────────────────────────── -->
		{#if autoPanel}
			{@const P = { w: 488, h: 288, ...(portrait ? { x: G.W / 2 - 244 * POP, y: G.SPIN.y - G.SPIN.r - 24 - 288 * POP } : G.AUTOPANEL) }}
			<Container x={P.x} y={P.y} scale={POP} eventMode="static" alpha={panelFade} onpointerup={(e) => e.stopPropagation()}>
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						g.roundRect(7, 7, P.w, P.h, 12);
						g.fill({ color: INK, alpha: 0.42 });
					}}
				/>
				<NineSlice key="ppBarPlate" x={0} y={0} width={P.w} height={P.h} slice={PLATE_SLICE} k={POPUP_K} />
				<Text x={P.w / 2} y={32} anchor={0.5} text={i18nDerived.autoSpin()} style={caption(26, INK)} />
				<Text x={P.w / 2} y={60} anchor={0.5} text={stateI18nDerived.translate('NUMBER OF ROUNDS')} style={caption(15, INK_SOFT)} />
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
								g.roundRect(0, 0, 148, 56, 8);
								g.fill({ color: sel ? RED : hover === `r${o}` ? MUSTARD : PAPER_DEEP });
								g.stroke({ width: 3, color: INK });
							}}
						/>
						{#if o === '∞'}
							<Graphics x={74} y={28} draw={(g: PixiGraphics) => drawInfinity(g, 40, sel ? PAPER : INK)} />
						{:else}
							<Text x={74} y={30} anchor={0.5} text={o} style={figure(28, sel ? PAPER : INK)} />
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
							g.roundRect(0, 0, 148, 56, 8);
							g.fill({ color: hover === 'start' ? 0xd8664f : RED });
							g.stroke({ width: 3, color: INK });
						}}
					/>
					<Container x={74} y={30} scale={startFit}>
						<Text anchor={0.5} text={gameText('start')} style={caption(22, PAPER)} onresize={({ width }) => (startWidth = width)} />
					</Container>
				</Container>
			</Container>
		{/if}
	</Container>
</MainContainer>
</Container>

<!-- ── menu panel: rises out of the console above the menu button ───────── -->
{#if stateUi.menuOpen}
	<Container zIndex={3}>
	<MainContainer standard>
		<Container x={gx} y={gy} scale={s}>
			<Container x={MENU.x} y={menuTop} scale={POP} eventMode="static" alpha={panelFade}>
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						// opaque: at 0.96 the board's symbols showed through (Hypno) — the 12-06 plate is opaque too
						g.roundRect(7, 7, MENU.w, MENU.row * MENU_ROWS + 24, 12);
						g.fill({ color: INK, alpha: 0.42 });
					}}
				/>
				<NineSlice key="ppBarPlate" x={0} y={0} width={MENU.w} height={MENU.row * MENU_ROWS + 24} slice={PLATE_SLICE} k={POPUP_K} />
				{#each menuRows as row, i (row.k)}
					<Container
						y={12 + i * MENU.row}
						eventMode="static"
						cursor="pointer"
						onpointerover={over(row.k)}
						onpointerout={out}
						onpointerup={() => openModal(row.k)}
					>
						<Rectangle x={8} width={MENU.w - 16} height={MENU.row} alpha={hover === row.k ? 0.45 : 0.001} backgroundColor={MUSTARD} />
						<Sprite key={row.icon} anchor={0.5} x={46} y={MENU.row / 2} width={50} height={50} />
						<Text x={86} y={MENU.row / 2 + 1} anchor={{ x: 0, y: 0.5 }} text={row.label} style={caption(23, hover === row.k ? RED : INK)} />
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
						<Rectangle width={MENU.w} height={MENU.row} alpha={0.001} backgroundColor={PAPER} />
						<Container x={46} y={MENU.row / 2}>
							{#if sl.k === 'sfx'}
								<Sprite key="gbIconSoundOn" anchor={0.5} width={48} height={48} />
							{:else}
								<Graphics draw={(g: PixiGraphics) => drawNote(g, 30)} />
							{/if}
						</Container>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								const y = MENU.row / 2;
								g.roundRect(SLIDER.x0, y - 5, SLIDER.x1 - SLIDER.x0, 10, 5);
								g.fill({ color: PAPER_DEEP });
								g.stroke({ width: 2, color: INK });
								const x = SLIDER.x0 + ((SLIDER.x1 - SLIDER.x0) * sl.value) / 100;
								g.roundRect(SLIDER.x0, y - 5, Math.max(10, x - SLIDER.x0), 10, 5);
								g.fill({ color: RED });
								g.circle(x, y, 13);
								g.fill({ color: MUSTARD });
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
