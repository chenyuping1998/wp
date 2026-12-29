<script lang="ts">
	// THE BET BAR, v3: the connected console (collaborator yuping's "第三版",
	// Mummy Mayhem's MummyBar, origin/main f1f4992a), as Hypno Monkey runs it
	// (wp-hypno 71566881) — the buy tile, then one console holding the menu,
	// BALANCE (and WIN beside it while a win shows), the BET box over its level
	// track, the ▲/▼ steppers, Spin, and Auto Spin over Turbo. Geometry in
	// ./mummyBarGeometry.ts, shared with game/stageLayout.ts so the board and the
	// cast stand clear of exactly what is drawn here.
	//
	// Static Shift (2026-11-10, Stone 「UI 改成像酸黃瓜那樣」): Pickle Panic's copy
	// of the bar, in this game's dress — the studio's dark console faceplate
	// with an ink edge and a slate inner rule, cream readouts in Anton under
	// Permanent Marker captions, the cream ink-edged knobs the old bar had (the
	// ink line icons on them), the green ON-AIR button for Spin, and the reel-
	// to-reel recorder (the Scatter, which opens the bonus) on the amber-framed
	// green plate for the buy tile. Pop-ups are the paper cards the dialogs use.
	// Hover lights a control in the studio's amber, never grey.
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
	// customLayout hook, so the game mounts this bar itself (ui/StaticUI.svelte).
	import { Tween } from 'svelte/motion';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Graphics, Rectangle, Text, Sprite, getContextApp } from 'pixi-svelte';
	import NineSlice from './NineSlice.svelte';
	// 12-06 hand-drawn plates (diag vs Sumo: the whole bar was code-drawn roundRects). Texture px → bar units:
	// the bar plate's frame is ~33 px and its screws + inner corner sit inside 64 px, the bet box's ~30 / 64.
	const PLATE_SLICE = 64;
	const BAR_K = 0.5;
	const POPUP_K = 0.42;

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
	import { GAME_FONT, NUMBER_FONT, STACKED_ACCENTS } from '../../game/fonts';
	import { gameText } from '../../game/i18nText';
	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import { barGroup } from './mummyBarGeometry';

	const props: { gameName: Snippet; logo: Snippet; onroundspanel?: (open: boolean) => void } = $props();
	const context = getContext();
	const pixiApp = getContextApp();

	// ── palette: the studio's inks (game/uiTheme.ts, the paper dialogs) ───────
	const PAPER = 0xe5e2d6;
	const PAPER_DEEP = 0xcbc8bb;
	const INK = 0x15191f;
	const INK_SOFT = 0x4d5670;
	const CONSOLE = 0x22252e;
	const RULE = 0x535e88;
	const LABEL = 0xaab4cb;
	// the hot accent (hover, selected) and the go colour (Spin, WIN, on)
	const RED = 0xe7aa53;
	const MUSTARD = 0xe7aa53;
	const RELISH = 0xb8d080;
	const RELISH_DARK = 0x8fa860;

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
	// 12-09 (Stone 「照相撲猴重排」, Sumo Monkey's arrangement): BALANCE / WIN / the message line / BET each on its own
	// labelled cream card in the steel console, − BET + ; on a wide screen the buy tile hangs beside the board
	// (./BuySign.svelte)
	const CELL_Y = $derived(G.CELL_Y);
	const CELL_H = $derived(G.CELL_H);
	const BETBOX = $derived({ x: G.BET.x, y: G.CELL_Y, w: G.BET.w, h: G.CELL_H });
	const CELL_K = 0.36;
	const CELL_PAD = 30;
	// per-text fit: each caption / figure shrinks only as far as its own card needs; the measured width is divided by
	// the scale already applied (pixi's text.width carries the Text's scale)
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
	// the line icons fill ~70% of their 256 canvas
	const SMALL_ICON = $derived(SMALL_R * 1.5);

	// ── state that decides how everything looks ───────────────────────────────
	const idle = $derived(context.stateXstateDerived.isIdle());
	const autoRunning = $derived(stateBetDerived.hasAutoBetCounter());
	const replay = $derived(stateReplay.enabled);
	const activation = $derived(stateBetDerived.activeBetMode()?.type === 'activate');
	const hideBuy = $derived(uiTheme.buyBonusHideInFreeSpins && stateUi.freeSpinCounterShow);
	// the tile leaves with a feature started from the keyboard: it never hears its pointerout
	$effect(() => {
		if (hideBuy && hover === 'buy') hover = null;
	});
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
	// a knob: cream, ink edge, hard ink offset; amber under the cursor, green while on
	const drawKnob = (g: PixiGraphics, r: number, k: string, on = false) => {
		g.clear();
		g.circle(4, 5, r);
		g.fill({ color: INK, alpha: 0.5 });
		g.circle(0, pressed === k ? 3 : 0, r);
		// 12-28 (house-rules D12): on stays green under the mouse too; the amber hover used to cover it
		g.fill({ color: pressed === k ? (on ? RELISH_DARK : PAPER_DEEP) : on ? (hover === k ? 0xcfe39a : RELISH) : hover === k ? MUSTARD : PAPER });
		g.stroke({ width: Math.max(3, r * 0.09), color: INK });
	};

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
	// 12-07 (Tunnel Teller "Poor bet UI bar", as Hairpin 12-03 / 12-06; house-rules D10): WIN is always on the bar,
	// at 0 between wins, lit while a win shows; BALANCE / WIN / BET captions 30 px (36 upright) where they were 21 / 20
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
	// 12-09: the rows stand on half-height cream cards, 3 columns × 2 (Starboard Sweetheart's 12-07 grid), over
	// BALANCE … + ; each caption / figure fits its own card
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

	// the server's ladder. The level line under the stake is gone (12-29, as the newest games): upright the figure sat on it
	const options = $derived([...stateConfig.betAmountOptions].sort((a, b) => a - b));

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
	const buyLabelScale = $derived(BUY ? Math.min(1, (BUY.w - 48) / Math.max(1, buyLabelSize.w), (BUY.h * 0.38) / Math.max(1, buyLabelSize.h)) : 1);
	const betLit = $derived(idle && !replay && (hover === 'bet' || pressed === 'bet'));

	const openBetMenu = (event: FederatedPointerEvent) => {
		if (!idle || replay) return;
		autoPanel = false;
		stateUi.menuOpen = false;
		// the list is DOM and covers the box: no pointerout ever comes, and the box stayed lit under it
		hover = null;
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
		stateModal.modal = { name: 'betAmountMenu' };
	};

	// ── buy tile (ButtonBuyBonus's rules) ──────────────────────────────────────
	// what the region switches off (authenticate's jurisdiction block): the control stays, dimmed, and does nothing
	const region = $derived(stateConfig.jurisdiction);
	const buyDisabled = $derived(!idle || region.disabledBuyFeature);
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
	$effect(() => {
		props.onroundspanel?.(autoPanel);
	});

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
		const id = setInterval(() => {
			if (spinning) spinAngle += 0.02;
			else if (spinAngle % (Math.PI * 2) !== 0) {
				const rest = Math.ceil(spinAngle / (Math.PI * 2)) * Math.PI * 2;
				spinAngle = Math.min(rest, spinAngle + 0.06);
			}
		}, 16);
		return () => clearInterval(id);
	});
	const SPIN_FACE_Y = 0;

	// ── drawing helpers ────────────────────────────────────────────────────────
	const caption = (size: number, fill: number) => ({ fontFamily: GAME_FONT, fontWeight: '400' as const, fontSize: STACKED_ACCENTS ? size * 0.86 : size, fill });
	const figure = (size: number, fill: number) => ({ fontFamily: NUMBER_FONT, fontWeight: '400' as const, fontSize: size, fill });

	// a printed panel: hard ink offset, paper, ink edge, a dotted rule inside
	const drawPrinted = (g: PixiGraphics, x: number, y: number, w: number, h: number, r: number, fill = PAPER) => {
		g.roundRect(x + 7, y + 7, w, h, r);
		g.fill({ color: INK, alpha: 0.42 });
		g.roundRect(x, y, w, h, r);
		g.fill({ color: fill });
		g.stroke({ width: 5, color: INK });
		// dots every ~15 units along a rect 11 inside the edge
		const ix = x + 11;
		const iy = y + 11;
		const iw = w - 22;
		const ih = h - 22;
		const ir = Math.max(2, r - 9);
		const runs: [number, number, number, number][] = [
			[ix + ir, iy, ix + iw - ir, iy],
			[ix + iw, iy + ir, ix + iw, iy + ih - ir],
			[ix + iw - ir, iy + ih, ix + ir, iy + ih],
			[ix, iy + ih - ir, ix, iy + ir],
		];
		for (const [x0, y0, x1, y1] of runs) {
			const n = Math.max(1, Math.round(Math.hypot(x1 - x0, y1 - y0) / 15));
			for (let i = 0; i <= n; i++) g.circle(x0 + ((x1 - x0) * i) / n, y0 + ((y1 - y0) * i) / n, 1.9);
		}
		g.fill({ color: INK, alpha: 0.5 });
	};

	// the console: the studio's dark faceplate, ink edge, a slate rule inside
	const drawConsole = (g: PixiGraphics, x: number, y: number, w: number, h: number, r: number) => {
		g.roundRect(x + 7, y + 7, w, h, r);
		g.fill({ color: INK, alpha: 0.5 });
		g.roundRect(x, y, w, h, r);
		g.fill({ color: CONSOLE });
		g.stroke({ width: 5, color: INK });
		g.roundRect(x + 9, y + 9, w - 18, h - 18, Math.max(2, r - 7));
		g.stroke({ width: 2, color: RULE, alpha: 0.9 });
	};

	// ▲/▼ in the relish icons' manner: green over a fat ink line
	// − / + drawn on a knob of radius r: one ink stroke, the studio's buttons are flat print
	const drawPlusMinus = (g: PixiGraphics, plus: boolean, r: number, color: number) => {
		g.clear();
		const a = r * 0.42;
		g.moveTo(-a, 0).lineTo(a, 0);
		if (plus) g.moveTo(0, -a).lineTo(0, a);
		g.stroke({ width: r * 0.2, color, cap: 'round' });
	};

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

	// a loudspeaker for the effects-volume row (no emoji: it renders per OS)
	const drawSpeaker = (g: PixiGraphics, size: number) => {
		g.clear();
		const k = size / 24;
		const cone = [-11, -4, -6, -4, 0, -10, 0, 10, -6, 4, -11, 4].map((v) => v * k);
		g.poly(cone);
		g.fill({ color: INK });
		g.stroke({ width: 2.6 * k, color: INK, join: 'round' });
		for (const r of [5.5, 10]) {
			const a = 0.75;
			g.moveTo((2 + Math.cos(-a) * r) * k, Math.sin(-a) * r * k);
			g.arc(2 * k, 0, r * k, -a, a);
			g.stroke({ width: 4.6 * k, color: INK, cap: 'round' });
			g.moveTo((2 + Math.cos(-a) * r) * k, Math.sin(-a) * r * k);
			g.arc(2 * k, 0, r * k, -a, a);
			g.stroke({ width: 2 * k, color: INK, cap: 'round' });
		}
	};

	// a quaver for the music row, relish on ink like the icon set
	const drawNote = (g: PixiGraphics, size: number) => {
		g.clear();
		const k = size / 24;
		for (const [extra, c] of [
			[2.6, INK],
			[0, INK],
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
		<!-- ── buy tile: the recorder on the green plate ───────────────────────────── -->
		{#if BUY && !replay && !hideBuy}
			<Container
				x={BUY.x + BUY.w / 2}
				y={BUY.y + BUY.h / 2}
				eventMode="static"
				cursor={buyDisabled ? 'default' : 'pointer'}
				alpha={buyDisabled ? 0.5 : 1}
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
				<!-- the amber-framed green plate (button_print.png fills its canvas),
				     pressed 3 down; the recorder is the Scatter: it opens the bonus -->
				<Sprite key="gbUiButtonPrint" anchor={0.5} y={pressed === 'buy' ? 3 : 0} width={BUY.w * 1.04} height={BUY.h * 1.04} tint={hover === 'buy' && !buyDisabled ? 0xfff0c8 : 0xffffff} />
				<!-- 12-06: smaller and higher, to leave the plate's foot for the BUY BONUS tag; 12-07 smaller again for a two-line tag -->
				<Sprite key="ssSymSIcon" anchor={0.5} y={(pressed === 'buy' ? 3 : 0) - BUY.h * 0.24} width={BUY.h * 0.48} height={BUY.h * 0.48} />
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
					<!-- 12-06: the plate showed only the recorder, so it never said what it was (Sumo's plate reads BUY
					     BONUS). The same ink tag as ON, sized to the words; social reads PLAY BONUS. -->
					<!-- 12-07: two lines on a taller tag (house-rules D10); the fit scale sits on a wrapper: pixi's text.width
					     includes the Text's own scale, so a scaled Text would report its shrunk width -->
					<Container y={(pressed === 'buy' ? 3 : 0) + BUY.h * 0.24}>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								g.roundRect(-(BUY.w - 26) / 2, -BUY.h * 0.21, BUY.w - 26, BUY.h * 0.42, 16);
								g.fill({ color: INK });
							}}
						/>
						<Container scale={buyLabelScale}>
							<Text
								anchor={0.5}
								text={buyLabel}
								style={{ ...caption(31, MUSTARD), align: 'center' as const, lineHeight: STACKED_ACCENTS ? 35 : 29 }}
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
				// the hard ink offset stays; the plate itself is the 12-06 hand-drawn steel console
				g.roundRect(PANEL.x + 7, PANEL.y + 7, PANEL.w, PANEL.h, PANEL.r);
				g.fill({ color: INK, alpha: 0.5 });
			}}
		/>
		<NineSlice key="ssConsolePlate" x={PANEL.x} y={PANEL.y} width={PANEL.w} height={PANEL.h} slice={PLATE_SLICE} k={BAR_K} />

		<!-- menu: the relish bars, the relish cross while the menu is open -->
		<Container
			x={MENU_X}
			y={MID}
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
			<Rectangle anchor={0.5} width={G.MENU_R * 2 + 16} height={G.MENU_R * 2 + 16} alpha={0.001} backgroundColor={0x000000} />
			<Graphics draw={(g: PixiGraphics) => drawKnob(g, G.MENU_R - 2, 'menu', stateUi.menuOpen)} />
			<Sprite key={stateUi.menuOpen ? 'gbIconMenuExit' : 'gbIconMenu'} anchor={0.5} width={G.MENU_R * 1.3} height={G.MENU_R * 1.3} />
		</Container>

		{#if replayRows.length}
			<!-- replay: the card's rows (mode, base bet, cost multiplier, total cost, payout multiplier, total win), each
			     on a half-height cream card where BALANCE … + stand -->
			{#each replayRows as row, i (i)}
				<Container label="bar:replay-summary" x={RG.xs[Math.floor(i / 2)]} y={CELL_Y + (i % 2) * (RG.h + 6)}>
					<NineSlice key="ssBetBox" x={0} y={0} width={RG.w[Math.floor(i / 2)]} height={RG.h} slice={PLATE_SLICE} k={0.26} />
					<Text
						x={RP}
						y={RG.h / 2}
						anchor={{ x: 0, y: 0.5 }}
						scale={rowLabelFit(i, RG.w[Math.floor(i / 2)])}
						text={row.label.toUpperCase()}
						style={caption(G.LABEL * 0.72, RULE)}
						onresize={measure(`r${i}L`)}
					/>
					<Text
						x={RG.w[Math.floor(i / 2)] - RP}
						y={RG.h / 2}
						anchor={{ x: 1, y: 0.5 }}
						scale={rowValueFit(i, RG.w[Math.floor(i / 2)])}
						text={row.value}
						style={figure(G.VALUE * 0.72, INK)}
						onresize={measure(`r${i}V`)}
					/>
				</Container>
			{/each}
		{:else}
		<!-- BALANCE and WIN: each figure on its own labelled cream card in its steel frame (Sumo), caption over amount,
		     both centred; WIN is always there (house-rules D10) and its card warms amber while a win shows -->
		{#each readouts as cell (cell.k)}
			<Container x={cell.c.x} y={CELL_Y}>
				<NineSlice key="ssBetBox" x={0} y={0} width={cell.c.w} height={CELL_H} slice={PLATE_SLICE} k={CELL_K} tint={cell.lit ? 0xffd98a : 0xffffff} />
				<Text
					x={cell.c.w / 2}
					y={CELL_H * 0.3}
					anchor={0.5}
					scale={fit(`${cell.k}L`, cell.c.w)}
					text={cell.label}
					style={caption(G.LABEL, RULE)}
					onresize={measure(`${cell.k}L`)}
				/>
				<Text
					x={cell.c.w / 2}
					y={CELL_H * 0.66}
					anchor={0.5}
					scale={fit(`${cell.k}V`, cell.c.w)}
					text={cell.value}
					style={figure(G.VALUE, INK)}
					onresize={measure(`${cell.k}V`)}
				/>
			</Container>
		{/each}

		<!-- the message line (BarMessage.svelte): what the game waits for, its one rule, GOOD LUCK, the free game -->
		{#if G.MSG}
			<Container x={G.MSG.x} y={CELL_Y}>
				<NineSlice key="ssBetBox" x={0} y={0} width={G.MSG.w} height={CELL_H} slice={PLATE_SLICE} k={CELL_K} />
				<Text
					x={G.MSG.w / 2}
					y={CELL_H * 0.5}
					anchor={0.5}
					scale={fit('msg', G.MSG.w)}
					text={message}
					style={{ ...caption(G.LABEL * 0.9, INK_SOFT), align: 'center' as const, lineHeight: G.LABEL * 1.02, wordWrap: true, wordWrapWidth: (G.MSG.w - CELL_PAD) / 0.86, breakWords: false }}
					onresize={measure('msg')}
				/>
			</Container>
		{/if}

		<!-- BET: the same card, warmed while lit (never a grey box), caption, stake and the level track; opens the
		     amount list -->
		<Container
			x={BETBOX.x}
			y={BETBOX.y}
			eventMode="static"
			cursor={idle && !replay ? 'pointer' : 'default'}
			alpha={idle || autoRunning || inFeature ? 1 : 0.8}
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
			<NineSlice key="ssBetBox" x={0} y={0} width={BETBOX.w} height={BETBOX.h} slice={PLATE_SLICE} k={CELL_K} tint={betLit ? 0xffd98a : 0xffffff} />
			<Text
				x={BETBOX.w / 2}
				y={BETBOX.h * 0.3}
				anchor={0.5}
				scale={fit('betL', BETBOX.w)}
				text={i18nDerived.betAmount()}
				style={caption(G.LABEL, RULE)}
				onresize={measure('betL')}
			/>
			<Text
				x={BETBOX.w / 2}
				y={BETBOX.h * 0.66}
				anchor={0.5}
				scale={fit('betV', BETBOX.w)}
				text={numberToCurrencyString(stateBetDerived.betCost())}
				style={figure(G.VALUE, INK)}
				onresize={measure('betV')}
			/>
		</Container>
		{/if}

		<!-- stake down / up either side of BET (upright: either side of Spin), studio knobs with a − / + -->
		{#if !replay && !inFeature}
			{#each steppers as c (c.k)}
				<Container
					x={c.x}
					y={c.y}
					eventMode="static"
					cursor={c.dis ? 'default' : 'pointer'}
					alpha={c.dis ? 0.45 : 1}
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
					<Graphics draw={(g: PixiGraphics) => drawKnob(g, G.STEP_R, c.k)} />
					<Graphics y={pressed === c.k ? 3 : 0} draw={(g: PixiGraphics) => drawPlusMinus(g, c.dir > 0, G.STEP_R, INK)} />
				</Container>
			{/each}
		{/if}

		<!-- ── spin: the green ON-AIR button ────────────────────────────── -->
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
					<!-- 12-28 (Engine [228]/[104], as Tunnel Teller v42): with the rounds panel open Space only closes it; it used
					     to start the preselected rounds. Clicking Spin still starts them (the panel's own confirm). Kept after the
					     hotkey above, or the press that closes the panel would also bet. -->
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
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								const dy = pressed === 'spin' && !dis ? 4 : 0;
								g.circle(5, 7, SPIN.r);
								g.fill({ color: INK, alpha: 0.5 });
								g.circle(0, dy, SPIN.r);
								g.fill({ color: PAPER });
								g.stroke({ width: 6, color: INK });
								g.circle(0, dy, SPIN.r * 0.84);
								g.fill({ color: dis ? RULE : pressed === 'spin' ? RELISH_DARK : hover === 'spin' ? 0xcfe39a : RELISH });
								g.stroke({ width: 4, color: INK });
							}}
						/>
						{#if autoRunning}
							<!-- the rounds left, and under them the run's size, on an ink tag -->
							<Container y={SPIN_FACE_Y}>
								<Graphics
									draw={(g: PixiGraphics) => {
										g.clear();
										const q = SPIN.r * 0.52;
										g.roundRect(-q, -q, q * 2, q * 2, SPIN.r * 0.14);
										g.fill({ color: INK });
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
							<Container y={SPIN_FACE_Y} rotation={spinAngle} alpha={stopping || dis ? 0.4 : 1}>
								<Sprite key="ssIconSpin" anchor={0.5} width={SPIN.r * 1.2} height={SPIN.r * 1.2} />
							</Container>
							{#if autoPanel && !stopping}
								<!-- autoplay armed: Spin now starts the run -->
								<Graphics
									draw={(g: PixiGraphics) => {
										g.clear();
										const tr = SPIN.r * 0.2;
										g.poly([-tr * 0.55, -tr, tr * 0.95, 0, -tr * 0.55, tr]);
										g.fill({ color: MUSTARD });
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

		<!-- ── autoplay + turbo: the cream knobs ─────────────────────── -->
		{#if !replay}
			<Container
				x={G.AUTO.x}
				y={G.AUTO.y}
				eventMode="static"
				cursor={autoDisabled && !autoRunning ? 'default' : 'pointer'}
				alpha={autoDisabled && !autoRunning ? 0.5 : 1}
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
				<Graphics draw={(g: PixiGraphics) => drawKnob(g, SMALL_R, 'auto', autoRunning || autoPanel)} />
				<Sprite key="gbIconAutoSpin" anchor={0.5} width={SMALL_ICON} height={SMALL_ICON} />
			</Container>
		{/if}
		<Container
			x={replay && !portrait ? G.AUTO.x : G.TURBO.x}
			y={replay && !portrait ? MID : G.TURBO.y}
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
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					// in a replay Turbo stands alone in Auto Spin's place: whole disc
					hitDisc(g, HIT_R, replay && !portrait ? {} : pairCut.turbo);
				}}
			/>
			<Graphics draw={(g: PixiGraphics) => drawKnob(g, SMALL_R, 'turbo', stateBet.isTurbo)} />
			<Sprite key="ssIconTurbo" anchor={0.5} width={SMALL_ICON} height={SMALL_ICON} />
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
				<NineSlice key="ssBetBox" x={0} y={0} width={P.w} height={P.h} slice={PLATE_SLICE} k={POPUP_K} />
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
								g.fill({ color: sel ? RELISH : hover === `r${o}` ? MUSTARD : PAPER_DEEP });
								g.stroke({ width: 3, color: INK });
							}}
						/>
						{#if o === '∞'}
							<Graphics x={74} y={28} draw={(g: PixiGraphics) => drawInfinity(g, 40, INK)} />
						{:else}
							<Text x={74} y={30} anchor={0.5} text={o} style={figure(28, INK)} />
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
							g.fill({ color: hover === 'start' ? MUSTARD : RELISH });
							g.stroke({ width: 3, color: INK });
						}}
					/>
					<!-- as wide as the plate allows: the longest is Hindi / Finnish -->
					<Text x={74} y={30} anchor={0.5} text={gameText('start')} style={caption(gameText('start').length > 7 ? 18 : 22, INK)} />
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
				<NineSlice key="ssBetBox" x={0} y={0} width={MENU.w} height={MENU.row * MENU_ROWS + 24} slice={PLATE_SLICE} k={POPUP_K} />
				{#each menuRows as row, i (row.k)}
					<Container
						y={12 + i * MENU.row}
						eventMode="static"
						cursor="pointer"
						onpointerover={over(row.k)}
						onpointerout={out}
						onpointerup={() => openModal(row.k)}
					>
						<Rectangle x={8} width={MENU.w - 16} height={MENU.row} alpha={hover === row.k ? 0.7 : 0.001} backgroundColor={MUSTARD} />
						<Sprite key={row.icon} anchor={0.5} x={46} y={MENU.row / 2} width={50} height={50} />
						<Text x={86} y={MENU.row / 2 + 1} anchor={{ x: 0, y: 0.5 }} text={row.label} style={caption(23, INK)} />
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
								<Graphics draw={(g: PixiGraphics) => drawSpeaker(g, 30)} />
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
