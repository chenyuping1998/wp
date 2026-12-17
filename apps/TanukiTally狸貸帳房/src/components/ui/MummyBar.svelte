<script lang="ts">
	// THE BET BAR, v3: the connected console (collaborator yuping's "第三版",
	// Mummy Mayhem's MummyBar, origin/main f1f4992a), as Hypno Monkey runs it
	// (wp-hypno 71566881) — the buy tile, then one console holding the menu,
	// BALANCE (and WIN beside it while a win shows), the BET box over its level
	// track, the ▲/▼ steppers, Spin, and Auto Spin over Turbo. Geometry in
	// ./mummyBarGeometry.ts, shared with game/stageLayout.ts so the board and the
	// cast stand clear of exactly what is drawn here.
	//
	// Tanuki Tally (2026-12-05): v3's layout and behaviour exactly, and v3's flat
	// vector face (no painted plates) in the game's Edo print inks: an indigo
	// console, cream discs with ink rims, a vermilion buy tile stamped with the
	// fox shopkeeper's head (game/buyIcon.ts), ochre captions and selections.
	// Hover lights a control's own fill, never a white box (house rule 2026-10-01).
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
	import { Container, Graphics, Rectangle, Text, getContextApp } from 'pixi-svelte';
	import type { Graphics as PixiGraphics, FederatedPointerEvent } from 'pixi.js';
	import { GraphicsPath, Matrix } from 'pixi.js';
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
	import { copy } from '../../game/copy';
	import { inlineBetAnchor } from '../../game/inlineBetAnchor.svelte';
	import { fx } from '../../game/stateFx.svelte';
	import { barGroup } from './mummyBarGeometry';
	import { BUY_ICON } from '../../game/buyIcon';

	const props: { gameName: Snippet; logo: Snippet } = $props();
	const context = getContext();
	const pixiApp = getContextApp();

	// ── palette: Edo print inks — aizome indigo, washi cream, vermilion seal, ochre ──
	const INDIGO = 0x1b2a47;
	const INDIGO_DEEP = 0x0f1a30;
	const INDIGO_LIFT = 0x2b3d63;
	const OCHRE = 0xe8b64a;
	const PAPER = 0xf4ead2;
	const PAPER_HOVER = 0xfff6e2;
	const PAPER_PRESS = 0xd6c7a6;
	const INK = 0x1a1410;
	const INK_SOFT = 0x6b5a48;
	const RED = 0xc9472c;
	const RED_LIT = 0xde5a3c;
	const RED_PRESS = 0xa93a24;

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
	const SPIN = $derived(G.SPIN);
	const SMALL_R = $derived(G.SMALL_R);
	// touch targets reach past the drawn disc: ~44 CSS px on a phone either way
	const HIT_R = $derived(SMALL_R + 18);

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
	// WIN starts past the wider of BALANCE's caption and its amount: in a replay
	// the amount is a dash and the template's WIN sat on the caption (Pickle)
	const winX = $derived(Math.max(balanceWidth, balanceLabelWidth) + 26);
	// "Labels overlapping on large amounts" has come back from certification
	// before: a nine-figure Gold Coin balance plus a win can outgrow the span up
	// to the bet box, so both shrink together when they would.
	const readoutRoom = $derived(BETBOX.x - 28 - BAL_X);
	const readoutScale = $derived(
		Math.min(1, readoutRoom / Math.max(1, stateBet.winBookEventAmount > 0 ? winX + winWidth : Math.max(balanceWidth, balanceLabelWidth))),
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
	const betValueScale = $derived(Math.min(1, (BETBOX.w - 18) / Math.max(1, betValueWidth)));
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
		{ k: 'gameRules' as const, label: i18nDerived.info(), icon: 'info' },
		{ k: 'payTable' as const, label: i18nDerived.payTable(), icon: 'table' },
		{ k: 'settings' as const, label: i18nDerived.settings(), icon: 'gear' },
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
	// ── drawing helpers ────────────────────────────────────────────────────────
	const caption = (size: number, fill: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill });
	const figure = (size: number, fill: number) => ({ fontFamily: NUMBER_FONT, fontWeight: '400' as const, fontSize: size, fill });

	// ∞, drawn: the number face lacks the glyph. A lemniscate `w` wide.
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

	// a quaver for the music row
	const drawNote = (g: PixiGraphics, size: number, color: number) => {
		g.clear();
		const k = size / 24;
		g.ellipse(-4 * k, 7 * k, 5 * k, 3.8 * k);
		g.fill({ color });
		g.moveTo(0.6 * k, 7 * k);
		g.lineTo(0.6 * k, -10 * k);
		g.quadraticCurveTo(6 * k, -6 * k, 8 * k, -1 * k);
		g.stroke({ width: 2.8 * k, color, cap: 'round', join: 'round' });
	};

	// a speaker with two sound arcs for the effects row
	const drawSpeaker = (g: PixiGraphics, size: number, color: number) => {
		g.clear();
		const k = size / 24;
		g.poly([-10 * k, -4 * k, -5 * k, -4 * k, 2 * k, -10 * k, 2 * k, 10 * k, -5 * k, 4 * k, -10 * k, 4 * k]);
		g.fill({ color });
		g.arc(3 * k, 0, 6 * k, -0.9, 0.9);
		g.stroke({ width: 2.4 * k, color, cap: 'round' });
		g.arc(3 * k, 0, 11 * k, -0.9, 0.9);
		g.stroke({ width: 2.4 * k, color, cap: 'round' });
	};

	// ▲ / ▼, a round-capped chevron
	const drawChevron = (g: PixiGraphics, dir: 1 | -1, color: number) => {
		g.clear();
		const w = 22;
		const h = 10 * dir;
		g.moveTo(-w / 2, h / 2);
		g.lineTo(0, -h / 2);
		g.lineTo(w / 2, h / 2);
		g.stroke({ width: 9, color, cap: 'round', join: 'round' });
	};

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

	// the refresh mark: two anticlockwise crescents (v3's spin glyph)
	const drawSpinIcon = (g: PixiGraphics, r: number, color: number) => {
		g.clear();
		const wMax = r * 0.5;
		crescent(g, r, -Math.PI * 0.1, -Math.PI * 0.8, wMax, color);
		crescent(g, r, Math.PI * 0.9, Math.PI * 0.2, wMax, color);
	};

	// Turbo's slanted bolt
	const drawBolt = (g: PixiGraphics, r: number, color: number) => {
		g.clear();
		const p = [0.12, -1, 0.62, -1, 0.22, -0.18, 0.58, -0.18, -0.32, 1, -0.06, 0.14, -0.44, 0.14];
		g.poly(p.map((v) => v * r));
		g.fill({ color });
	};

	// Autoplay: the refresh crescents, small, with an A-less dot centre
	const drawAutoIcon = (g: PixiGraphics, r: number, color: number) => {
		drawSpinIcon(g, r, color);
		g.circle(0, 0, r * 0.28);
		g.fill({ color });
	};

	// the menu's three bars, or a cross while it is open
	const drawMenuIcon = (g: PixiGraphics, open: boolean, color: number) => {
		g.clear();
		if (open) {
			g.moveTo(-15, -15).lineTo(15, 15).moveTo(15, -15).lineTo(-15, 15);
		} else {
			for (const y of [-13, 0, 13]) g.moveTo(-18, y).lineTo(18, y);
		}
		g.stroke({ width: 7, color, cap: 'round' });
	};

	// menu row icons: info (i in a ring), table (a ledger grid), gear
	const drawRowIcon = (g: PixiGraphics, icon: string, color: number) => {
		g.clear();
		if (icon === 'info') {
			g.circle(0, 0, 17).stroke({ width: 4, color });
			g.circle(0, -8, 2.8).fill({ color });
			g.roundRect(-2.4, -3, 4.8, 14, 2).fill({ color });
		} else if (icon === 'table') {
			g.roundRect(-16, -14, 32, 28, 4).stroke({ width: 4, color });
			g.moveTo(-16, -4).lineTo(16, -4).moveTo(-4, -4).lineTo(-4, 14);
			g.stroke({ width: 3.4, color });
		} else {
			const teeth: number[] = [];
			for (let i = 0; i < 16; i++) {
				const a = (i / 16) * Math.PI * 2;
				const rr = i % 2 === 0 ? 18 : 13.5;
				teeth.push(Math.cos(a - 0.12) * rr, Math.sin(a - 0.12) * rr, Math.cos(a + 0.12) * rr, Math.sin(a + 0.12) * rr);
			}
			g.poly(teeth).fill({ color });
			g.circle(0, 0, 5.5).fill({ color: INDIGO });
		}
	};

	// the buy glyph (game/buyIcon.ts), an ink stamp cut back in the tile's colour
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

	// a flat rounded plate with an ink-ish rim
	const plate = (g: PixiGraphics, w: number, h: number, r: number, fill: number, rim: number, rimW: number, alpha = 1) => {
		g.clear();
		g.roundRect(0, 0, w, h, r);
		g.fill({ color: fill, alpha });
		if (rimW > 0) g.stroke({ width: rimW, color: rim, alignment: 1 });
	};

	const buyTileFill = $derived(pressed === 'buy' && !buyDisabled ? RED_PRESS : hover === 'buy' && !buyDisabled ? RED_LIT : RED);
	const smallFill = (k: string) => (pressed === k ? PAPER_PRESS : hover === k ? PAPER_HOVER : PAPER);
	const drawConsole = (g: PixiGraphics, w: number, h: number) => {
		plate(g, w, h, 25, INDIGO, INDIGO_DEEP, 4);
		g.roundRect(7, 7, w - 14, h - 14, 18).stroke({ width: 2, color: OCHRE, alpha: 0.38 });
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
     and only switched on while a panel is open: an {#if open} version is
     appended ABOVE the bar and swallows the presses on Spin (Hypno's fix). -->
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
		<!-- ── buy tile: vermilion, the fox-head stamp ───────────────────────── -->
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
				<Graphics x={-BUY.w / 2} y={-BUY.h / 2} draw={(g: PixiGraphics) => plate(g, BUY.w, BUY.h, 22, buyTileFill, INK, 6)} />
				<Graphics y={-16} draw={(g: PixiGraphics) => drawBuyIcon(g, BUY.h * 0.58, INK, buyTileFill)} />
				<Text anchor={0.5} y={BUY.h * 0.29} scale={Math.min(1, (BUY.w - 30) / Math.max(1, i18nDerived.buyBonus().length * 12))} text={i18nDerived.buyBonus()} style={caption(20, PAPER)} />
				{#if activation}
					<Container y={BUY.h / 2 - 2}>
						<Graphics draw={(g: PixiGraphics) => { g.clear(); g.roundRect(-44, -16, 88, 32, 16).fill(INK).stroke({ width: 3, color: OCHRE }); }} />
						<Text anchor={0.5} text="ON" style={caption(20, OCHRE)} />
					</Container>
				{/if}
			</Container>
		{/if}

		<!-- ── console: one indigo slab ───────────────────────────────────── -->
		<Graphics x={PANEL.x} y={PANEL.y} draw={(g: PixiGraphics) => drawConsole(g, PANEL.w, PANEL.h)} />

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
			<Graphics draw={(g: PixiGraphics) => drawMenuIcon(g, stateUi.menuOpen, hover === 'menu' || stateUi.menuOpen ? OCHRE : PAPER)} />
		</Container>

		<!-- balance, and the win beside it while one is showing -->
		<Container x={BAL_X} y={MID} scale={readoutScale}>
			<Text
				y={-25}
				anchor={{ x: 0, y: 0.5 }}
				text={i18nDerived.balance()}
				style={caption(21, OCHRE)}
				onresize={({ width }) => (balanceLabelWidth = width)}
			/>
			<Text
				y={14}
				anchor={{ x: 0, y: 0.5 }}
				text={replay ? '—' : balanceText}
				style={figure(40, PAPER)}
				onresize={({ width }) => (balanceWidth = width)}
			/>
			{#if showWin}
				<Text x={winX} y={-25} anchor={{ x: 0, y: 0.5 }} text={i18nDerived.win()} style={caption(21, OCHRE)} />
				<Text
					x={winX}
					y={14}
					anchor={{ x: 0, y: 0.5 }}
					text={winText}
					style={figure(40, PAPER_HOVER)}
					onresize={({ width }) => (winWidth = width)}
				/>
			{/if}
		</Container>

		<!-- bet box: label, stake, level track -->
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
			<Graphics draw={(g: PixiGraphics) => plate(g, BETBOX.w, BETBOX.h, 16, betLit ? PAPER : INDIGO_DEEP, betLit ? OCHRE : INDIGO_LIFT, 3)} />
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					g.roundRect(12, BETBOX.h - 17, BETBOX.w - 24, 7, 3.5).fill({ color: betLit ? PAPER_PRESS : INDIGO_LIFT });
					g.roundRect(12, BETBOX.h - 17, Math.max(10, (BETBOX.w - 24) * levelFrac), 7, 3.5).fill({ color: OCHRE });
				}}
			/>
			<Text x={BETBOX.w / 2} y={27} anchor={0.5} text={i18nDerived.betAmount()} style={caption(20, betLit ? RED : OCHRE)} />
			<Text
				x={BETBOX.w / 2}
				y={60}
				anchor={0.5}
				scale={betValueScale}
				text={numberToCurrencyString(stateBetDerived.betCost())}
				style={figure(38, betLit ? INK : PAPER)}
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
					<Graphics
						scale={pressed === c.k && !c.dis ? 0.9 : 1}
						draw={(g: PixiGraphics) => drawChevron(g, c.dir, hover === c.k && !c.dis ? OCHRE : PAPER)}
					/>
				</Container>
			{/each}
		{/if}

		<!-- ── spin: the cream disc, ink rim, turning refresh mark ──────────── -->
		{#if replay}
			<Container x={SPIN.x} y={SPIN.y} scale={0.9}>
				<ButtonReplay anchor={0.5} />
			</Container>
		{:else}
			<ButtonBetProvider>
				{#snippet children({ key, onpress })}
					{@const stopping = key === 'stop_default' || key === 'stop_disabled'}
					<!-- a player who cannot afford the bet is TOLD SO (#222): pressable then -->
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
					{@const glyph = dis ? INK_SOFT : hover === 'spin' ? RED : INK}
					<!-- while a big win is on screen Space is the big win's own skip (BigWin.svelte) -->
					<OnHotkey hotkey="Space" disabled={stateConfig.jurisdiction.disabledSpacebar || stateModal.modal !== null || (cannotAfford && !explains) || (!!fx.bigWin && !stateBet.isSpaceHold)} onpress={press} />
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
							scale={pressed === 'spin' && !dis ? 0.96 : 1}
							draw={(g: PixiGraphics) => {
								g.clear();
								g.circle(0, 0, SPIN.r);
								g.fill({ color: dis ? PAPER_PRESS : pressed === 'spin' ? PAPER_PRESS : hover === 'spin' ? PAPER_HOVER : PAPER });
								g.stroke({ width: 8, color: INK, alignment: 1 });
								g.circle(0, 0, SPIN.r - 8).stroke({ width: 2.5, color: stopping ? RED : OCHRE, alpha: dis ? 0.4 : 0.9 });
							}}
						/>
						{#if autoRunning}
							<Graphics
								draw={(g: PixiGraphics) => {
									g.clear();
									const q = SPIN.r * 0.5;
									g.roundRect(-q, -q, q * 2, q * 2, q * 0.3).fill({ color: INK });
								}}
							/>
							{#if stateBet.autoSpinsCounter === Infinity}
								<Graphics draw={(g: PixiGraphics) => drawInfinity(g, SPIN.r * 0.66, hover === 'spin' ? OCHRE : PAPER)} />
							{:else}
								{@const digits = String(stateBet.autoSpinsCounter).length}
								<Text
									anchor={0.5}
									text={String(stateBet.autoSpinsCounter)}
									style={figure(SPIN.r * (digits <= 2 ? 0.62 : digits === 3 ? 0.5 : 0.4), hover === 'spin' ? OCHRE : PAPER)}
								/>
							{/if}
						{:else if stopping}
							<Graphics draw={(g: PixiGraphics) => {
								g.clear();
								g.roundRect(-SPIN.r * 0.27, -SPIN.r * 0.27, SPIN.r * 0.54, SPIN.r * 0.54, SPIN.r * 0.08).fill(glyph);
							}} />
						{:else if autoPanel}
							<!-- autoplay armed: Spin now starts the run -->
							<Graphics
								draw={(g: PixiGraphics) => {
									g.clear();
									const tr = SPIN.r * 0.36;
									g.poly([-tr * 0.55, -tr, tr * 0.95, 0, -tr * 0.55, tr]);
									g.fill({ color: RED });
								}}
							/>
						{:else}
							<Graphics rotation={spinAngle} draw={(g: PixiGraphics) => drawSpinIcon(g, SPIN.r * 0.54, glyph)} />
						{/if}
					</Container>
				{/snippet}
			</ButtonBetProvider>
		{/if}

		<!-- ── autoplay + turbo: small cream discs ───────────────────────────── -->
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
						g.circle(0, 0, HIT_R);
						g.fill({ color: 0x000000, alpha: 0.001 });
						const on = autoRunning || autoPanel;
						g.circle(0, 0, SMALL_R);
						g.fill({ color: on ? INK : smallFill('auto') });
						g.stroke({ width: 5, color: on ? OCHRE : INK, alignment: 1 });
					}}
				/>
				<Graphics draw={(g: PixiGraphics) => drawAutoIcon(g, SMALL_R * 0.5, autoRunning || autoPanel ? OCHRE : INK)} />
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
					g.circle(0, 0, HIT_R);
					g.fill({ color: 0x000000, alpha: 0.001 });
					g.circle(0, 0, SMALL_R);
					g.fill({ color: stateBet.isTurbo ? INK : smallFill('turbo') });
					g.stroke({ width: 5, color: stateBet.isTurbo ? OCHRE : INK, alignment: 1 });
				}}
			/>
			<Graphics draw={(g: PixiGraphics) => drawBolt(g, SMALL_R * 0.56, stateBet.isTurbo ? OCHRE : INK)} />
		</Container>

		<!-- ── autoplay rounds panel ──────────────────────────────────────── -->
		{#if autoPanel}
			{@const P = { w: 488, h: 288, ...(portrait ? { x: G.W / 2 - 244 * POP, y: G.SPIN.y - G.SPIN.r - 24 - 288 * POP } : G.AUTOPANEL) }}
			<Container x={P.x} y={P.y} scale={POP} eventMode="static" alpha={panelFade} onpointerup={(e) => e.stopPropagation()}>
				<Graphics x={-10} y={-10} draw={(g: PixiGraphics) => plate(g, P.w + 20, P.h + 20, 22, INDIGO, OCHRE, 3)} />
				<Text x={P.w / 2} y={32} anchor={0.5} text={i18nDerived.autoSpin()} style={caption(26, PAPER)} />
				<Text x={P.w / 2} y={60} anchor={0.5} text={stateI18nDerived.translate('NUMBER OF ROUNDS')} style={caption(15, OCHRE)} />
				{#each AUTO_OPTIONS as o, i (o)}
					{@const cx = 16 + (i % 3) * 156}
					{@const cy = 84 + Math.floor(i / 3) * 66}
					{@const sel = stateUi.autoSpinsText === o}
					{@const ink = sel ? INK : PAPER}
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
						<Graphics draw={(g: PixiGraphics) => plate(g, 148, 56, 14, sel ? OCHRE : hover === `r${o}` ? INDIGO_LIFT : INDIGO_DEEP, sel ? PAPER : INDIGO_LIFT, 2)} />
						{#if o === '∞'}
							<Graphics x={74} y={28} draw={(g: PixiGraphics) => drawInfinity(g, 40, ink)} />
						{:else}
							<Text x={74} y={29} anchor={0.5} text={o} style={figure(sel ? 31 : 28, ink)} />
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
					<Graphics draw={(g: PixiGraphics) => plate(g, 148, 56, 14, hover === 'start' ? RED_LIT : RED, INK, 3)} />
					<Text x={74} y={29} anchor={0.5} text={copy('start')} style={caption(22, PAPER)} />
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
				<!-- opaque (at 0.96 the board's symbols showed through, Hypno) -->
				<Graphics x={-8} y={-8} draw={(g: PixiGraphics) => plate(g, MENU.w + 16, MENU.row * MENU_ROWS + 40, 20, INDIGO, OCHRE, 3)} />
				{#each menuRows as row, i (row.k)}
					<Container
						y={12 + i * MENU.row}
						eventMode="static"
						cursor="pointer"
						onpointerover={over(row.k)}
						onpointerout={out}
						onpointerup={() => openModal(row.k)}
					>
						<Rectangle x={8} width={MENU.w - 16} height={MENU.row} alpha={0.001} backgroundColor={0x000000} />
						<Graphics x={14} y={4} visible={hover === row.k} draw={(g: PixiGraphics) => plate(g, MENU.w - 28, MENU.row - 8, 12, INDIGO_LIFT, INDIGO_LIFT, 0)} />
						<Graphics x={46} y={MENU.row / 2} draw={(g: PixiGraphics) => drawRowIcon(g, row.icon, hover === row.k ? OCHRE : PAPER)} />
						<Text x={86} y={MENU.row / 2 + 1} anchor={{ x: 0, y: 0.5 }} text={row.label} style={caption(23, hover === row.k ? OCHRE : PAPER)} />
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
						<Graphics
							x={46}
							y={MENU.row / 2}
							draw={(g: PixiGraphics) => (sl.k === 'sfx' ? drawSpeaker(g, 30, PAPER) : drawNote(g, 30, PAPER))}
						/>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								const y = MENU.row / 2;
								g.roundRect(SLIDER.x0, y - 5, SLIDER.x1 - SLIDER.x0, 10, 5).fill({ color: INDIGO_DEEP });
								g.roundRect(SLIDER.x0, y - 5, Math.max(10, knobX - SLIDER.x0), 10, 5).fill({ color: OCHRE });
								g.circle(knobX, y, 14).fill({ color: PAPER }).stroke({ width: 4, color: INK });
							}}
						/>
					</Container>
				{/each}
			</Container>
		</Container>
	</MainContainer>
	</Container>
{/if}
