<script lang="ts">
	// THE BET BAR, v3: the connected console (collaborator yuping's "第三版",
	// Mummy Mayhem's MummyBar, origin/main f1f4992a) — the buy tile, then one
	// console holding the menu, BALANCE (and WIN beside it while a win shows),
	// the BET box over its level track, the ▲/▼ steppers, Spin, and Auto Spin
	// over Turbo. Geometry in ./mummyBarGeometry.ts, shared with the cast's
	// placement (game/castPlacement.ts) so the figure stands clear of exactly
	// what is drawn here.
	//
	// Hard Time (2026-11-12, Stone 「UI 順便改成新版的」; house-rules D2: new
	// UI = v3, like Pickle Panic): Pickle Panic's copy (wp-banandit, the
	// template's fixes all in) in this game's own dress — the console, the menu
	// and the autoplay panel are nine-sliced from the game's painted
	// rusted-steel plates (PlateSlice, as the free-spin card; flat vector boxes
	// were flagged as low-quality assets in review, 09-29), Spin / Auto / Turbo
	// sit on the riveted steel button plates with the game's thin steel icons,
	// the buy tile is the Buy Bonus plate with a brass padlock, captions in
	// Saira, and hover lights a control in tarnished brass, never grey (house
	// rule 2026-10-01).
	//
	// Carried over from the template fixes (Hypno, Pickle): the click-catcher is
	// mounted for good (an {#if} one is added above the bar by pixi-svelte and
	// swallows Spin and the autoplay panel), Spin stays pressable when the
	// balance is short so the player is told why, the menu's speaker is drawn
	// (no emoji) and its panel is opaque, WIN never sits on BALANCE's caption in
	// a replay, the pop-ups are larger on a phone held upright, ∞ is drawn, and
	// the bar stands on the SCREEN's bottom. This workspace's shared state has
	// one turbo tier, so Turbo is on / off.
	//
	// The behaviour pieces are the shared package's (ButtonBetProvider decides
	// spin / stop, ButtonReplay drives replays, the stake-change cooldown) —
	// only the FACE is ours. Deep imports: this workspace's components-ui-pixi
	// has no customLayout hook, so the game mounts this bar itself
	// (ui/HardTimeUI.svelte).
	import { Tween } from 'svelte/motion';
	import {everyFrame} from '../../game/frameLoop';
	import { MainContainer } from 'components-layout';
	import { OnHotkey } from 'components-shared';
	import { Container, Graphics, Rectangle, Text, Sprite, getContextApp } from 'pixi-svelte';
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
	import { BAR_LABEL_FONT, BAR_VALUE_FONT } from '../../game/fonts';
	import PlateSlice from '../PlateSlice.svelte';
	import { barGroup } from './mummyBarGeometry';

	const props: { gameName: Snippet; logo: Snippet } = $props();
	const context = getContext();
	const pixiApp = getContextApp();

	// ── palette: the game's steel and brass (game/uiTheme.ts, the plates) ──────
	const INK = 0x0b0c0e;
	const STEEL_DEEP = 0x16181b;
	const STEEL_WELL = 0x202327;
	const EDGE = 0x6b7278;
	const LIGHT = 0xe8e4d8;
	const MUTED = 0xa9adb1;
	const BRASS = 0xd8b24a;
	const BRASS_DARK = 0x9a7c4a; // uiTheme.hoverPlateLight
	// the painted plates nine-sliced into the console and the pop-ups:
	// hardTimeUi/ticker_plate.png (1206x165) for the long console,
	// buybonus_plate.png (640²) for the panels (its rim and rivets reach ~96 px)
	const CONSOLE_PLATE = { key: 'hmUiTicker', border: 56 };
	// the pop-ups draw that plate at half size (its rim would otherwise be as
	// thick as a menu row) and keep their content PAD inside the rim
	const PANEL_PLATE = { key: 'hmUiBuyBonus', border: 104, k: 0.5, pad: 34 };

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
	// the steel button plate (hardTimeUi/button_plate.png): its rim fills ~238
	// of 256; the thin icons fill ~70% of theirs
	const RING = $derived((SMALL_R * 2 * 256) / 238);
	const SMALL_ICON = $derived(SMALL_R * 1.22);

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
	// a steel plate under the cursor / held / switched on: lit in brass, never grey
	const plateTint = (k: string, on = false) => (pressed === k ? 0xc9c2b0 : 0xffffff);
	const plateLit = (k: string, on = false) => on || hover === k || pressed === k;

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

	const openBetMenu = (_event: FederatedPointerEvent) => {
		if (!idle || replay) return;
		autoPanel = false;
		stateUi.menuOpen = false;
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
		if (stateBet.isSpaceHold) return;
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
	const menuTop = $derived(PANEL.y - 16 - (MENU.row * MENU_ROWS + 24 + 34) * POP);
	// volume sliders: drag along the track, 0..100
	let dragging = $state<'sfx' | 'music' | null>(null);
	const SLIDER = { x0: 96, x1: 340 };
	const sliders = $derived([
		{ k: 'sfx' as const, value: stateSound.volumeValueSoundEffect },
		{ k: 'music' as const, value: stateSound.volumeValueMusic },
	]);
	const menuRows = $derived([
		{ k: 'gameRules' as const, label: i18nDerived.info(), icon: 'hmIconInfo' },
		{ k: 'payTable' as const, label: i18nDerived.payTable(), icon: 'hmIconPayTable' },
		{ k: 'settings' as const, label: i18nDerived.settings(), icon: 'hmIconSettings' },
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
		let last=performance.now();
		return everyFrame(()=>{
			const now=performance.now(),dt=Math.max(0,Math.min(.05,(now-last)/1000));last=now;
			if(spinning)spinAngle+=1.25*dt;
			else if(spinAngle%(Math.PI*2)!==0){
				const rest=Math.ceil(spinAngle/(Math.PI*2))*Math.PI*2;
				spinAngle=Math.min(rest,spinAngle+3.75*dt);
			}
		});
	});
	// the spin plate's well is centred in its art (hardTimeUi/spin_plate.png)
	const SPIN_FACE_Y = 0;

	// ── drawing helpers ────────────────────────────────────────────────────────
	const caption = (size: number, fill: number) => ({ fontFamily: BAR_LABEL_FONT, fontWeight: '700' as const, fontSize: size, fill, letterSpacing: 1 });
	const figure = (size: number, fill: number) => ({ fontFamily: BAR_VALUE_FONT, fontWeight: '700' as const, fontSize: size, fill });

	// a soft drop shadow under a plate, so the console stands off the scene
	const drawShadow = (g: PixiGraphics, x: number, y: number, w: number, h: number, r: number) => {
		g.roundRect(x + 6, y + 8, w, h, r);
		g.fill({ color: INK, alpha: 0.45 });
	};

	// a padlock in brass: the buy tile's glyph (house rule: each game's own,
	// legible at 64 px — the prison's lock, as the Hot Miami heart was Capo's)
	const drawPadlock = (g: PixiGraphics, size: number, lit: boolean) => {
		g.clear();
		const k = size / 100;
		// shackle
		g.moveTo(-24 * k, -2 * k);
		g.lineTo(-24 * k, -24 * k);
		g.arc(0, -24 * k, 24 * k, Math.PI, 0);
		g.lineTo(24 * k, -2 * k);
		g.stroke({ width: 15 * k, color: INK, cap: 'round' });
		g.moveTo(-24 * k, -2 * k);
		g.lineTo(-24 * k, -24 * k);
		g.arc(0, -24 * k, 24 * k, Math.PI, 0);
		g.lineTo(24 * k, -2 * k);
		g.stroke({ width: 8 * k, color: 0xb8bec4, cap: 'round' });
		// body
		g.roundRect(-38 * k, -6 * k, 76 * k, 58 * k, 10 * k);
		g.fill({ color: lit ? 0xf0cf6a : BRASS });
		g.stroke({ width: 6 * k, color: INK });
		g.roundRect(-30 * k, 1 * k, 60 * k, 10 * k, 4 * k);
		g.fill({ color: 0xffffff, alpha: 0.28 });
		// keyhole
		g.circle(0, 16 * k, 8 * k);
		g.fill({ color: INK });
		g.poly([-5 * k, 18 * k, 5 * k, 18 * k, 7 * k, 38 * k, -7 * k, 38 * k]);
		g.fill({ color: INK });
	};

	// ▲/▼ as the steel icons draw: a light stroke over a fat ink line
	const drawChevron = (g: PixiGraphics, upward: boolean, color: number) => {
		g.clear();
		const w = 22;
		const h = 20 * (upward ? -1 : 1);
		for (const [width, c] of [
			[19, INK],
			[9, color],
		] as const) {
			g.moveTo(-w, -h / 2);
			g.lineTo(0, h / 2);
			g.lineTo(w, -h / 2);
			g.stroke({ width, color: c, cap: 'round', join: 'round' });
		}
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
		g.fill({ color: MUTED });
		g.stroke({ width: 2.6 * k, color: INK, join: 'round' });
		for (const r of [5.5, 10]) {
			const a = 0.75;
			g.moveTo((2 + Math.cos(-a) * r) * k, Math.sin(-a) * r * k);
			g.arc(2 * k, 0, r * k, -a, a);
			g.stroke({ width: 4.6 * k, color: INK, cap: 'round' });
			g.moveTo((2 + Math.cos(-a) * r) * k, Math.sin(-a) * r * k);
			g.arc(2 * k, 0, r * k, -a, a);
			g.stroke({ width: 2 * k, color: MUTED, cap: 'round' });
		}
	};

	// a quaver for the music row, steel on ink like the icon set
	const drawNote = (g: PixiGraphics, size: number) => {
		g.clear();
		const k = size / 24;
		for (const [extra, c] of [
			[2.6, INK],
			[0, MUTED],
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
		<!-- ── buy tile: the brass padlock on the Buy Bonus plate ───────────────── -->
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
				{#if hover === 'buy' && !buyDisabled}
					<Graphics
						draw={(g: PixiGraphics) => {
							g.clear();
							for (let k = 6; k >= 1; k--) {
								const e = k * 4;
								g.roundRect(-BUY.w / 2 - e, -BUY.h / 2 - e, BUY.w + e * 2, BUY.h + e * 2, BUY.r + e);
								g.fill({ color: BRASS, alpha: 0.09 });
							}
						}}
					/>
				{/if}
				<Graphics draw={(g: PixiGraphics) => { g.clear(); drawShadow(g, -BUY.w / 2, -BUY.h / 2, BUY.w, BUY.h, BUY.r); }} />
				<Sprite key="hmUiBuyBonus" anchor={0.5} width={BUY.w * 1.06} height={BUY.h * 1.06} tint={pressed === 'buy' ? 0xc9c2b0 : 0xffffff} />
				<Graphics y={-4} draw={(g: PixiGraphics) => drawPadlock(g, BUY.h * 0.62, hover === 'buy' && !buyDisabled)} />
				{#if activation}
					<Container y={BUY.h / 2 - 22}>
						<Graphics
							draw={(g: PixiGraphics) => {
								g.clear();
								g.roundRect(-44, -15, 88, 30, 15);
								g.fill({ color: INK });
							}}
						/>
						<Text anchor={0.5} text="ON" style={caption(20, BRASS)} />
					</Container>
				{/if}
			</Container>
		{/if}

		<!-- ── console ────────────────────────────────────────────────────── -->
		<Graphics draw={(g: PixiGraphics) => { g.clear(); drawShadow(g, PANEL.x, PANEL.y, PANEL.w, PANEL.h, PANEL.r); }} />
		<PlateSlice key={CONSOLE_PLATE.key} border={CONSOLE_PLATE.border} x={PANEL.x - 6} y={PANEL.y - 6} width={PANEL.w + 12} height={PANEL.h + 12} />

		<!-- menu: the steel bars, the steel cross while the menu is open -->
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
			{#if hover === 'menu' || stateUi.menuOpen}
				<Graphics
					draw={(g: PixiGraphics) => {
						g.clear();
						g.circle(0, 0, 40);
						g.fill({ color: BRASS_DARK, alpha: 0.6 });
					}}
				/>
			{/if}
			<Sprite key={stateUi.menuOpen ? 'hmIconMenuExit' : 'hmIconMenu'} anchor={0.5} width={74} height={74} />
		</Container>

		<!-- balance, and the win beside it while one is showing -->
		<Container x={BAL_X} y={MID} scale={readoutScale}>
			<Text
				y={-25}
				anchor={{ x: 0, y: 0.5 }}
				text={i18nDerived.balance()}
				style={caption(21, MUTED)}
				onresize={({ width }) => (balanceLabelWidth = width)}
			/>
			<Text
				y={14}
				anchor={{ x: 0, y: 0.5 }}
				text={replay ? '—' : balanceText}
				style={figure(40, LIGHT)}
				onresize={({ width }) => (balanceWidth = width)}
			/>
			{#if showWin}
				<Text x={winX} y={-25} anchor={{ x: 0, y: 0.5 }} text={i18nDerived.win()} style={caption(21, BRASS)} />
				<Text
					x={winX}
					y={14}
					anchor={{ x: 0, y: 0.5 }}
					text={winText}
					style={figure(40, BRASS)}
					onresize={({ width }) => (winWidth = width)}
				/>
			{/if}
		</Container>

		<!-- bet box: label, stake, level track — a dark well in the steel -->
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
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					g.roundRect(0, 0, BETBOX.w, BETBOX.h, BETBOX.r);
					g.fill({ color: betLit ? 0x2e2a22 : STEEL_DEEP });
					g.stroke({ width: 3, color: betLit ? BRASS_DARK : EDGE });
					// level track
					g.roundRect(8, BETBOX.h - 13, BETBOX.w - 16, 7, 3.5);
					g.fill({ color: STEEL_WELL });
					g.roundRect(8, BETBOX.h - 13, Math.max(14, (BETBOX.w - 16) * levelFrac), 7, 3.5);
					g.fill({ color: BRASS });
				}}
			/>
			<Text x={BETBOX.w / 2} y={27} anchor={0.5} text={i18nDerived.betAmount()} style={caption(20, BRASS)} />
			<Text
				x={BETBOX.w / 2}
				y={62}
				anchor={0.5}
				scale={betValueScale}
				text={numberToCurrencyString(stateBetDerived.betCost())}
				style={figure(38, LIGHT)}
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
					<Graphics draw={(g: PixiGraphics) => drawChevron(g, c.dir > 0, pressed === c.k ? BRASS_DARK : hover === c.k && !c.dis ? BRASS : MUTED)} />
				</Container>
			{/each}
		{/if}

		<!-- ── spin: the riveted steel spin plate ──────────────────────────────── -->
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
						{#if hover === 'spin' && !dis}
							<Graphics
								draw={(g: PixiGraphics) => {
									g.clear();
									for (let k = 6; k >= 1; k--) {
										g.roundRect(-SPIN.r - k * 4, -SPIN.r - k * 4, SPIN.r * 2 + k * 8, SPIN.r * 2 + k * 8, SPIN.r * 0.42 + k * 4);
										g.fill({ color: BRASS, alpha: 0.08 });
									}
								}}
							/>
						{/if}
						<Graphics draw={(g: PixiGraphics) => { g.clear(); drawShadow(g, -SPIN.r, -SPIN.r, SPIN.r * 2, SPIN.r * 2, SPIN.r * 0.42); }} />
						<Sprite
							key="capoUiSpin"
							anchor={0.5}
							width={SPIN.r * 2.12 * (pressed === 'spin' ? 0.97 : 1)}
							height={SPIN.r * 2.12 * (pressed === 'spin' ? 0.97 : 1)}
							tint={pressed === 'spin' ? 0xc9c2b0 : 0xffffff}
							alpha={dis ? 0.6 : 1}
						/>
						{#if autoRunning}
							<!-- the rounds left, and under them the run's size, on an ink tag -->
							<Container y={SPIN_FACE_Y}>
								<Graphics
									draw={(g: PixiGraphics) => {
										g.clear();
										const q = SPIN.r * 0.52;
										g.roundRect(-q, -q, q * 2, q * 2, SPIN.r * 0.14);
										g.fill({ color: hover === 'spin' ? BRASS_DARK : INK });
									}}
								/>
								{#if stateBet.autoSpinsCounter === Infinity}
									<Graphics y={-SPIN.r * 0.1} draw={(g: PixiGraphics) => drawInfinity(g, SPIN.r * 0.66, LIGHT)} />
								{:else}
									<Text
										y={-SPIN.r * 0.1}
										anchor={0.5}
										text={String(stateBet.autoSpinsCounter)}
										style={figure(stateBet.autoSpinsCounter > 99 ? SPIN.r * 0.4 : SPIN.r * 0.52, LIGHT)}
									/>
								{/if}
								{#if autoRunSize === '∞'}
									<Graphics y={SPIN.r * 0.34} draw={(g: PixiGraphics) => drawInfinity(g, SPIN.r * 0.22, BRASS)} />
								{:else}
									<Text y={SPIN.r * 0.35} anchor={0.5} text={autoRunSize} style={caption(SPIN.r * 0.15, BRASS)} />
								{/if}
							</Container>
						{:else}
							<Container y={SPIN_FACE_Y} rotation={spinAngle} alpha={stopping || dis ? 0.4 : 1}>
								<Sprite key="htBarIconSpin" anchor={0.5} width={SPIN.r * 1.18} height={SPIN.r * 1.18} />
							</Container>
							{#if autoPanel && !stopping}
								<!-- autoplay armed: Spin now starts the run -->
								<Graphics
									draw={(g: PixiGraphics) => {
										g.clear();
										const tr = SPIN.r * 0.2;
										g.poly([-tr * 0.55, -tr, tr * 0.95, 0, -tr * 0.55, tr]);
										g.fill({ color: BRASS });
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

		<!-- ── autoplay + turbo: the steel button plates ────────────────────────── -->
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
					}}
				/>
				{#if plateLit('auto', autoRunning || autoPanel)}
					<Graphics draw={(g: PixiGraphics) => { g.clear(); for (let k = 5; k >= 1; k--) { g.roundRect(-RING / 2 - k * 3, -RING / 2 - k * 3, RING + k * 6, RING + k * 6, RING * 0.24 + k * 3); g.fill({ color: BRASS, alpha: 0.1 }); } }} />
				{/if}
				<Sprite key="capoUiButton" anchor={0.5} width={RING} height={RING} tint={plateTint('auto')} />
				<Sprite key="hmIconAutoSpin" anchor={0.5} width={SMALL_ICON} height={SMALL_ICON} tint={autoRunning || autoPanel ? BRASS : 0xffffff} />
			</Container>
		{/if}
		<Container
			x={replay && !portrait ? G.AUTO.x : G.TURBO.x}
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
			<Graphics
				draw={(g: PixiGraphics) => {
					g.clear();
					g.circle(0, 0, HIT_R);
					g.fill({ color: 0x000000, alpha: 0.001 });
				}}
			/>
			{#if plateLit('turbo', stateBet.isTurbo)}
				<Graphics draw={(g: PixiGraphics) => { g.clear(); for (let k = 5; k >= 1; k--) { g.roundRect(-RING / 2 - k * 3, -RING / 2 - k * 3, RING + k * 6, RING + k * 6, RING * 0.24 + k * 3); g.fill({ color: BRASS, alpha: 0.1 }); } }} />
			{/if}
			<Sprite key="capoUiButton" anchor={0.5} width={RING} height={RING} tint={plateTint('turbo')} />
			<Sprite key="htBarIconTurbo" anchor={0.5} width={SMALL_ICON} height={SMALL_ICON} tint={stateBet.isTurbo ? BRASS : 0xffffff} />
		</Container>

		<!-- ── autoplay rounds panel ──────────────────────────────────────── -->
		{#if autoPanel}
			{@const P = { w: 488, h: 288, ...(portrait ? { x: G.W / 2 - 244 * POP, y: G.SPIN.y - G.SPIN.r - 24 - 288 * POP } : G.AUTOPANEL) }}
			<Container x={P.x} y={P.y} scale={POP} eventMode="static" alpha={panelFade} onpointerup={(e) => e.stopPropagation()}>
				{@const pad = PANEL_PLATE.pad}
				{@const k = PANEL_PLATE.k}
				<Graphics draw={(g: PixiGraphics) => { g.clear(); drawShadow(g, -pad, -pad, P.w + pad * 2, P.h + pad * 2, 26); }} />
				<Container scale={k}>
					<PlateSlice key={PANEL_PLATE.key} border={PANEL_PLATE.border} x={-pad / k} y={-pad / k} width={(P.w + pad * 2) / k} height={(P.h + pad * 2) / k} />
				</Container>
				<Text x={P.w / 2} y={32} anchor={0.5} text={i18nDerived.autoSpin()} style={caption(26, LIGHT)} />
				<Text x={P.w / 2} y={60} anchor={0.5} text={stateI18nDerived.translate('NUMBER OF ROUNDS')} style={caption(15, MUTED)} />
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
								g.fill({ color: sel ? BRASS : hover === `r${o}` ? 0x3a3428 : STEEL_DEEP });
								g.stroke({ width: 3, color: sel || hover === `r${o}` ? BRASS_DARK : EDGE });
							}}
						/>
						{#if o === '∞'}
							<Graphics x={74} y={28} draw={(g: PixiGraphics) => drawInfinity(g, 40, sel ? INK : LIGHT)} />
						{:else}
							<Text x={74} y={30} anchor={0.5} text={o} style={figure(28, sel ? INK : LIGHT)} />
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
							g.fill({ color: hover === 'start' ? 0xf0cf6a : BRASS });
							g.stroke({ width: 3, color: INK });
						}}
					/>
					<Text x={74} y={30} anchor={0.5} text="START" style={caption(22, INK)} />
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
				<!-- opaque: at 0.96 the board's symbols showed through (Hypno) -->
				{@const pad = PANEL_PLATE.pad}
				{@const k = PANEL_PLATE.k}
				{@const mh = MENU.row * MENU_ROWS + 24}
				<Graphics draw={(g: PixiGraphics) => { g.clear(); drawShadow(g, -pad, -pad, MENU.w + pad * 2, mh + pad * 2, 26); }} />
				<Container scale={k}>
					<PlateSlice key={PANEL_PLATE.key} border={PANEL_PLATE.border} x={-pad / k} y={-pad / k} width={(MENU.w + pad * 2) / k} height={(mh + pad * 2) / k} />
				</Container>
				{#each menuRows as row, i (row.k)}
					<Container
						y={12 + i * MENU.row}
						eventMode="static"
						cursor="pointer"
						onpointerover={over(row.k)}
						onpointerout={out}
						onpointerup={() => openModal(row.k)}
					>
						<Rectangle x={8} width={MENU.w - 16} height={MENU.row} alpha={hover === row.k ? 0.5 : 0.001} backgroundColor={BRASS_DARK} />
						<Sprite key={row.icon} anchor={0.5} x={46} y={MENU.row / 2} width={50} height={50} />
						<Text x={86} y={MENU.row / 2 + 1} anchor={{ x: 0, y: 0.5 }} text={row.label} style={caption(23, hover === row.k ? BRASS : LIGHT)} />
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
								g.fill({ color: STEEL_DEEP });
								g.stroke({ width: 2, color: EDGE });
								const x = SLIDER.x0 + ((SLIDER.x1 - SLIDER.x0) * sl.value) / 100;
								g.roundRect(SLIDER.x0, y - 5, Math.max(10, x - SLIDER.x0), 10, 5);
								g.fill({ color: BRASS });
								g.circle(x, y, 13);
								g.fill({ color: LIGHT });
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
