<script lang="ts">
	// THE BET BAR, rebuilt after the floating console of the 2026-11-07 reference
	// capture (C:\Users\cheny\Videos\Captures\…08-15-56.mp4). Measured off that
	// capture at 1920x1020 with the game frame 960x540 inside it, so every number
	// below is "capture pixels x 2" in the standard 1920x1080 box:
	//
	//   buy tile      174 x 172, yellow #ff8a26, 6 black rim, 22 corner, left
	//   console       x 200..1528 of a 1528-wide group, 142 tall, 40 off the floor,
	//                 #172329 at 92%, 16 corner
	//   menu          three 68 x 10 bars at x 264
	//   balance       label (gold, 22) over value (white, 38) from x 324; the win
	//                 amount appears beside it in gold while a win is showing
	//   bet box       164 x 110 #111111, label / value / a level track under it
	//   up / down     56-wide chevrons at x 1152, 28 above / below the centre
	//   spin          r 96 white disc, 8 black rim, centre 1314 — overhangs the
	//                 console top and bottom
	//   auto / turbo  r 34 white discs stacked at x 1462
	//
	// Uses uiTheme.customLayout (components-ui-pixi): the package hands this
	// component the same snippets every built-in layout gets, and the shared
	// behaviour pieces (ButtonBetProvider, cycleTurbo, createBetRepeat,
	// markBetChanged) so the rules certification already settled — the
	// insufficient-balance message, the stake-change cooldown, stopping an
	// autoplay — are the package's, not re-derived here. Only the FACE is ours.
	//
	// Production mummy textures: design/source/mummy_delivery.
	import { GraphicsPath, Matrix } from 'pixi.js';
	import { BUY_ICON } from '../../game/buyIcon';
	import { Tween } from 'svelte/motion';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Graphics, Rectangle, Text, Sprite,getContextApp } from 'pixi-svelte';
	import type { Graphics as PixiGraphics,FederatedPointerEvent } from 'pixi.js';
	import {inlineBetAnchor} from '../../game/inlineBetAnchor.svelte';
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
	import { canOpenHostessPick, openHostessPick, HOSTESS_NAME, hostessPick } from '../../game/hostessPlay.svelte';
	import { BAR_FONT } from '../../game/fonts';

	const props: LayoutUiProps = $props();
	const context = getContext();
	const pixiApp=getContextApp();

	// ── palette (sampled from the capture) ─────────────────────────────────────
	const GOLD = 0xff8a26; // sodium orange (HOT LAP)
	const INK = 0x0b0c0e;
	const CONSOLE = 0x1b1e22; // asphalt console
	const BOX = 0x101215;
	const WHITE = 0xffffff;
	const POPUP = 0x24282e;
	const CELL = 0x0d0f11;
	// Nunito (static/fonts, OFL) — CJK labels fall through to the system's
	const FONT = BAR_FONT;

	// ── geometry (group units; the group's floor is the box floor) ─────────────
	//
	// WIDE is the reference measured. PORTRAIT is not a scaled copy of it: scaled
	// to a phone's width the small round buttons came out ~17 CSS px across, far
	// under a comfortable touch target, so on a tall box the console keeps the
	// bottom row (menu, balance, bet, stepper) and the round controls get a row
	// of their own above it, at sizes a thumb can hit.
	const Y = (y1080: number) => y1080 - 1080; // design y (1080 box) -> group y
	const WIDE = {
		W: 1528,
		BUY: { x: 0, y: Y(882), w: 174, h: 172, r: 8 },
		PANEL: { x: 200, y: Y(898), w: 1328, h: 142, r: 6 },
		MID: Y(969),
		MENU_X: 264,
		BAL_X: 324,
		HOSTESS: { x: 851, w: 130 },
		BETBOX: { x: 934, y: Y(914), w: 164, h: 110, r: 8 },
		CHEV_X: 1152,
		SPIN: { x: 1314, y: Y(969), r: 96 },
		AUTO: { x: 1462, y: Y(926) },
		TURBO: { x: 1462, y: Y(1008) },
		SMALL_R: 34,
		AUTOPANEL: { x: 1040, y: Y(594) },
		MENU_X0: 200,
	};
	const PORTRAIT = {
		W: 1040,
		BUY: { x: 30, y: -386, w: 156, h: 154, r: 8 },
		PANEL: { x: 0, y: -156, w: 1040, h: 132, r: 6 },
		MID: -90,
		MENU_X: 62,
		BAL_X: 120,
		HOSTESS: { x: 548, w: 138 },
		BETBOX: { x: 636, y: -146, w: 164, h: 110, r: 8 },
		CHEV_X: 860,
		SPIN: { x: 520, y: -309, r: 122 },
		AUTO: { x: 800, y: -309 },
		TURBO: { x: 952, y: -309 },
		SMALL_R: 50,
		AUTOPANEL: { x: 276, y: -760 },
		MENU_X0: 0,
	};
	const box = $derived(context.stateLayoutDerived.mainLayoutStandard());
	const portrait = $derived(box.height > box.width);
	const G = $derived(portrait ? PORTRAIT : WIDE);
	const s = $derived(Math.min(1, (box.width - 32) / G.W));
	const gx = $derived(box.width / 2 - (G.W / 2) * s);
	const gy = $derived(box.height - (portrait ? 16 : 0));

	const BUY = $derived(G.BUY);
	const PANEL = $derived(G.PANEL);
	const MID = $derived(G.MID);
	const MENU_X = $derived(G.MENU_X);
	const BAL_X = $derived(G.BAL_X);
	const BETBOX = $derived(G.BETBOX);
	const CHEV_X = $derived(G.CHEV_X);
	const SPIN = $derived(G.SPIN);
	const SMALL_R = $derived(G.SMALL_R);
	// touch targets reach past the drawn disc: ~44 CSS px on a phone either way
	const HIT_R = $derived(SMALL_R + 18);

	// ── state that decides how everything looks ───────────────────────────────
	const idle = $derived(context.stateXstateDerived.isIdle());
	const autoRunning = $derived(stateBetDerived.hasAutoBetCounter());
	const replay = $derived(stateReplay.enabled);
	const activation = $derived(stateBetDerived.activeBetMode()?.type === 'activate');
	const hideBuy = $derived(uiTheme.buyBonusHideInFreeSpins && stateUi.freeSpinCounterShow);
	const cannotAfford = $derived(!stateBetDerived.isBetCostAvailable());
	const explains = $derived(stateConfig.explainInsufficientBalance);

	let autoPanel = $state(false);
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
	// the run's size, for the pill under the count while autoplay runs
	let autoRunSize = $state('');
	let hover = $state<string | null>(null);
	// the control under a finger or a held mouse button: drawn a step smaller
	let pressed = $state<string | null>(null);
	const down = (k: string) => () => (pressed = k);
	const up = () => (pressed = null);
	// The reference never scales a control on hover or press — every feedback is
	// a colour or a state change (50 fps frame study of the capture, 2026-11-07).
	// Kept as a function so every control stays wired the same way.
	const look = (_k: string, _dis = false) => 1;
	// small round buttons: white idle, light grey under the cursor, a dark flash
	// for the ~0.1 s the press is held, then whatever state the press set
	const SMALL_IDLE = 0xffffff;
	const SMALL_HOVER = 0xe4e4e4;
	const SMALL_PRESS = 0x4a4a4a;
	const SMALL_PRESS_ICON = 0x7a3a10;
	const SPIN_GREY = 0x6f6f6f;
	const over = (k: string) => (e: { pointerType?: string }) => {
		if (e.pointerType !== 'touch') hover = k;
	};
	const out = () => (hover = null);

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
	const winText = $derived(
		bookEventAmountToCountUpString(winTween.current, stateBet.winBookEventAmount),
	);
	const showWin = $derived(stateBet.winBookEventAmount > 0);
	let balanceWidth = $state(150);
	let winWidth = $state(0);
	// Certification has sent back "labels overlapping on large amounts" before: a
	// nine-figure Gold Coin balance plus a win can outgrow the span up to the bet
	// box, so both shrink together when they would.
	const readoutRoom = $derived((replay ? BETBOX.x : G.HOSTESS.x - G.HOSTESS.w / 2) - 22 - BAL_X);
	const readoutScale = $derived(
		Math.min(
			1,
			readoutRoom /
				Math.max(
					1,
					replay
						? winWidth
						: balanceWidth + (stateBet.winBookEventAmount > 0 ? 26 + winWidth : 0),
				),
		),
	);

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
		context.eventEmitter.broadcast({ type: 'soundBet' });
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

	// The feature menu provides its own balance and amount controls.
	const buyMenuOpen = $derived(stateModal.modal?.name === 'buyBonus');
	const barFade = new Tween(1, { duration: 120 });
	$effect(() => {
		barFade.set(buyMenuOpen ? 0 : 1);
	});

	let betValueWidth = $state(100);
	const betValueScale = $derived(Math.min(1, (BETBOX.w - 18) / Math.max(1, betValueWidth)));

	const openBetMenu = (event:FederatedPointerEvent) => {
		if (!idle || replay) return;
		autoPanel=false;
		stateUi.menuOpen=false;
		const target=event.currentTarget;
		inlineBetAnchor.measure=()=>{const bounds=target.getBounds(),app=pixiApp.stateApp.pixiApplication!,canvas=app.canvas.getBoundingClientRect(),sx=canvas.width/app.screen.width,sy=canvas.height/app.screen.height;return{left:canvas.left+bounds.x*sx,top:canvas.top+bounds.y*sy,width:bounds.width*sx,height:bounds.height*sy};};
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateModal.modal = { name: 'betAmountMenu' };
	};

	// ── buy tile (ButtonBuyBonus's rules) ──────────────────────────────────────
	// the tile's face colour, which the glyph's cut-outs also take
	const buyTileFill = $derived(activation ? 0xc2561a : GOLD);
	const buyDisabled = $derived(!idle);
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
	const autoDisabled = $derived(stateBet.isSpaceHold || (!idle && !autoRunning) || (cannotAfford && !explains));
	const pressAuto = () => {
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		if (autoRunning) {
			stateBet.autoSpinsCounter = 0;
			return;
		}
		if (autoDisabled) return;
		stateUi.menuOpen=false;
		autoPanel = !autoPanel;
		if (autoPanel) fadeIn();
	};
	const pickRounds = (o: AutoSpinsText) => {
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateUi.autoSpinsText = o;
	};
	const changeHostess = () => {
		if (!openHostessPick(idle)) return;
		autoPanel = false;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};
	const canSwitchHostess = $derived(canOpenHostessPick(idle));
	const choosingHostess = $derived(!hostessPick.picked || hostessPick.open);
	const startAuto = () => {
		if (!idle || replay || autoDisabled || choosingHostess) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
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
		if (!idle || choosingHostess) autoPanel = false;
	});

	// ── turbo (ButtonTurbo's rules) ────────────────────────────────────────────
	const pressTurbo = () => {
		if (stateBet.isSpaceHold) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		cycleTurbo();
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
	const MENU = $derived({ x: G.MENU_X0, w: 380, row: 70 });
	const MENU_ROWS = 5;
	const menuTop = $derived(PANEL.y - 16 - MENU.row * MENU_ROWS - 24);
	// volume sliders: drag along the track, 0..100
	let dragging = $state<'sfx' | 'music' | null>(null);
	const SLIDER = { x0: 96, x1: 340 };
	const sliders = $derived([
		{ k: 'sfx' as const, glyph: '🔊', value: stateSound.volumeValueSoundEffect },
		{ k: 'music' as const, glyph: '♪', value: stateSound.volumeValueMusic },
	]);
	const menuRows = $derived([
		{ k: 'gameRules' as const, label: i18nDerived.info(), glyph: 'i' },
		{ k: 'payTable' as const, label: i18nDerived.payTable(), glyph: '≡' },
		{ k: 'settings' as const, label: i18nDerived.settings(), glyph: '⚙' },
	]);
	// Stake review 2026-11: "the music continues to play even after it has been
	// disabled". The slider only tracked the pointer while it stayed over its row,
	// so a quick flick to the left stopped at 5–10 instead of 0 and the music kept
	// playing quietly. Now: the drag follows the pointer anywhere (globalpointermove),
	// the bottom few percent snap to a true 0, and tapping the icon is an explicit
	// on/off that remembers the level it switches back to.
	const SNAP_TO_OFF = 4;
	const lastOn = { sfx: 75, music: 75 };
	const setLevel = (which: 'sfx' | 'music', v: number) => {
		if (v > 0) lastOn[which] = v;
		if (which === 'sfx') stateSound.volumeValueSoundEffect = v;
		else stateSound.volumeValueMusic = v;
	};
	const setVolume = (which: 'sfx' | 'music', localX: number) => {
		const v = Math.round(Math.max(0, Math.min(1, (localX - SLIDER.x0) / (SLIDER.x1 - SLIDER.x0))) * 100);
		setLevel(which, v <= SNAP_TO_OFF ? 0 : v);
	};
	const toggleMute = (which: 'sfx' | 'music', current: number) => {
		setLevel(which, current > 0 ? 0 : lastOn[which] || 75);
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
	};

	// ── spin icon rotation: turns while the reels run, rests upright after ────
	let spinAngle = $state(0);
	// the reels run whenever the machine is not idle (ButtonBetProvider's stop_* keys)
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
	const text = (size: number, fill: number, weight = '800') => ({
		fontFamily: FONT,
		fontWeight: weight as '800',
		fontSize: size,
		fill,
	});

	// ── icons, redrawn off the reference at 5-8x zoom (2026-11-07) ────────────

	// A chevron at a right angle with round caps: the reference's arms meet at
	// ~90°, not the shallow 55° first drawn.
	const drawChevron = (g: PixiGraphics, up: boolean, color: number) => {
		g.clear();
		const w = 22;
		const h = 20 * (up ? -1 : 1);
		g.moveTo(-w, -h / 2);
		g.lineTo(0, h / 2);
		g.lineTo(w, -h / 2);
		g.stroke({ width: 11, color, cap: 'round', join: 'round' });
	};

	// One arrow of the refresh mark: a crescent that is a hairline at its tail and
	// thickens towards a broad triangular head. Angles in radians, screen
	// convention (y down); a0 -> a1 runs anticlockwise on screen (a1 < a0).
	const crescent = (g: PixiGraphics, r: number, a0: number, a1: number, wMax: number, color: number) => {
		const N = 28;
		const outer: number[] = [];
		const inner: number[] = [];
		for (let i = 0; i <= N; i++) {
			const k = i / N;
			const a = a0 + (a1 - a0) * k;
			// tail -> head: 7% of the max at the tail, full width at the head
			const w = wMax * (0.07 + 0.93 * Math.pow(k, 0.6));
			outer.push(Math.cos(a) * (r + w / 2), Math.sin(a) * (r + w / 2));
			inner.unshift(Math.sin(a) * (r - w / 2));
			inner.unshift(Math.cos(a) * (r - w / 2));
		}
		g.poly([...outer, ...inner]);
		g.fill({ color });
		// head: a wide triangle whose base straddles the arc at a1 and whose tip
		// runs on along the circle
		const span = wMax * 0.92;
		const tipA = a1 - (wMax * 1.45) / r;
		g.poly([
			Math.cos(a1) * (r + span), Math.sin(a1) * (r + span),
			Math.cos(a1) * (r - span), Math.sin(a1) * (r - span),
			Math.cos(tipA) * r, Math.sin(tipA) * r,
		]);
		g.fill({ color });
	};

	// The refresh mark: two anticlockwise crescents, the top one from 2 o'clock
	// over the top to a head at half past 9, the bottom one from 8 under the
	// bottom to a head at half past 3 (matched to the reference at 8x zoom). `play`
	// adds the centred triangle shown while autoplay is armed.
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

	// Autoplay: the same refresh mark at the small button's size, with the play
	// triangle always in it.
	const drawAutoIcon = (g: PixiGraphics, r: number, color: number) => drawSpinIcon(g, r, color, true);

	// Production mummy textures: design/source/mummy_delivery.
	// The buy tile's theme glyph (src/game/buyIcon.ts, 100 units = `size`): ink
	// shapes, and 'tile' shapes cut back out in the tile's own colour, so the
	// glyph reads as one black stamp with holes. Same shapes as ui/BarIcon.svelte.
	const drawBuyIcon = (g: PixiGraphics, size: number, color: number, tileColor: number) => {
		g.clear();
		const k = size / 100;
		const m = new Matrix().scale(k, k);
		for (const sh of BUY_ICON) {
			const c = sh.fill === 'ink' ? color : tileColor;
			if ('c' in sh) {
				g.circle(sh.c[0] * k, sh.c[1] * k, sh.c[2] * k);
				g.fill({ color: c });
			} else if ('s' in sh) {
				g.path(new GraphicsPath(sh.s).transform(m));
				g.stroke({ width: sh.w * k, color: c, cap: 'round', join: 'round' });
			} else {
				g.path(new GraphicsPath(sh.d).transform(m));
				g.fill({ color: c });
			}
		}
	};

	// Clock + title are drawn in canvas pixels, so on the 400x225 pop-out they ran over the reels: keep them inside
	// the strip left of the board (about a fifth of the width; the pair is ~170 px at full size).
	const nameScale = $derived(Math.min(1, (context.stateLayoutDerived.canvasSizes().width * 0.2) / 170));
</script>

<Container x={Math.max(20, context.stateLayoutDerived.canvasSizes().width * .073)} y={portrait ? 10 : 10 * nameScale} scale={portrait ? 1 : nameScale}>
	{@render props.gameName()}
</Container>

<OnHotkey
	hotkey="Escape"
	disabled={!stateUi.menuOpen && !autoPanel}
	onpress={() => {
		stateUi.menuOpen = false;
		autoPanel = false;
	}}
/>

<!-- a click anywhere else closes the menu / autoplay panel -->
{#if stateUi.menuOpen || autoPanel}
	<Rectangle
		zIndex={1}
		eventMode="static"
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
{/if}

<Container zIndex={2}>
<MainContainer standard>
	<Container x={gx} y={gy} scale={s} alpha={barFade.current} visible={barFade.current > 0.01}>
		<!-- ── buy tile ───────────────────────────────────────────────────── -->
		{#if !replay && !hideBuy}
			<Container
				x={BUY.x + BUY.w / 2}
				y={BUY.y + BUY.h / 2}
				eventMode="static"
				cursor={buyDisabled ? 'default' : 'pointer'}
				alpha={buyDisabled ? 0.45 : 1}
				scale={look('buy', buyDisabled)}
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
								g.fill({ color: GOLD, alpha: 0.09 });
							}
						}}
					/>
				{/if}
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						g.roundRect(-BUY.w / 2, -BUY.h / 2, BUY.w, BUY.h, BUY.r);
						g.fill({ color: buyTileFill });
						g.stroke({ width: 6, color: INK });
						g.roundRect(-BUY.w / 2 + 9, -BUY.h / 2 + 9, BUY.w - 18, BUY.h - 18, BUY.r - 8);
						g.stroke({ width: 2, color: INK, alpha: 0.35 });
					}}
				/>
				<Graphics draw={(g: PixiGraphics) => drawBuyIcon(g, BUY.h * 0.72, INK, buyTileFill)} />
				{#if activation}
					<!-- an activation is running: the tile turns it off -->
					<Container y={BUY.h / 2 - 22}>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								g.roundRect(-44, -15, 88, 30, 15);
								g.fill({ color: INK });
							}}
						/>
						<Text anchor={0.5} text="ON" style={text(20, GOLD)} />
					</Container>
				{/if}
			</Container>
		{/if}

		<!-- ── console ────────────────────────────────────────────────────── -->
		<Graphics
			draw={(g: PixiGraphics) => {
				g.clear();
				g.roundRect(PANEL.x, PANEL.y, PANEL.w, PANEL.h, PANEL.r);
				g.fill({ color: CONSOLE, alpha: 0.92 });
				g.stroke({ width: 2, color: 0x4a515a, alpha: 0.9 });
			}}
		/>

		<!-- menu: three bars, an X while the menu is open -->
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
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					const c = hover === 'menu' ? GOLD : 0xe8e8e8;
					if (stateUi.menuOpen) {
						g.moveTo(-26, -26);
						g.lineTo(26, 26);
						g.moveTo(26, -26);
						g.lineTo(-26, 26);
						g.stroke({ width: 11, color: c, cap: 'round' });
						return;
					}
					for (const y of [-22, 0, 22]) g.roundRect(-34, y - 5, 68, 10, 5);
					g.fill({ color: c });
				}}
			/>
		</Container>

		<!-- balance, and the win beside it while one is showing -->
		<!-- A replay has no balance: Stake review 2026-11 asked for it to be gone,
		     not dashed out, so the label goes too and the win takes its place. -->
		<Container x={BAL_X} y={MID} scale={readoutScale}>
			{#if !replay}
				<Text y={-26} anchor={{ x: 0, y: 0.5 }} text={i18nDerived.balance()} style={text(22, GOLD, '700')} />
				<Text
					y={12}
					anchor={{ x: 0, y: 0.5 }}
					text={balanceText}
					style={text(38, WHITE)}
					onresize={({ width }) => (balanceWidth = width)}
				/>
			{/if}
			{#if showWin}
				<Text x={replay ? 0 : balanceWidth + 26} y={-26} anchor={{ x: 0, y: 0.5 }} text={i18nDerived.win()} style={text(22, GOLD, '700')} />
				<Text
					x={replay ? 0 : balanceWidth + 26}
					y={12}
					anchor={{ x: 0, y: 0.5 }}
					text={winText}
					style={text(38, GOLD)}
					onresize={({ width }) => (winWidth = width)}
				/>
			{/if}
		</Container>

		{#if !replay}
			<Container x={G.HOSTESS.x} y={MID} eventMode={canSwitchHostess ? 'static' : 'none'}
				cursor={canSwitchHostess ? 'pointer' : 'default'} alpha={canSwitchHostess ? 1 : .5}
				onpointerover={over('hostess')} onpointerout={out} onpointertap={changeHostess}>
				<Graphics draw={(g: PixiGraphics) => {
					g.clear();
					g.rect(-G.HOSTESS.w / 2, -61, G.HOSTESS.w, 122).fill({ color: INK, alpha: .001 });
					g.roundRect(-G.HOSTESS.w / 2, -40, G.HOSTESS.w, 80, 5)
						.fill({ color: hover === 'hostess' && canSwitchHostess ? 0x2f353c : BOX })
						.stroke({ width: 2, color: 0x7a828b });
				}} />
				<Text y={-14} anchor={.5} text="CHANGE" style={text(17, GOLD)} />
				<Text y={13} anchor={.5} text={HOSTESS_NAME[context.stateGame.hostess]} style={text(21, WHITE)} />
			</Container>
		{/if}

		<!-- bet box: label, stake, level track -->
		<Container
			x={BETBOX.x}
			y={BETBOX.y}
			eventMode="static"
			cursor={idle && !replay ? 'pointer' : 'default'}
			alpha={idle || autoRunning ? 1 : 0.55}
			onpointerover={over('bet')}
			onpointerout={() => {out();up();}}
			onpointerdown={down('bet')}
			onpointerupoutside={up}
			onpointerup={(e) => {up();openBetMenu(e);}}
		>
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					g.roundRect(0, 0, BETBOX.w, BETBOX.h, BETBOX.r);
					g.fill({ color: idle&&!replay&&(hover==='bet'||pressed==='bet') ? WHITE : BOX });
					// level track
					const tx = 0;
					const tw = BETBOX.w;
					g.roundRect(tx, BETBOX.h - 9, tw, 7, 3.5);
					g.fill({ color: 0x2a2a2a });
					g.roundRect(tx, BETBOX.h - 9, Math.max(14, tw * levelFrac), 7, 3.5);
					g.fill({ color: idle&&!replay&&(hover==='bet'||pressed==='bet') ? INK : WHITE });
				}}
			/>
			<Text x={BETBOX.w / 2} y={28} anchor={0.5} text={i18nDerived.betAmount()} style={text(22, idle&&!replay&&(hover==='bet'||pressed==='bet')?INK:GOLD, '700')} />
			<Text
				x={BETBOX.w / 2}
				y={64}
				anchor={0.5}
				scale={betValueScale}
				text={numberToCurrencyString(stateBetDerived.betCost())}
				style={text(36, idle&&!replay&&(hover==='bet'||pressed==='bet')?INK:WHITE)}
				onresize={({ width }) => (betValueWidth = width)}
			/>
		</Container>

		<!-- stake up / down -->
		{#if !replay}
			{#each steppers as c (c.k)}
				<Container
					x={CHEV_X}
					y={c.y}
					eventMode="static"
					cursor={c.dis ? 'default' : 'pointer'}
					alpha={c.dis ? 0.35 : 1}
					scale={look(c.k, c.dis)}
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
					<Graphics draw={(g: PixiGraphics) => drawChevron(g, c.dir > 0, hover === c.k && !c.dis ? GOLD : WHITE)} />
				</Container>
			{/each}
		{/if}

		<!-- ── spin ───────────────────────────────────────────────────────── -->
		{#if replay}
			<Container x={SPIN.x} y={SPIN.y} scale={0.9}>
				<ButtonReplay anchor={0.5} />
			</Container>
		{:else}
			<ButtonBetProvider>
				{#snippet children({ key, onpress })}
					{@const stopping = key === 'stop_default' || key === 'stop_disabled'}
					{@const dis = key === 'spin_disabled' || key === 'stop_disabled'}
					{@const press = () => {
						if (context.stateGame.entryReady === false || choosingHostess) return;
						if (autoPanel && idle) {
							startAuto();
							return;
						}
						if (cannotAfford && explains && idle) {
							context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
							stateModal.modal = { name: 'message', message: 'insufficientFunds' };
							return;
						}
						onpress();
					}}
					<OnHotkey hotkey="Space" disabled={context.stateGame.entryReady === false || choosingHostess || stateModal.modal !== null || (cannotAfford && !explains)} onpress={press} />
					<Container
						x={SPIN.x}
						y={SPIN.y}
						eventMode="static"
						cursor={dis ? 'default' : 'pointer'}
						scale={look('spin', dis)}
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
								g.fill({ color: WHITE });
								g.stroke({ width: 8, color: INK });
							}}
						/>
						{#if autoRunning}
							<Graphics
								draw={(g: PixiGraphics) => {
									g.clear();
									const q = SPIN.r * 0.62;
									g.roundRect(-q, -q, q * 2, q * 2, SPIN.r * 0.16);
									g.fill({ color: hover === 'spin' ? GOLD : INK });
									g.roundRect(-SPIN.r * 0.34, SPIN.r * 0.7, SPIN.r * 0.68, SPIN.r * 0.34, SPIN.r * 0.17);
									g.fill({ color: INK });
								}}
							/>
							<Text
								anchor={0.5}
								text={stateBet.autoSpinsCounter === Infinity ? '∞' : String(stateBet.autoSpinsCounter)}
								style={text(stateBet.autoSpinsCounter > 99 ? SPIN.r * 0.4 : SPIN.r * 0.52, hover === 'spin' ? INK : WHITE, '900')}
							/>
							<Text
								y={SPIN.r * 0.87}
								anchor={0.5}
								text={autoRunSize}
								style={text(SPIN.r * 0.22, WHITE, '900')}
							/>
						{:else}
							<Container rotation={spinAngle}>
								<Graphics
									draw={(g: PixiGraphics) =>
										drawSpinIcon(
											g,
											SPIN.r * 0.54,
											stopping || dis ? SPIN_GREY : hover === 'spin' ? GOLD : INK,
											autoPanel && !stopping,
										)}
								/>
							</Container>
						{/if}
					</Container>
				{/snippet}
			</ButtonBetProvider>
		{/if}

		<!-- ── autoplay + turbo ───────────────────────────────────────────── -->
		{#if !replay}
			<Container
				x={G.AUTO.x}
				y={G.AUTO.y}
				eventMode="static"
				cursor={autoDisabled && !autoRunning ? 'default' : 'pointer'}
				alpha={autoDisabled && !autoRunning ? 0.45 : 1}
				scale={look('auto', autoDisabled && !autoRunning)}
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
						g.circle(0, 0, HIT_R);
						g.fill({ color: 0x000000, alpha: 0.001 });
						g.circle(0, 0, SMALL_R);
						g.fill({
							color: pressed === 'auto' ? SMALL_PRESS : autoRunning ? 0xbdbdbd : hover === 'auto' ? SMALL_HOVER : SMALL_IDLE,
						});
						g.stroke({ width: 5, color: INK });
					}}
				/>
				<Graphics draw={(g: PixiGraphics) => drawAutoIcon(g, SMALL_R * 0.5, pressed === 'auto' ? SMALL_PRESS_ICON : autoRunning ? 0x6f6f6f : INK)} />
			</Container>
		{/if}
		<Container
			x={replay && !portrait ? G.AUTO.x : G.TURBO.x}
			y={replay && !portrait ? MID : G.TURBO.y}
			eventMode="static"
			cursor="pointer"
			scale={look('turbo')}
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
					g.circle(0, 0, HIT_R);
					g.fill({ color: 0x000000, alpha: 0.001 });
					g.circle(0, 0, SMALL_R);
					if (pressed === 'turbo') {
						g.fill({ color: SMALL_PRESS });
						g.stroke({ width: 5, color: 0x7a3a10 });
					} else if (stateBet.isTurbo) {
						g.fill({ color: INK });
						g.stroke({ width: 5, color: GOLD });
					} else {
						g.fill({ color: hover === 'turbo' ? SMALL_HOVER : SMALL_IDLE });
						g.stroke({ width: 5, color: INK });
					}
				}}
			/>
			<Graphics
				draw={(g: PixiGraphics) =>
					drawBolt(g, SMALL_R * 0.6, pressed === 'turbo' ? SMALL_PRESS_ICON : stateBet.isTurbo ? GOLD : INK)}
			/>
			{#if stateBet.isTurbo && uiTheme.turboTiers > 1 && stateBet.turboLevel > 1}
				<Text x={SMALL_R * 0.55} y={SMALL_R * 0.55} anchor={0.5} text="2" style={text(18, INK, '900')} />
			{/if}
		</Container>

		<!-- ── autoplay rounds panel ──────────────────────────────────────── -->
		{#if autoPanel}
			{@const P = { ...G.AUTOPANEL, w: 488, h: 288 }}
			<Container x={P.x} y={P.y} eventMode="static" alpha={panelFade} onpointerup={(e)=>e.stopPropagation()}>
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						g.roundRect(0, 0, P.w, P.h, 12);
						g.fill({ color: POPUP, alpha: 0.96 });
					}}
				/>
				<Text x={P.w / 2} y={30} anchor={0.5} text={i18nDerived.autoSpin()} style={text(26, WHITE)} />
				<Text x={P.w / 2} y={58} anchor={0.5} text={stateI18nDerived.translate('ROUNDS')} style={text(18, 0xb8b8b8, '600')} />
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
						onpointertap={(e) => {e.stopPropagation();pickRounds(o);}}
					>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								g.roundRect(0, 0, 148, 56, 8);
								g.fill({ color: sel ? GOLD : hover === `r${o}` ? 0x2a2f36 : CELL });
							}}
						/>
						<Text x={74} y={28} anchor={0.5} text={o} style={text(22, sel ? INK : WHITE)} />
					</Container>
				{/each}
				<Container x={328} y={216} eventMode="static" cursor="pointer" onpointertap={(e)=>{e.stopPropagation();startAuto();}}>
					<Rectangle width={148} height={56} backgroundColor={GOLD}/>
					<Text x={74} y={28} anchor={.5} text="START" style={text(22,INK)}/>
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
			<Container x={MENU.x} y={menuTop} eventMode="static" alpha={panelFade}>
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						g.roundRect(0, 0, MENU.w, MENU.row * MENU_ROWS + 24, 12);
						g.fill({ color: CONSOLE, alpha: 0.96 });
						g.stroke({ width: 2, color: 0x4a515a });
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
						<Rectangle width={MENU.w} height={MENU.row} alpha={hover === row.k ? 0.08 : 0.001} backgroundColor={WHITE} />
						<Text x={44} y={MENU.row / 2} anchor={0.5} text={row.glyph} style={text(28, WHITE)} />
						<Text x={86} y={MENU.row / 2} anchor={{ x: 0, y: 0.5 }} text={row.label} style={text(24, hover === row.k ? GOLD : WHITE, '700')} />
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
							// the icon column is an on/off switch, the track is the level
							if (x < SLIDER.x0 - 16) {
								toggleMute(sl.k, sl.value);
								return;
							}
							dragging = sl.k;
							setVolume(sl.k, x);
							context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
						}}
						onglobalpointermove={(e) => {
							if (dragging === sl.k) setVolume(sl.k, e.getLocalPosition(e.currentTarget).x);
						}}
						onpointerup={() => (dragging = null)}
						onpointerupoutside={() => (dragging = null)}
					>
						<Rectangle width={MENU.w} height={MENU.row} alpha={0.001} backgroundColor={WHITE} />
						<Text x={44} y={MENU.row / 2} anchor={0.5} text={sl.glyph} style={text(24, WHITE)} alpha={sl.value > 0 ? 1 : 0.45} />
						{#if sl.value === 0}
							<!-- strike-through: the switch reads OFF at a glance -->
							<Graphics
								draw={(g: PixiGraphics) => {
									g.clear();
									g.moveTo(28, MENU.row / 2 + 14);
									g.lineTo(60, MENU.row / 2 - 14);
									g.stroke({ width: 4, color: GOLD, cap: 'round' });
								}}
							/>
						{/if}
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								const y = MENU.row / 2;
								g.roundRect(SLIDER.x0, y - 4, SLIDER.x1 - SLIDER.x0, 8, 4);
								g.fill({ color: 0x3c424b });
								const x = SLIDER.x0 + ((SLIDER.x1 - SLIDER.x0) * sl.value) / 100;
								g.roundRect(SLIDER.x0, y - 4, x - SLIDER.x0, 8, 4);
								g.fill({ color: WHITE });
								g.circle(x, y, 13);
								g.fill({ color: WHITE });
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
