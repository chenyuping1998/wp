<script lang="ts">
	// THE BET BAR, v3: the connected console (collaborator yuping's "第三版",
	// Mummy Mayhem's MummyBar, origin/main f1f4992a), as Hypno Monkey runs it
	// (wp-hypno 71566881) — the buy tile, then one console holding the menu,
	// BALANCE (and WIN beside it while a win shows), the BET box over its level
	// track, the ▲/▼ steppers, Spin, and Auto Spin over Turbo. Geometry in
	// ./mummyBarGeometry.ts, shared with game/stageLayout.ts so the board and the
	// cast stand clear of exactly what is drawn here.
	//
	// Tunnel Teller (grey interim, 2026-11-27): the layout and behaviour are v3's
	// exactly (house rule D2); the dress is neutral grey until the art arrives -
	// grey console and ring plates (ttUi* placeholders), light glyph icons, the
	// dynamite placeholder on the buy tile. Hover lights a control's own plate,
	// never a white box (house rule 2026-10-01).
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
	// customLayout hook, so the game mounts this bar itself (ui/GameUI.svelte).
	import { Tween } from 'svelte/motion';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Graphics, Rectangle, Text, Sprite, getContextApp } from 'pixi-svelte';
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
	import { inkOffsetY } from 'components-ui-pixi/src/inkCenter';
	import type { Snippet } from 'svelte';

	import { getContext } from '../../game/context';
	import { everyFrame } from '../../game/frameLoop';
	import { GAME_FONT, NUMBER_FONT } from '../../game/fonts';
	import { copy } from '../../game/copy';
	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import { fx } from '../../game/stateFx.svelte';
	import { barGroup } from './mummyBarGeometry';
	import PaintedPlate from '../PaintedPlate.svelte';

	/** onroundspanel: GameUI takes the space-hold away while the rounds panel is up */
	const props: { gameName: Snippet; logo: Snippet; onroundspanel?: (open: boolean) => void } = $props();
	const context = getContext();
	const pixiApp = getContextApp();

	// ── palette: the game's print inks (game/uiTheme.ts 'print', the cards) ────
	const PAPER = 0xf2e6c8;
	const PAPER_DEEP = 0xd9c5a0;
	const INK = 0x1c1a18;
	const INK_SOFT = 0x623722;
	const RED = 0xb3402d;
	const MUSTARD = 0xd9a23a;
	const RELISH = 0xb3402d;
	const RELISH_DARK = 0x623722;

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
	const BAL_X = $derived(G.BAL_X);
	const BETBOX = $derived(G.BETBOX);
	const CHEV_X = $derived(G.CHEV_X);
	const CAP = $derived(G.CAPTION);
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
	const hideBuy = $derived(stateConfig.jurisdiction.disabledBuyFeature || (uiTheme.buyBonusHideInFreeSpins && stateUi.freeSpinCounterShow));
	const cannotAfford = $derived(!stateBetDerived.isBetCostAvailable());
	const explains = $derived(stateConfig.explainInsufficientBalance);

	let autoPanel = $state(false);
	// both pop-ups fade in over ~70 ms (the reference: three frames at 50 fps)
	let panelFade = $state(1);
	const fadeIn = () => {
		panelFade = 0;
		const t0 = performance.now();
		const tick = (now: number) => {
			panelFade = Math.max(0, Math.min(1, (now - t0) / 70));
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
	// the ring buttons' face under the cursor / a held press (the old bar's art)
	const ringKey = (k: string, on = false) =>
		pressed === k ? 'ttUiButtonPress' : on ? (hover === k ? 'ttUiButtonOnHover' : 'ttUiButtonOn') : hover === k ? 'ttUiButtonHover' : 'ttUiButton';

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
	// 12-07 (Tunnel "Poor bet UI bar", as Hairpin 12-03 / 12-06): WIN is always on the bar, at 0 between wins,
	// lit red while a win shows; BALANCE / WIN / BET captions 30 px (36 upright) where they were 21 / 20
	const showWin = $derived(stateBet.winBookEventAmount > 0);
	const winFigure = $derived(showWin ? winText : numberToCurrencyString(0));
	let balanceWidth = $state(150);
	let balanceLabelWidth = $state(0);
	let winWidth = $state(0);
	let winLabelWidth = $state(0);
	// WIN sits in the span between BALANCE and BET (G.WIN_X), pushed right past the wider of BALANCE's caption
	// and its amount when a long balance needs it: in a replay the amount is a dash and the template's WIN sat on
	// the caption (Pickle)
	const winX = $derived(Math.max(G.WIN_X, Math.max(balanceWidth, balanceLabelWidth) + 44));
	// "Labels overlapping on large amounts" has come back from certification
	// before: a nine-figure Gold Coin balance plus a win can outgrow the span up
	// to the bet box, so both shrink together when they would.
	const readoutRoom = $derived(BETBOX.x - 28 - BAL_X);
	const readoutScale = $derived(Math.min(1, readoutRoom / Math.max(1, winX + Math.max(winWidth, winLabelWidth))));

	// ── replay: the card's six rows stay on the console (engine self-check [174]) ──
	// ReplayIntro.svelte writes them to stateReplay.summary, but nothing read it: after the card only "BET $1.00" was
	// left (Deadwood Express was rejected for exactly that, 10-04; found again by Starboard's self-check 12-07). While
	// a replay is on screen they stand where BALANCE / WIN / BET stand, each caption and its figure on ONE line: the
	// console's paper is 88 units tall (80 upright), and two stacked lines per row came out under 6 px at 1000×452.
	// Three columns of two lines, the card's pairs (mode / base bet, cost multiplier / total cost, payout multiplier /
	// total win), on both tables: upright, three lines touched the timber. Each column is as wide as its own lines need
	// and they shrink together only when the span cannot hold them. Widths come from CanvasTextMetrics, not from a
	// rendered Text: pixi's text.width carries the Text's own scale (the [219] flip Starboard found).
	const replayRows = $derived(replay ? stateReplay.summary : []);
	const RS_CAP = 26;
	const RS_FIG = 30;
	const RS_GAP = 14;
	const RS_PAD = 16;
	const textWidth = (str: string, style: object) =>
		typeof document === 'undefined' ? 0 : CanvasTextMetrics.measureText(str, new TextStyle(style as never)).width;
	const RG = $derived.by(() => {
		const rows = replayRows;
		const n = rows.length;
		const cols = Math.max(1, Math.ceil(n / 2));
		const lines = 2;
		// column = pair, line = which of the pair
		const at = (i: number) => ({ c: Math.floor(i / 2), l: i % 2 });
		const need = rows.map((r) => textWidth(r.label.toUpperCase(), caption(RS_CAP, INK_SOFT)) + RS_GAP + textWidth(r.value, figure(RS_FIG, INK)));
		const colNeed = Array.from({ length: cols }, (_, c) => Math.max(0, ...rows.map((_, i) => (at(i).c === c ? need[i] : 0))) + RS_PAD * 2);
		const x0 = BAL_X - RS_PAD;
		const x1 = portrait ? PANEL.x + PANEL.w - 40 : SPIN.x - SPIN.r - 18;
		const span = x1 - x0;
		const total = colNeed.reduce((a, b) => a + b, 0);
		const scale = Math.min(1, span / Math.max(1, total));
		const spare = (span - total * scale) / cols;
		const colX: number[] = [];
		let x = x0;
		for (let c = 0; c < cols; c++) {
			colX.push(x);
			x += colNeed[c] * scale + spare;
		}
		colX.push(x1);
		// the paper runs MID −45 … MID +43 wide, about ±40 upright; the two lines sit evenly on it
		const pitch = portrait ? 40 : 44;
		const cells = rows.map((r, i) => {
			const { c, l } = at(i);
			return {
				x: colX[c] + RS_PAD * scale,
				y: MID - 1 + (l - (lines - 1) / 2) * pitch,
				w: (colX[c + 1] - colX[c] - RS_PAD * 2 * scale) / scale,
				label: r.label.toUpperCase(),
				value: r.value,
				win: r.tone === 'win',
			};
		});
		return { cells, scale, rules: colX.slice(1, -1) };
	});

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
		{ dir: 1 as const, y: MID - 28, dis: upDisabled, rep: upRepeat, k: 'up' },
		{ dir: -1 as const, y: MID + 28, dis: downDisabled, rep: downRepeat, k: 'down' },
	]);

	let betValueWidth = $state(100);
	// inside the plate's painted brass edges (~30 units a side), not the plate's full width
	const betValueScale = $derived(Math.min(1, (BETBOX.w - 60) / Math.max(1, betValueWidth)));
	let betLabelWidth = $state(60);
	const betLabelScale = $derived(Math.min(1, (BETBOX.w - 72) / Math.max(1, betLabelWidth)));
	// BUY BONUS on two lines (12-07: one line at 20 px read 5.9 px high on a phone); a name with no space stays one
	const buyLabel = $derived.by(() => {
		const t = i18nDerived.buyBonus().trim();
		const i = t.lastIndexOf(' ');
		return i > 0 ? `${t.slice(0, i)}\n${t.slice(i + 1)}` : t;
	});
	let buyLabelSize = $state({ w: 120, h: 66 });
	const buyLabelScale = $derived(Math.min(1, (BUY.w - 62) / Math.max(1, buyLabelSize.w), (BUY.h * 0.4) / Math.max(1, buyLabelSize.h)));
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
		stateModal.modal = { name: 'betAmountMenu' };
	};

	// ── buy tile (ButtonBuyBonus's rules) ──────────────────────────────────────
	const buyDisabled = $derived(!idle || stateConfig.jurisdiction.disabledBuyFeature);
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
	const autoDisabled = $derived(stateConfig.jurisdiction.disabledAutoplay || stateBet.isSpaceHold || (!idle && !autoRunning) || (cannotAfford && !explains));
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
		if (stateBet.isSpaceHold || stateConfig.jurisdiction.disabledTurbo) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateBetDerived.updateIsTurbo(!stateBet.isTurbo, { persistent: true });
	};
	$effect(() => {
		if (stateConfig.jurisdiction.disabledTurbo && stateBet.isTurbo) stateBetDerived.updateIsTurbo(false, { persistent: false });
		if (stateConfig.jurisdiction.disabledAutoplay) {
			stateBet.autoSpinsCounter = 0;
			autoPanel = false;
		}
	});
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
		{ k: 'gameRules' as const, label: i18nDerived.info(), icon: 'ttIconInfo' },
		{ k: 'payTable' as const, label: i18nDerived.payTable(), icon: 'ttIconPayTable' },
		{ k: 'settings' as const, label: i18nDerived.settings(), icon: 'ttIconSettings' },
	]);
	const writeVolume = (which: 'sfx' | 'music', v: number) => {
		if (which === 'sfx') stateSound.volumeValueSoundEffect = v;
		else stateSound.volumeValueMusic = v;
	};
	const setVolume = (which: 'sfx' | 'music', localX: number) =>
		writeVolume(which, Math.round(Math.max(0, Math.min(1, (localX - SLIDER.x0) / (SLIDER.x1 - SLIDER.x0))) * 100));
	// 12-08 (ported from Starboard Sweetheart's package QA): the speaker / note is a mute key. A tap drops that volume to
	// 0 (the icon takes its muted look), the next tap brings back the level it had (full if it was dragged to 0).
	const unmuted = { sfx: 100, music: 100 };
	const toggleMute = (which: 'sfx' | 'music', value: number) => {
		if (value > 0) {
			unmuted[which] = value;
			writeVolume(which, 0);
		} else writeVolume(which, unmuted[which] || 100);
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
	const caption = (size: number, fill: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill });
	const figure = (size: number, fill: number) => ({ fontFamily: NUMBER_FONT, fontWeight: '400' as const, fontSize: size, fill });



	// 12-13: ∞, the autoplay play wedge and the music quaver are painted (art/2026-12-13-icons-life); h / w of the cut art
	const INFINITY_ASPECT = 0.49;
	const PLAY_ASPECT = 1.125;
	const MUSIC_ASPECT = 1.31;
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
		<!-- ── buy tile (grey interim) ──────────────────────────────────────────── -->
		{#if !replay && !hideBuy}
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

				<!-- the painted buy plate: its own lit twin on hover, pressed sinks it a little (12-03: was a code-drawn
				     mustard square that greyed on hover and press, D4) -->
				<PaintedPlate key={hover === 'buy' && !buyDisabled ? 'ttUiBuyHover' : 'ttUiBuy'} centred width={BUY.w} height={BUY.h} border={0.42} tint={pressed === 'buy' ? 0xd8c8a8 : 0xffffff} />
				<!-- the dynamite placeholder: the buys open the BONUS (or an Assay Spin) -->
				<Sprite key="ttS" anchor={0.5} y={-BUY.h * 0.245} width={BUY.h * 0.36} height={BUY.h * 0.36} />
				<!-- the fit scale sits on a wrapper: pixi's text.width includes the Text's own scale, so a scaled Text
				     would report its shrunk width and the fit would only ever halve the overflow (12-07) -->
				<Container y={BUY.h * 0.115} scale={buyLabelScale}>
					<Text
						anchor={0.5}
						text={buyLabel}
						style={{ ...caption(31, INK), align: 'center' as const, lineHeight: 29 }}
						onresize={({ width, height }) => (buyLabelSize = { w: width, h: height })}
					/>
				</Container>
				{#if activation}
					<Container y={-BUY.h / 2 + 24}>
						<PaintedPlate key="ttUiBetBox" centred width={92} height={32} border={0.26} />
						<Text anchor={0.5} text="ON" style={caption(20, MUSTARD)} />
					</Container>
				{/if}
			</Container>
		{/if}

		<!-- ── console ────────────────────────────────────────────────────── -->
		<!-- the painted console: riveted timber round cream paper (12-03: was a code-drawn printed panel) -->
		<PaintedPlate key="ttUiConsole" x={PANEL.x} y={PANEL.y} width={PANEL.w} height={PANEL.h} border={0.62} />

		<!-- menu: the bars, the cross while the menu is open -->
		<Container
			x={MENU_X}
			y={MID}
			eventMode="static"
			cursor="pointer"
			onpointerover={over('menu')}
			onpointerout={out}
			onpointerup={pressMenu}
		>
			<Rectangle anchor={0.5} width={90} height={90} alpha={0.001} backgroundColor={0x000000} />
			<!-- hover / open: the key's own face lights (12-08, as Starboard Sweetheart: the hover plate laid behind it showed
			     a second brass ring; 12-03 that was a code-drawn mustard disc) -->
			<Sprite key={(stateUi.menuOpen ? 'ttIconMenuExit' : 'ttIconMenu') + (hover === 'menu' || stateUi.menuOpen ? 'Lit' : '')} anchor={0.5} width={74} height={74} />
		</Container>

		{#if replayRows.length}
			<!-- replay: the card's rows (mode, base bet, cost multiplier, total cost, payout multiplier, total win) -->
			<Container label="bar:replay-summary">
				<!-- 12-13: painted carved rules between the columns (were code lines) -->
				{#each RG.rules as x (x)}
					<Sprite key="ttUiRule" anchor={{ x: 0.5, y: 0 }} x={x} y={MID - (portrait ? 34 : 40)} width={4} height={portrait ? 66 : 78} alpha={0.45} />
				{/each}
				{#each RG.cells as cell, i (i)}
					<Container x={cell.x} y={cell.y} scale={RG.scale}>
						<Text anchor={{ x: 0, y: 0.5 }} text={cell.label} style={caption(RS_CAP, INK_SOFT)} />
						<Text x={cell.w} anchor={{ x: 1, y: 0.5 }} text={cell.value} style={figure(RS_FIG, cell.win ? RED : INK)} />
					</Container>
				{/each}
			</Container>
		{:else}
		<!-- balance, and the win beside it while one is showing -->
		<Container x={BAL_X} y={MID} scale={readoutScale}>
			<Text
				y={G.CAPTION_Y}
				anchor={{ x: 0, y: 0.5 }}
				text={i18nDerived.balance()}
				style={caption(CAP, INK_SOFT)}
				onresize={({ width }) => (balanceLabelWidth = width)}
			/>
			<Text
				y={14}
				anchor={{ x: 0, y: 0.5 }}
				text={replay ? '—' : balanceText}
				style={figure(40, INK)}
				onresize={({ width }) => (balanceWidth = width)}
			/>
			<!-- a thin ink rule between the two readouts, so WIN reads as its own field -->
			<Sprite key="ttUiRule" anchor={{ x: 0.5, y: 0 }} x={winX - 22} y={-46} width={4} height={86} alpha={0.45} />
			<Text
				x={winX}
				y={G.CAPTION_Y}
				anchor={{ x: 0, y: 0.5 }}
				text={i18nDerived.win()}
				style={caption(CAP, showWin ? RED : INK_SOFT)}
				onresize={({ width }) => (winLabelWidth = width)}
			/>
			<Text
				x={winX}
				y={14}
				anchor={{ x: 0, y: 0.5 }}
				text={winFigure}
				style={figure(40, showWin ? RED : INK)}
				onresize={({ width }) => (winWidth = width)}
			/>
		</Container>

		<!-- bet box: label, stake, level track — an ink stamp on the paper -->
		<Container
			x={BETBOX.x}
			y={BETBOX.y}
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
			<!-- the painted BET plate (lit twin while the amount changes) and its level trough with the ore-vein fill
			     (12-03: was a code-drawn ink box and bars) -->
			<PaintedPlate key={betLit ? 'ttUiBetBoxLit' : 'ttUiBetBox'} x={0} y={0} width={BETBOX.w} height={BETBOX.h} border={0.42} />
			<PaintedPlate key="ttUiTrough" x={12} y={BETBOX.h - 19} width={BETBOX.w - 24} height={11} border={0.09} />
			<PaintedPlate key="ttUiTroughFill" x={12} y={BETBOX.h - 19} width={Math.max(18, (BETBOX.w - 24) * levelFrac)} height={11} border={0.09} />
			<Container x={BETBOX.w / 2} y={27} scale={betLabelScale}>
				<Text
					anchor={0.5}
					text={i18nDerived.betAmount()}
					style={caption(CAP, betLit ? PAPER : MUSTARD)}
					onresize={({ width }) => (betLabelWidth = width)}
				/>
			</Container>
			<Container x={BETBOX.w / 2} y={64} scale={betValueScale}>
				<Text
					anchor={0.5}
					text={numberToCurrencyString(stateBetDerived.betCost())}
					style={figure(38, PAPER)}
					onresize={({ width }) => (betValueWidth = width)}
				/>
			</Container>
		</Container>
		{/if}

		<!-- stake up / down -->
		{#if !replay}
			{#each steppers as c (c.k)}
				<Container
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
					<Rectangle anchor={0.5} width={96} height={56} alpha={0.001} backgroundColor={0x000000} />
					<!-- the painted ± buttons (12-03: were code-drawn chevrons) -->
					<!-- 12-08: hover lights the key's own face (it only grew 54 -> 58 before) -->
					<Sprite key={(c.dir > 0 ? 'ttIconIncrease' : 'ttIconDecrease') + (hover === c.k && !c.dis ? 'Lit' : '')} anchor={0.5} width={54} height={54} tint={pressed === c.k ? 0xd8c8a8 : 0xffffff} alpha={c.dis ? 0.45 : 1} />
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
						if (stopping && stateConfig.jurisdiction.disabledSlamstop) return;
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
					<!-- while a big win is on screen Space is the big win's own skip (BigWin.svelte), not a stop that
					     would also end autoplay; Space-hold play keeps its key -->
					<!-- nor while the bar's menu is open (12-07: Space started a round behind it) -->
					<OnHotkey hotkey="Space" disabled={stateConfig.jurisdiction.disabledSpacebar || stateModal.modal !== null || stateUi.menuOpen || autoPanel || (cannotAfford && !explains) || (!!fx.bigWin && !stateBet.isSpaceHold)} onpress={press} />
					<!-- Engine [228]/[104] (as Rap Sheet v35, here since the v41 self-check 12-25): with the rounds panel open Space
					     only closes it - it used to start the preselected rounds. Clicking Spin still starts them: that is the
					     panel's own confirm. Kept after the hotkey above, or the press that closes the panel would also bet. -->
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
						<!-- the arrows only when Spin spins: a running count, Stop or the armed autoplay
						     sit alone on the plain disc (12-01: a plate over the arrows read as a smudge) -->
						{@const plain = autoRunning || stopping || autoPanel}
						<Sprite
							key={plain
								? pressed === 'spin' && !dis ? 'ttUiButtonPress' : hover === 'spin' && !dis ? 'ttUiButtonHover' : 'ttUiButton'
								: dis ? 'ttUiSpinDisabled' : pressed === 'spin' ? 'ttUiSpinPress' : hover === 'spin' ? 'ttUiSpinHover' : 'ttUiSpin'}
							anchor={0.5}
							width={SPIN.r * 2.08}
							height={SPIN.r * 2.08}
							alpha={plain && dis ? 0.6 : 1}
						/>
						{#if autoRunning}
							<!-- the rounds left, in ink on the disc's paper face -->
							{#if stateBet.autoSpinsCounter === Infinity}
								<!-- 12-13: painted ∞ (was a code-drawn lemniscate); red on hover like the other spin-face glyphs -->
								<Sprite key={hover === 'spin' ? 'ttUiInfinityRed' : 'ttUiInfinity'} anchor={0.5} y={SPIN_FACE_Y} width={SPIN.r * 0.8} height={SPIN.r * 0.8 * INFINITY_ASPECT} />
							{:else}
								{@const digits = String(stateBet.autoSpinsCounter).length}
								<Text
									y={SPIN_FACE_Y}
									anchor={0.5}
									text={String(stateBet.autoSpinsCounter)}
									style={figure(SPIN.r * (digits <= 2 ? 0.74 : digits === 3 ? 0.6 : 0.48), hover === 'spin' ? RED : INK)}
								/>
							{/if}
						{:else}
							{#if stopping}
								<!-- 12-11: the painted stop block (was a code-drawn round rect) -->
								<Sprite key="ttUiStopGlyph" anchor={0.5} y={SPIN_FACE_Y} width={SPIN.r * 0.6} height={SPIN.r * 0.6} alpha={dis ? 0.55 : 1} />
							{/if}
							{#if autoPanel && !stopping}
								<!-- autoplay armed: Spin now starts the run -->
								<!-- 12-13: the painted play wedge (was a code-drawn triangle), nudged right to sit optically centred -->
								<Sprite key="ttUiPlay" anchor={0.5} x={SPIN.r * 0.05} y={SPIN_FACE_Y} width={SPIN.r * 0.72} height={SPIN.r * 0.72 * PLAY_ASPECT} />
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
				<Sprite key={ringKey('auto', autoRunning || autoPanel)} anchor={0.5} width={RING} height={RING} />
				<Sprite key="ttIconAutoSpin" anchor={0.5} width={SMALL_ICON} height={SMALL_ICON} />
			</Container>
		{/if}
		<Container
			x={replay && !portrait ? G.AUTO.x : G.TURBO.x}
			y={replay && !portrait ? MID : G.TURBO.y}
			eventMode="static"
			cursor={stateConfig.jurisdiction.disabledTurbo ? 'default' : 'pointer'}
			alpha={stateConfig.jurisdiction.disabledTurbo ? 0.5 : 1}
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
			<Sprite key="ttIconTurbo" anchor={0.5} width={SMALL_ICON} height={SMALL_ICON} />
		</Container>

		<!-- ── autoplay rounds panel ──────────────────────────────────────── -->
		{#if autoPanel}
			{@const P = { w: 488, h: 288, ...(portrait ? { x: G.W / 2 - 244 * POP, y: G.SPIN.y - G.SPIN.r - 24 - 288 * POP } : G.AUTOPANEL) }}
			<Container x={P.x} y={P.y} scale={POP} eventMode="static" alpha={panelFade} onpointerup={(e) => e.stopPropagation()}>
				<PaintedPlate key="ttUiFrame" x={-10} y={-10} width={P.w + 20} height={P.h + 20} border={0.3} />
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
						<PaintedPlate key={sel ? 'ttUiOptOn' : hover === `r${o}` ? 'ttUiOptHover' : 'ttUiOpt'} x={0} y={0} width={148} height={56} border={0.34} />
						{#if o === '∞'}
							<Sprite key="ttUiInfinity" anchor={0.5} x={74} y={28} width={46} height={46 * INFINITY_ASPECT} />
						{:else}
							<!-- on the gold of the picked chip the thin ink figure read grey (v10): a size up and a thin paper
							     edge keep it ink and crisp (bold type keeps its counters open: no ink edge on ink type) -->
							<!-- 12-08: the figure's ink on the plate's centre (28; it sat 3-4.5 px low at y 30, measured) -->
							<Text x={74} y={28 - inkOffsetY(o, sel ? figure(31, INK) : figure(28, INK))} anchor={0.5} text={o} style={sel ? { ...figure(31, INK), stroke: { color: PAPER, width: 3, join: 'round' as const } } : figure(28, INK)} />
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
					<Sprite key={hover === 'start' ? 'ttPanelButtonHover' : 'ttPanelButton'} x={74} y={28} anchor={0.5} width={156} height={56} />
					<!-- 12-08: the caption's ink on the plate's centre (28) in every script: at y 30 it sat 1.5-2 px low in Latin and
					     3 px low in Arabic (inkOffsetY reads the face actually used, fallbacks included) -->
					<Text x={74} y={28 - inkOffsetY(copy('start'), caption(22, PAPER))} anchor={0.5} text={copy('start')} style={caption(22, PAPER)} />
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
				<!-- opaque painted frame (at 0.96 the board's symbols showed through, Hypno) -->
				<PaintedPlate key="ttUiFrame" x={-8} y={-8} width={MENU.w + 16} height={MENU.row * MENU_ROWS + 40} border={0.28} />
				{#each menuRows as row, i (row.k)}
					<Container
						y={12 + i * MENU.row}
						eventMode="static"
						cursor="pointer"
						onpointerover={over(row.k)}
						onpointerout={out}
						onpointerup={() => openModal(row.k)}
					>
						<Rectangle x={8} width={MENU.w - 16} height={MENU.row} alpha={0.001} backgroundColor={MUSTARD} />
						<PaintedPlate key="ttUiOptHover" x={14} y={4} width={MENU.w - 28} height={MENU.row - 8} border={0.3} visible={hover === row.k} />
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
							const x = e.getLocalPosition(e.currentTarget).x;
							if (x < SLIDER.x0 - 14) return toggleMute(sl.k, sl.value);
							dragging = sl.k;
							setVolume(sl.k, x);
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
								<!-- 12-08: the painted muted speaker at 0 (it always showed sound on) -->
								<Sprite key={sl.value > 0 ? 'ttIconSoundOn' : 'ttIconSoundOff'} anchor={0.5} width={40} height={40} />
							{:else}
								<!-- 12-13: the painted quaver, the speaker icon's own set (was code-drawn) -->
								<Sprite key="ttIconMusic" anchor={0.5} width={36 / MUSIC_ASPECT} height={36} alpha={sl.value > 0 ? 1 : 0.55} />
								<!-- muted: the speaker key's own painted cross over the note's lower right -->
								<Sprite key="ttGlyphMuteX" x={9} y={8} anchor={0.5} width={16} height={16} visible={sl.value === 0} />
							{/if}
						</Container>
						{@const knobX = SLIDER.x0 + ((SLIDER.x1 - SLIDER.x0) * sl.value) / 100}
						<!-- painted trough, ore-vein fill and a brass lamp for the knob (12-03: were code bars and a disc) -->
						<PaintedPlate key="ttUiTrough" x={SLIDER.x0} y={MENU.row / 2 - 7} width={SLIDER.x1 - SLIDER.x0} height={14} border={0.11} />
						<PaintedPlate key="ttUiTroughFill" x={SLIDER.x0} y={MENU.row / 2 - 7} width={Math.max(20, knobX - SLIDER.x0)} height={14} border={0.11} />
						<Sprite key="ttUiLampOn" anchor={0.5} x={knobX} y={MENU.row / 2} width={30} height={30} />
					</Container>
				{/each}
			</Container>
		</Container>
	</MainContainer>
	</Container>
{/if}
