<script lang="ts">
	// THE BET BAR, VERSION 5 — "glass": v4's split layout on clear glass
	// (design approved 2026-12-26, after Trench Diver's bar; own icons).
	//
	//   LEFT CORNER    round-cornered buy tile, small menu button above it,
	//                  BALANCE underneath
	//   RIGHT CORNER   spin tile, autoplay over turbo beside it, − BET +
	//                  underneath
	//   CENTRE         WIN at the foot (portrait: between the two tiles)
	//
	// The two tiles lean in perspective towards the middle of the screen. No
	// plates behind the readouts: a soft corner shade (the scrim) and a text
	// shadow keep them readable on bright scenes. White on glass everywhere, plus
	// ONE accent per game (src/game/glassBar.ts). Feedback is colour only, as v3/v4.
	//
	// Behaviour (stakes, autoplay, turbo, replay, volume, menu) is v4's, taken
	// from Volt Monster's reviewed copy.
	//
	// TEMPLATE source: wp/tools/ui-bar-v5 (README.md there).
	import { FillGradient, GraphicsPath, Matrix, Texture } from 'pixi.js';
	import { BUY_ICON } from '../../game/buyIcon';
	import { GLASS_BAR } from '../../game/glassBar';
	import { Tween } from 'svelte/motion';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { BaseSprite, Container, Graphics, Rectangle, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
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
	import { BAR_FONT } from '../../game/fonts';
	import BetMenuAnchor from './BetMenuAnchor.svelte';

	const props: LayoutUiProps = $props();
	const context = getContext();

	// ── palette ────────────────────────────────────────────────────────────────
	const ACCENT = parseInt(GLASS_BAR.accent.slice(1), 16);
	const PANEL = parseInt(GLASS_BAR.panel.slice(1), 16);
	const WHITE = 0xffffff;
	const GLASS = 0x04070b;
	const PRESSED_INK = 0x9aa3ab;
	const FONT = BAR_FONT;

	// ── geometry ────────────────────────────────────────────────────────────────
	// Standard box units (1920x1080 wide, 1080x1920 portrait). Distances run in
	// from the screen's own corners; TILE_UP is the tiles' foot above the floor.
	// COMPACT is the wide layout for small windows (Stake's 400x225 popout, phones
	// held sideways), where WIDE's 62-unit buttons would be 13 px; sizes blend
	// between the two so dragging a window never jumps.
	type Geometry = Record<
		'EDGE' | 'FLOOR' | 'TILE_W' | 'TILE_H' | 'TILE_UP' | 'TILT' | 'TILE_R' | 'S' | 'S_R' | 'GAP' | 'LBL' | 'VAL' | 'WINVAL' | 'WIN_W' | 'BAL_W',
		number
	>;
	const WIDE: Geometry = {
		EDGE: 44, FLOOR: 40, TILE_W: 236, TILE_H: 196, TILE_UP: 96, TILT: 24, TILE_R: 26,
		S: 62, S_R: 15, GAP: 14, LBL: 22, VAL: 40, WINVAL: 46, WIN_W: 620, BAL_W: 400,
	};
	const COMPACT: Geometry = {
		EDGE: 30, FLOOR: 34, TILE_W: 300, TILE_H: 262, TILE_UP: 140, TILT: 30, TILE_R: 34,
		S: 122, S_R: 28, GAP: 18, LBL: 42, VAL: 64, WINVAL: 70, WIN_W: 560, BAL_W: 560,
	};
	const TALL: Geometry = {
		EDGE: 34, FLOOR: 50, TILE_W: 266, TILE_H: 226, TILE_UP: 122, TILT: 27, TILE_R: 30,
		S: 96, S_R: 22, GAP: 18, LBL: 28, VAL: 48, WINVAL: 60, WIN_W: 332, BAL_W: 480,
	};
	const box = $derived(context.stateLayoutDerived.mainLayoutStandard());
	const portrait = $derived(box.height > box.width);
	const G = $derived.by((): Geometry => {
		if (portrait) return TALL;
		const k = Math.max(0, Math.min(1, (0.6 - box.scale) / 0.22));
		if (k === 0) return WIDE;
		const mixed = { ...WIDE };
		for (const key of Object.keys(WIDE) as (keyof Geometry)[]) mixed[key] = WIDE[key] + (COMPACT[key] - WIDE[key]) * k;
		return mixed;
	});
	// Anchored to the SCREEN's corners, not the letterboxed box's (as v4).
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const spareX = $derived(Math.max(0, (canvas.width / box.scale - box.width) / 2));
	const spareY = $derived(Math.max(0, (canvas.height / box.scale - box.height) / 2));
	const leftX = $derived(G.EDGE - spareX);
	const rightX = $derived(box.width + spareX - G.EDGE);
	const floorY = $derived(box.height + spareY - G.FLOOR);

	// everything below is measured from (leftX | rightX, floorY); y is negative up
	const tileY = $derived(-G.TILE_UP - G.TILE_H);
	const menuY = $derived(tileY - G.GAP - G.S);
	const stackX = $derived(-G.S);
	const spinX = $derived(stackX - G.GAP - G.TILE_W);
	const autoY = $derived(tileY + (G.TILE_H - G.S * 2 - G.GAP) / 2);
	const turboY = $derived(autoY + G.S + G.GAP);
	const stepY = $derived(-G.S + G.VAL * 0.16);
	const betX = $derived((spinX + G.S + stackX) / 2);
	const betW = $derived(stackX - spinX - G.S - 28);
	const labelY = $derived(-G.VAL * 0.78 - 8 - G.LBL * 0.5);
	const valueY = $derived(-G.VAL * 0.36);
	// WIN: the foot's centre, or the gap between the two tiles on a phone held upright
	const winX = $derived(portrait ? (leftX + G.TILE_W + rightX + spinX) / 2 : box.width / 2);
	const winLift = $derived(portrait ? G.TILE_UP + G.TILE_H * 0.34 : 0);
	const winW = $derived(portrait ? rightX + spinX - leftX - G.TILE_W - 34 : G.WIN_W);

	// ── state that decides how everything looks ───────────────────────────────
	const idle = $derived(context.stateXstateDerived.isIdle());
	const autoRunning = $derived(stateBetDerived.hasAutoBetCounter());
	const replay = $derived(stateReplay.enabled);
	const activation = $derived(stateBetDerived.activeBetMode()?.type === 'activate');
	const hideBuy = $derived(stateUi.freeSpinCounterShow);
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
	let hover = $state<string | null>(null);
	// the control under a finger or a held mouse button: drawn a step smaller
	let pressed = $state<string | null>(null);
	const up = () => (pressed = null);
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
	let betWidth = $state(100);
	let betLabelWidth = $state(60);
	let buyLabelWidth = $state(80);
	// a nine-figure amount shrinks to fit instead of running into a button
	const fit = (room: number, textW: number) => Math.min(1, room / Math.max(1, textW));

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
		{ dir: -1 as const, x: spinX, dis: downDisabled, rep: downRepeat, k: 'down' },
		{ dir: 1 as const, x: stackX, dis: upDisabled, rep: upRepeat, k: 'up' },
	]);

	// While the feature-buy menu is open the console fades out over ~0.12 s and
	// the menu's own bet pill (BuyMenuBetPill) takes over, as the reference does.
	const buyMenuOpen = $derived(stateModal.modal?.name === 'buyBonus');
	const barFade = new Tween(1, { duration: 120 });
	$effect(() => {
		barFade.set(buyMenuOpen ? 0 : 1);
	});

	const openBetMenu = () => {
		if (!idle || replay) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateModal.modal = { name: 'betAmountMenu' };
	};

	// ── buy tile (ButtonBuyBonus's rules) ──────────────────────────────────────
	const buyDisabled = $derived(!idle);
	const pressBuy = () => {
		if (buyDisabled) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		if (activation) stateBet.activeBetModeKey = 'BASE';
		else stateModal.modal = { name: 'buyBonus' };
	};

	// ── replay: the spin tile plays the round again (ButtonReplay's rules) ─────
	const pressReplay = () => {
		if (stateReplay.running) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateReplay.waiting = false;
		stateReplay.startRequested = true;
	};

	// ── autoplay: an inline rounds panel, started from the spin button ────────
	const AUTO_OPTIONS: AutoSpinsText[] = ['∞', '10', '25', '50', '100', '250', '500', '1000'].filter(
		(o) => o in AUTO_SPINS_TEXT_OPTION_MAP,
	) as AutoSpinsText[];
	const autoDisabled = $derived(stateBet.isSpaceHold || (!idle && !autoRunning) || (cannotAfford && !explains));
	const pressAuto = () => {
		if (autoDisabled && !autoRunning) return;
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		if (autoRunning) {
			stateBet.autoSpinsCounter = 0;
			return;
		}
		stateUi.menuOpen = false;
		autoPanel = !autoPanel;
		if (autoPanel) fadeIn();
	};
	const pickRounds = (o: AutoSpinsText) => {
		context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		stateUi.autoSpinsText = o;
	};
	const startAuto = () => {
		if (!idle || replay || stateBet.isSpaceHold || autoRunning) return;
		if (cannotAfford && explains) {
			stateModal.modal = { name: 'message', message: 'insufficientFunds' };
			return;
		}
		stateBet.autoSpinsCounter = AUTO_SPINS_TEXT_OPTION_MAP[stateUi.autoSpinsText];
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
	const MENU = { w: 380, row: 70 };
	const MENU_ROWS = 5;
	// panels keep a readable size in small windows
	const panelScale = $derived(portrait ? 1.3 : G.S / WIDE.S > 1.5 ? 1.5 : 1);
	const AUTO = { w: 400, h: 330 };
	// ...but the menu must also end below the top of the screen (400x225 popout)
	const menuScale = $derived(Math.min(panelScale, (floorY + spareY + menuY - 28) / (MENU.row * MENU_ROWS + 28)));
	let dragging = $state<'sfx' | 'music' | null>(null);
	const SLIDER = { x0: 96, x1: 340 };
	const sliders = $derived([
		{ k: 'sfx' as const, value: stateSound.volumeValueSoundEffect },
		{ k: 'music' as const, value: stateSound.volumeValueMusic },
	]);
	const menuRows = $derived([
		{ k: 'gameRules' as const, label: i18nDerived.info() },
		{ k: 'payTable' as const, label: i18nDerived.payTable() },
		{ k: 'settings' as const, label: i18nDerived.settings() },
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
	const toggleMute = (which: 'sfx' | 'music', current: number) =>
		setLevel(which, current > 0 ? 0 : lastOn[which] || 75);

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

	// ── drawing ────────────────────────────────────────────────────────────────
	const SHADOW = { color: 0x000000, alpha: 0.85, blur: 4, distance: 2, angle: Math.PI / 2 };
	const text = (size: number, fill: number, weight: '700' | '800' | '900' = '900') => ({
		fontFamily: FONT,
		fontWeight: weight,
		fontSize: size,
		fill,
		dropShadow: SHADOW,
	});

	type Look = 'idle' | 'hover' | 'press' | 'on';
	const lookOf = (k: string, disabled = false, on = false): Look =>
		disabled ? 'idle' : pressed === k ? 'press' : hover === k ? 'hover' : on ? 'on' : 'idle';
	const inkOf = (look: Look) => (look === 'press' ? PRESSED_INK : look === 'idle' ? WHITE : ACCENT);
	const LOOKS = {
		idle: { fill: 0.26, line: 0.72, width: 2.2 },
		hover: { fill: 0.4, line: 1, width: 3 },
		on: { fill: 0.4, line: 1, width: 3 },
		press: { fill: 0.66, line: 0.55, width: 2.2 },
	};
	// Built once per bar: a gradient owns a texture, so never make one in a draw().
	const fade = (stops: [number, string][]) =>
		new FillGradient({
			type: 'linear', start: { x: 0, y: 0 }, end: { x: 0, y: 1 }, textureSpace: 'local',
			colorStops: stops.map(([offset, color]) => ({ offset, color })),
		});
	const SHEEN = fade([[0, 'rgba(255,255,255,0.13)'], [0.42, 'rgba(255,255,255,0)'], [1, 'rgba(255,255,255,0)']]);

	// a rounded quad: `lean` 1 = the buy tile (short side right), -1 = the spin
	// tile (short side left), 0 = a small square button
	const glassPath = (g: PixiGraphics, w: number, h: number, r: number, lean: number) => {
		const t = lean === 0 ? 0 : G.TILT;
		const q = lean >= 0
			? [[0, 0], [w, t], [w, h - t * 0.45], [0, h]]
			: [[0, t], [w, 0], [w, h], [0, h - t * 0.45]];
		q.forEach((c, i) => {
			const cut = (to: number[]) => {
				const L = Math.hypot(to[0] - c[0], to[1] - c[1]);
				return [c[0] + ((to[0] - c[0]) / L) * r, c[1] + ((to[1] - c[1]) / L) * r];
			};
			const a = cut(q[(i + 3) % 4]);
			const b = cut(q[(i + 1) % 4]);
			if (i === 0) g.moveTo(a[0], a[1]);
			else g.lineTo(a[0], a[1]);
			g.quadraticCurveTo(c[0], c[1], b[0], b[1]);
		});
		g.closePath();
	};
	const drawGlass = (g: PixiGraphics, w: number, h: number, r: number, lean: number, look: Look) => {
		const L = LOOKS[look];
		glassPath(g, w, h, r, lean);
		g.fill({ color: GLASS, alpha: L.fill });
		if (look !== 'press') {
			glassPath(g, w, h, r, lean);
			g.fill(SHEEN);
		}
		// a dark hairline either side keeps the white one visible on pale scenes
		glassPath(g, w, h, r, lean);
		g.stroke({ width: L.width + 3, color: 0x000000, alpha: 0.28 });
		glassPath(g, w, h, r, lean);
		g.stroke({ width: L.width, color: look === 'hover' || look === 'on' ? ACCENT : WHITE, alpha: L.line });
	};

	// The corner shade, painted once on small canvases and stretched.
	const shade = (kind: 'corner' | 'foot') => {
		const c = document.createElement('canvas');
		c.width = kind === 'corner' ? 128 : 4;
		c.height = 128;
		const x = c.getContext('2d')!;
		const f = kind === 'corner' ? x.createRadialGradient(0, 128, 0, 0, 128, 128) : x.createLinearGradient(0, 0, 0, 128);
		const k = GLASS_BAR.scrim;
		const stops: [number, number][] = kind === 'corner' ? [[0, k], [0.55, k * 0.55], [1, 0]] : [[0, 0], [1, k * 0.8]];
		for (const [at, a] of stops) f.addColorStop(at, `rgba(2,6,10,${a})`);
		x.fillStyle = f;
		x.fillRect(0, 0, c.width, c.height);
		return Texture.from(c);
	};
	const CORNER = shade('corner');
	const FOOT = shade('foot');
	const reach = $derived(Math.min(box.width, box.height) * 0.62);
	$effect(() => () => {
		CORNER.destroy(true);
		FOOT.destroy(true);
		SHEEN.destroy();
	});

	// ── icons (v3/v4's refresh mark and bolt, in one ink) ──────────────────────
	// One arrow of the refresh mark: a hairline tail thickening to a broad head.
	const crescent = (g: PixiGraphics, r: number, a0: number, a1: number, wMax: number, color: number) => {
		const N = 28;
		const outer: number[] = [];
		const inner: number[] = [];
		for (let i = 0; i <= N; i++) {
			const k = i / N;
			const a = a0 + (a1 - a0) * k;
			const w = wMax * (0.07 + 0.93 * Math.pow(k, 0.6));
			outer.push(Math.cos(a) * (r + w / 2), Math.sin(a) * (r + w / 2));
			inner.unshift(Math.cos(a) * (r - w / 2), Math.sin(a) * (r - w / 2));
		}
		g.poly([...outer, ...inner]);
		g.fill({ color });
		const span = wMax * 0.92;
		const tip = a1 - (wMax * 1.45) / r;
		g.poly([
			Math.cos(a1) * (r + span), Math.sin(a1) * (r + span),
			Math.cos(a1) * (r - span), Math.sin(a1) * (r - span),
			Math.cos(tip) * r, Math.sin(tip) * r,
		]);
		g.fill({ color });
	};
	const drawSpinIcon = (g: PixiGraphics, r: number, color: number, play: boolean) => {
		crescent(g, r, -Math.PI * 0.1, -Math.PI * 0.8, r * 0.42, color);
		crescent(g, r, Math.PI * 0.9, Math.PI * 0.2, r * 0.42, color);
		if (!play) return;
		g.poly([-r * 0.24, -r * 0.42, r * 0.42, 0, -r * 0.24, r * 0.42]);
		g.fill({ color });
	};
	const BOLT = [0.12, -1, 0.62, -1, 0.22, -0.18, 0.58, -0.18, -0.32, 1, -0.06, 0.14, -0.44, 0.14];
	const drawBolts = (g: PixiGraphics, s: number, color: number, two: boolean) => {
		const r = s * (two ? 0.27 : 0.29);
		for (const dx of two ? [-s * 0.13, s * 0.13] : [0]) {
			g.poly(BOLT.map((v, i) => v * r + (i % 2 ? 0 : dx)));
			g.fill({ color });
		}
	};
	const bar = (g: PixiGraphics, w: number, h: number, y = 0) => g.roundRect(-w / 2, y - h / 2, w, h, Math.min(w, h) / 2);
	const drawMenuIcon = (g: PixiGraphics, s: number, color: number, open: boolean) => {
		if (open) {
			const q = s * 0.18;
			g.moveTo(-q, -q).lineTo(q, q).moveTo(q, -q).lineTo(-q, q);
			g.stroke({ width: s * 0.085, color, cap: 'round' });
			return;
		}
		for (const k of [-1, 0, 1]) bar(g, s * 0.46, s * 0.07, k * s * 0.17);
		g.fill({ color });
	};
	// The game's buy glyph (src/game/buyIcon.ts, 100 units = `size`), the same
	// file v4 reads: 'ink' is the white shape, 'tile' its dark cut-outs.
	const drawBuyIcon = (g: PixiGraphics, size: number, color: number) => {
		const k = size / 100;
		const m = new Matrix().scale(k, k);
		for (const sh of BUY_ICON) {
			const c = sh.fill === 'ink' ? color : 0x11161c;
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
	// menu rows and sliders: drawn, so no system emoji ends up on the bar
	const drawRowIcon = (g: PixiGraphics, k: string, color: number) => {
		if (k === 'gameRules') {
			g.circle(0, 0, 13).stroke({ width: 3, color });
			g.circle(0, -6, 2).roundRect(-1.8, -2, 3.6, 9, 1.8).fill({ color });
		} else if (k === 'payTable') {
			for (const x of [-7.5, 7.5]) for (const y of [-7.5, 7.5]) g.roundRect(x - 5.5, y - 5.5, 11, 11, 2.5);
			g.fill({ color });
		} else if (k === 'settings') {
			[-8, 0, 8].forEach((y, i) => {
				g.moveTo(-13, y).lineTo(13, y).stroke({ width: 3, color, cap: 'round' });
				g.circle([5, -6, 2][i], y, 4.4).fill({ color });
			});
		} else if (k === 'sfx') {
			g.poly([-13, -5, -6, -5, 2, -12, 2, 12, -6, 5, -13, 5]).fill({ color });
			g.moveTo(7, -6).quadraticCurveTo(12, 0, 7, 6).stroke({ width: 3, color, cap: 'round' });
		} else {
			g.moveTo(-4, 8).lineTo(-4, -10).lineTo(10, -13).lineTo(10, 5).stroke({ width: 3, color, join: 'round' });
			g.ellipse(-8, 8, 5, 4).ellipse(6, 5, 5, 4).fill({ color });
		}
	};
	const drawPanel = (g: PixiGraphics, w: number, h: number) => {
		g.roundRect(0, 0, w, h, 22);
		g.fill({ color: PANEL, alpha: 0.92 });
		g.stroke({ width: 2, color: WHITE, alpha: 0.55 });
	};
</script>

<!-- One glass button. `lean` picks the perspective; `hit` reaches past the drawn
     edge so small buttons stay easy to press on a phone. -->
{#snippet glass(o: {
	k: string; x: number; y: number; w: number; h: number; r: number; lean?: number; hit?: number;
	disabled?: boolean; on?: boolean; alpha?: number; onpress: () => void; repeat?: ReturnType<typeof createBetRepeat>;
	icon?: (g: PixiGraphics, ink: number) => void;
})}
	{@const look = lookOf(o.k, o.disabled, o.on)}
	{@const hit = o.hit ?? 0}
	<Container
		label={`bar ${o.k}`}
		x={o.x}
		y={o.y}
		eventMode="static"
		cursor={o.disabled ? 'default' : 'pointer'}
		alpha={o.alpha ?? 1}
		onpointerover={over(o.k)}
		onpointerout={() => {
			out();
			up();
			o.repeat?.stop();
		}}
		onpointerdown={() => {
			pressed = o.k;
			o.repeat?.start();
		}}
		onpointerup={(e) => {
			up();
			o.repeat?.stop();
			if (e.pointerType === 'touch') hover = null;
			if (!o.disabled) o.onpress();
		}}
	>
		<Graphics
			draw={(g: PixiGraphics) => {
				g.rect(-hit, -hit, o.w + hit * 2, o.h + hit * 2);
				g.fill({ color: 0x000000, alpha: 0.001 });
				drawGlass(g, o.w, o.h, o.r, o.lean ?? 0, look);
			}}
		/>
		{#if o.icon}
			<Graphics x={o.w / 2} y={o.h / 2} draw={(g: PixiGraphics) => o.icon!(g, inkOf(look))} />
		{/if}
	</Container>
{/snippet}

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

<!-- The conditional backdrop mounts after the persistent bar in Pixi. Keep
     it behind the controls so it cannot swallow autoplay selections / start. -->
{#if stateUi.menuOpen || autoPanel}
	<Rectangle
		zIndex={-1}
		eventMode="static"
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
{/if}

<MainContainer standard>
	<Container alpha={barFade.current} visible={barFade.current > 0.01}>
		<!-- corner shade: hardly there on dark scenes, what keeps bright ones readable -->
		<Container eventMode="none">
			<BaseSprite texture={CORNER} x={-spareX} y={box.height + spareY} anchor={{ x: 0, y: 1 }} width={reach} height={reach} />
			<Container x={box.width + spareX} y={box.height + spareY} scale={{ x: -1, y: 1 }}>
				<BaseSprite texture={CORNER} anchor={{ x: 0, y: 1 }} width={reach} height={reach} />
			</Container>
			<BaseSprite
				texture={FOOT}
				x={-spareX}
				y={box.height + spareY}
				anchor={{ x: 0, y: 1 }}
				width={box.width + spareX * 2}
				height={G.FLOOR + 150}
			/>
		</Container>

		<!-- ══ LEFT: menu, buy, balance ═══════════════════════════════════════ -->
		<Container x={leftX} y={floorY}>
			{@render glass({
				k: 'menu', x: 0, y: menuY, w: G.S, h: G.S, r: G.S_R, hit: G.GAP / 2,
				on: stateUi.menuOpen, onpress: pressMenu,
				icon: (g, ink) => drawMenuIcon(g, G.S, ink, stateUi.menuOpen),
			})}
			{#if !replay && !hideBuy}
				{@const look = lookOf('buy', buyDisabled, activation)}
				{@render glass({
					k: 'buy', x: 0, y: tileY, w: G.TILE_W, h: G.TILE_H, r: G.TILE_R, lean: 1,
					disabled: buyDisabled, on: activation, alpha: buyDisabled ? 0.45 : 1, onpress: pressBuy,
				})}
				<Container eventMode="none" x={G.TILE_W / 2} y={tileY + G.TILE_H / 2} alpha={buyDisabled ? 0.45 : 1}>
					<Graphics y={-G.LBL * 0.5} draw={(g: PixiGraphics) => drawBuyIcon(g, G.TILE_H * 0.54, inkOf(look))} />
					<!-- ON: an activation is running, and the tile turns it off -->
					<Container y={G.TILE_H * 0.35 - G.LBL * 0.2} scale={fit(G.TILE_W - 40, buyLabelWidth)}>
						<Text
							anchor={0.5}
							text={activation ? 'ON' : stateI18nDerived.translate('BONUS')}
							style={{ ...text(G.LBL, inkOf(look)), letterSpacing: 2 }}
							onresize={({ width }) => (buyLabelWidth = width)}
						/>
					</Container>
				</Container>
			{/if}
			<!-- Not in a replay: Stake review 2026-11 asked for the balance to be
			     removed there, not dashed out. -->
			{#if !replay}
				<Text y={labelY} anchor={{ x: 0, y: 0.5 }} text={i18nDerived.balance()} style={{ ...text(G.LBL, ACCENT, '800'), letterSpacing: 1.3 }} />
				<Container y={valueY} scale={fit(G.BAL_W, balanceWidth)}>
					<Text
						anchor={{ x: 0, y: 0.5 }}
						text={balanceText}
						style={text(G.VAL, WHITE)}
						onresize={({ width }) => (balanceWidth = width)}
					/>
				</Container>
			{/if}
		</Container>

		<!-- ══ CENTRE: WIN, always there (0 between wins) ══════════════════════ -->
		<Container eventMode="none" x={winX} y={floorY - winLift}>
			<Text y={portrait ? labelY - 12 : labelY} anchor={0.5} text={i18nDerived.win()} style={{ ...text(G.LBL, ACCENT, '800'), letterSpacing: 1.3 }} />
			<Container y={valueY} scale={fit(winW, winWidth)}>
				<Text
					anchor={0.5}
					text={showWin ? winText : numberToCurrencyString(0)}
					style={text(G.WINVAL, showWin ? ACCENT : WHITE)}
					onresize={({ width }) => (winWidth = width)}
				/>
			</Container>
		</Container>

		<!-- ══ RIGHT: spin, autoplay, turbo, stake ═════════════════════════════ -->
		<Container x={rightX} y={floorY}>
			<!-- the stake: press it for the list -->
			<Container
				label="bar bet"
				x={betX}
				eventMode="static"
				cursor={idle && !replay ? 'pointer' : 'default'}
				alpha={idle || autoRunning || replay ? 1 : 0.6}
				onpointerover={over('bet')}
				onpointerout={out}
				onpointerup={openBetMenu}
			>
				<BetMenuAnchor />
				<Graphics
					draw={(g: PixiGraphics) => {
						g.rect(-betW / 2 - 8, labelY - G.LBL, betW + 16, -labelY + G.LBL + 20);
						g.fill({ color: 0x000000, alpha: 0.001 });
						if (replay) return;
						const w = betW * 0.84;
						g.roundRect(-w / 2, G.VAL * 0.38, w, 5, 2.5);
						g.fill({ color: 0x000000, alpha: 0.45 });
						g.roundRect(-w / 2, G.VAL * 0.38, Math.max(10, w * levelFrac), 5, 2.5);
						g.fill({ color: WHITE });
					}}
				/>
				<Container y={labelY} scale={fit(betW, betLabelWidth)}>
					<Text
						anchor={0.5}
						text={i18nDerived.betAmount()}
						style={{ ...text(G.LBL, ACCENT, '800'), letterSpacing: 1.3 }}
						onresize={({ width }) => (betLabelWidth = width)}
					/>
				</Container>
				<Container y={valueY} scale={fit(betW, betWidth)}>
					<Text
						anchor={0.5}
						text={numberToCurrencyString(stateBetDerived.betCost())}
						style={text(G.VAL, hover === 'bet' && idle && !replay ? ACCENT : WHITE)}
						onresize={({ width }) => (betWidth = width)}
					/>
				</Container>
			</Container>

			{#if !replay}
				{#each steppers as c (c.k)}
					{@render glass({
						k: c.k, x: c.x, y: stepY, w: G.S, h: G.S, r: G.S_R, hit: G.GAP / 2,
						disabled: c.dis, alpha: c.dis ? 0.42 : 1, onpress: () => step(c.dir), repeat: c.rep,
						icon: (g, ink) => {
							bar(g, G.S * 0.5, G.S * 0.1);
							if (c.dir > 0) bar(g, G.S * 0.1, G.S * 0.5);
							g.fill({ color: ink });
						},
					})}
				{/each}
			{/if}

			{#if replay}
				{@render glass({
					k: 'spin', x: spinX, y: tileY, w: G.TILE_W, h: G.TILE_H, r: G.TILE_R, lean: -1,
					disabled: stateReplay.running, alpha: stateReplay.running ? 0.45 : 1, onpress: pressReplay,
					icon: (g, ink) => drawSpinIcon(g, G.TILE_H * 0.27, ink, true),
				})}
			{:else}
				<ButtonBetProvider>
					{#snippet children({ key, onpress })}
						{@const stopping = key === 'stop_default' || key === 'stop_disabled'}
						{@const dis = key === 'spin_disabled' || key === 'stop_disabled'}
						{@const look = lookOf('spin', dis, autoPanel && !stopping)}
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
						<OnHotkey hotkey="Space" disabled={stateModal.modal !== null || (cannotAfford && !explains)} onpress={press} />
						{@render glass({
							k: 'spin', x: spinX, y: tileY, w: G.TILE_W, h: G.TILE_H, r: G.TILE_R, lean: -1,
							disabled: dis, on: autoPanel && !stopping, onpress: press,
						})}
						<Container eventMode="none" x={spinX + G.TILE_W / 2} y={tileY + G.TILE_H / 2 + G.TILT * 0.2}>
							<Container visible={autoRunning}>
								<Graphics
									draw={(g: PixiGraphics) => {
										const q = G.TILE_H * 0.28;
										g.roundRect(-q, -q, q * 2, q * 2, q * 0.34);
										g.stroke({ width: G.TILE_H * 0.036, color: inkOf(look) });
									}}
								/>
								<Text
									anchor={0.5}
									text={stateBet.autoSpinsCounter === Infinity ? '∞' : String(stateBet.autoSpinsCounter)}
									style={text(G.TILE_H * (stateBet.autoSpinsCounter > 999 && stateBet.autoSpinsCounter !== Infinity ? 0.19 : 0.25), inkOf(look))}
								/>
							</Container>
							<Container visible={!autoRunning} rotation={spinAngle} alpha={stopping || dis ? 0.5 : 1}>
								<Graphics
									draw={(g: PixiGraphics) => drawSpinIcon(g, G.TILE_H * 0.27, inkOf(look), autoPanel && !stopping)}
								/>
							</Container>
						</Container>
					{/snippet}
				</ButtonBetProvider>
				{@render glass({
					k: 'auto', x: stackX, y: autoY, w: G.S, h: G.S, r: G.S_R, hit: G.GAP / 2,
					disabled: autoDisabled && !autoRunning, on: autoRunning || autoPanel,
					alpha: autoDisabled && !autoRunning ? 0.42 : 1, onpress: pressAuto,
					icon: (g, ink) => drawSpinIcon(g, G.S * 0.27, ink, true),
				})}
			{/if}
			{@render glass({
				k: 'turbo', x: stackX, y: turboY, w: G.S, h: G.S, r: G.S_R, hit: G.GAP / 2,
				on: stateBet.isTurbo, onpress: pressTurbo,
				icon: (g, ink) => drawBolts(g, G.S, ink, stateBet.isTurbo && uiTheme.turboTiers > 1 && stateBet.turboLevel > 1),
			})}

			<!-- autoplay rounds, above the spin tile -->
			{#if autoPanel}
				<Container
					x={-AUTO.w * panelScale}
					y={tileY - 22 - AUTO.h * panelScale}
					scale={panelScale}
					eventMode="static"
					alpha={panelFade}
				>
					<Graphics draw={(g: PixiGraphics) => drawPanel(g, AUTO.w, AUTO.h)} />
					<Text x={28} y={38} anchor={{ x: 0, y: 0.5 }} text={i18nDerived.autoSpin()} style={text(24, ACCENT, '800')} />
					{#each AUTO_OPTIONS as o, i (o)}
						{@const sel = stateUi.autoSpinsText === o}
						<Container
							x={24 + (i % 4) * 90}
							y={70 + Math.floor(i / 4) * 78}
							eventMode="static"
							cursor="pointer"
							onpointerover={over(`r${o}`)}
							onpointerout={out}
							onpointerup={() => pickRounds(o)}
						>
							<Graphics
								draw={(g: PixiGraphics) => {
									const lit = sel || hover === `r${o}`;
									g.roundRect(0, 0, 82, 66, 14);
									g.fill({ color: sel ? ACCENT : WHITE, alpha: sel ? 0.2 : 0.05 });
									g.stroke({ width: 2, color: lit ? ACCENT : WHITE, alpha: lit ? 1 : 0.35 });
								}}
							/>
							<Text x={41} y={33} anchor={0.5} text={o} style={text(26, sel ? ACCENT : WHITE)} />
						</Container>
					{/each}
					<Container
						label="Autoplay start"
						x={24}
						y={236}
						eventMode="static"
						cursor="pointer"
						onpointerover={over('autoStart')}
						onpointerout={out}
						onpointerup={startAuto}
					>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.roundRect(0, 0, AUTO.w - 48, 66, 16);
								g.fill({ color: hover === 'autoStart' ? WHITE : ACCENT });
							}}
						/>
						<Text
							x={(AUTO.w - 48) / 2}
							y={33}
							anchor={0.5}
							text={stateI18nDerived.translate('START AUTOPLAY')}
							style={{ ...text(24, 0x0a0d12), dropShadow: false }}
						/>
					</Container>
				</Container>
			{/if}
		</Container>
	</Container>
</MainContainer>

<!-- ── menu panel: rises above the menu button ─────────────────────────────── -->
{#if stateUi.menuOpen}
	<MainContainer standard>
		<Container x={leftX} y={floorY}>
			<Container y={menuY - 16 - (MENU.row * MENU_ROWS + 28) * menuScale} scale={menuScale} eventMode="static" alpha={panelFade}>
				<Graphics
					draw={(g: PixiGraphics) => {
						drawPanel(g, MENU.w, MENU.row * MENU_ROWS + 28);
						g.rect(24, 14 + MENU.row * 3, MENU.w - 48, 2);
						g.fill({ color: WHITE, alpha: 0.18 });
					}}
				/>
				{#each menuRows as row, i (row.k)}
					{@const lit = hover === row.k}
					<Container
						y={14 + i * MENU.row}
						eventMode="static"
						cursor="pointer"
						onpointerover={over(row.k)}
						onpointerout={out}
						onpointerup={() => openModal(row.k)}
					>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.roundRect(12, 3, MENU.w - 24, MENU.row - 6, 14);
								g.fill({ color: ACCENT, alpha: lit ? 0.14 : 0.001 });
							}}
						/>
						<Graphics x={52} y={MENU.row / 2} draw={(g: PixiGraphics) => drawRowIcon(g, row.k, lit ? ACCENT : WHITE)} />
						<Text x={90} y={MENU.row / 2} anchor={{ x: 0, y: 0.5 }} text={row.label} style={text(25, lit ? ACCENT : WHITE, '800')} />
					</Container>
				{/each}
				{#each sliders as sl, j (sl.k)}
					<Container
						y={14 + (3 + j) * MENU.row}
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
						}}
						onglobalpointermove={(e) => {
							if (dragging === sl.k) setVolume(sl.k, e.getLocalPosition(e.currentTarget).x);
						}}
						onpointerup={() => (dragging = null)}
						onpointerupoutside={() => (dragging = null)}
					>
						<Rectangle width={MENU.w} height={MENU.row} alpha={0.001} backgroundColor={WHITE} />
						<Graphics
							x={52}
							y={MENU.row / 2}
							alpha={sl.value > 0 ? 1 : 0.5}
							draw={(g: PixiGraphics) => {
								drawRowIcon(g, sl.k, WHITE);
								// struck through at 0: the switch reads OFF at a glance
								if (sl.value === 0) g.moveTo(-16, 14).lineTo(16, -14).stroke({ width: 4, color: ACCENT, cap: 'round' });
							}}
						/>
						<Graphics
							draw={(g: PixiGraphics) => {
								const y = MENU.row / 2;
								const x = SLIDER.x0 + ((SLIDER.x1 - SLIDER.x0) * sl.value) / 100;
								g.roundRect(SLIDER.x0, y - 3, SLIDER.x1 - SLIDER.x0, 6, 3);
								g.fill({ color: WHITE, alpha: 0.25 });
								g.roundRect(SLIDER.x0, y - 3, x - SLIDER.x0, 6, 3);
								g.fill({ color: ACCENT });
								g.circle(x, y, 13);
								g.fill({ color: WHITE });
							}}
						/>
					</Container>
				{/each}
			</Container>
		</Container>
	</MainContainer>
{/if}
