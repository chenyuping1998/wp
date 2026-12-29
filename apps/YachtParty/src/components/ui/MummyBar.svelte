<script lang="ts">
	// THE BET BAR, v3: the connected console (collaborator yuping's "第三版",
	// Mummy Mayhem's MummyBar, origin/main f1f4992a), as Hypno Monkey runs it
	// (wp-hypno 71566881) — the buy tile, then one console holding the menu,
	// BALANCE (and WIN beside it while a win shows), the BET box over its level
	// track, the ▲/▼ steppers, Spin, and Auto Spin over Turbo. Geometry in
	// ./mummyBarGeometry.ts, shared with game/stageLayout.ts so the board and the
	// cast stand clear of exactly what is drawn here.
	//
	// Ahoy Sweetheart (art batch B, 2026-12-06): v3's behaviour, dressed in this game's
	// painted kit - console and ring plates (ypUi*), glyph icons, the buy tile's own art.
	// Hover lights a control's own plate, never a white box (house rule 2026-10-01).
	//
	// 2026-12-07, Stone: "re-lay out like Sumo Monkey now". Hairpin Heat's v13 bar, this same
	// v3 layout, was rejected "Poor bet UI bar" (12-06: ~6 px captions, small stacked steppers,
	// no WIN until a win, a long empty run between BALANCE and BET, a buy tile without words).
	// The console's inside is now Sumo's (passed 12-03): BALANCE, WIN (always there, lit while a
	// win shows) and BET each in its own labelled plate from the kit, − and + either side of
	// BET (portrait: either side of Spin), larger round buttons, BUY BONUS on two lines. The
	// buy tile, the console and Spin keep their places (see ./mummyBarGeometry.ts). This
	// game only: house rule D2's v3 default is unchanged.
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
	// the poster's navy (the plates' outline, the cards' ink): the readout captions
	const NAVY = 0x1d2f4f;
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
	const CELL_Y = $derived(G.CELL_Y);
	const CELL_H = $derived(G.CELL_H);
	const BETBOX = $derived({ x: G.BET.x, y: G.CELL_Y, w: G.BET.w, h: G.CELL_H });
	const SPIN = $derived(G.SPIN);
	const SMALL_R = $derived(G.SMALL_R);
	// touch targets reach past the drawn disc: ~44 CSS px on a phone either way
	const HIT_R = $derived(SMALL_R + 18);
	// ...but Auto Spin and Turbo stand 82 apart (portrait 122, with + beside Auto), so whole discs overlapped and the
	// later-added Turbo took the bottom of Auto's ring (self-check 12-07 [193]). Each disc is cut flat halfway to its
	// neighbour (and, in portrait, at the edge of +'s own touch box).
	const hitDisc = (g: PixiGraphics, r: number, c: { l?: number; r?: number; t?: number; b?: number }) => {
		const pts: number[] = [];
		for (let i = 0; i < 48; i++) {
			const a = (i / 48) * Math.PI * 2;
			pts.push(Math.max(-(c.l ?? r), Math.min(c.r ?? r, Math.cos(a) * r)), Math.max(-(c.t ?? r), Math.min(c.b ?? r, Math.sin(a) * r)));
		}
		g.poly(pts).fill({ color: 0x000000, alpha: 0.001 });
	};
	const AUTO_CUT = $derived(
		portrait ? { l: G.AUTO.x - (G.INC.x + G.STEP_R + 6), r: (G.TURBO.x - G.AUTO.x) / 2 } : { b: (G.TURBO.y - G.AUTO.y) / 2 },
	);
	const TURBO_CUT = $derived(portrait ? { l: (G.TURBO.x - G.AUTO.x) / 2 } : { t: (G.TURBO.y - G.AUTO.y) / 2 });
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
	// 12-08 (package QA): a key showing ON lit nothing on hover; it now takes the paler ON face (design/make_lit_buttons.py)
	const ringKey = (k: string, on = false) =>
		pressed === k ? 'ypUiButtonPress' : on ? (hover === k ? 'ypUiButtonOnHover' : 'ypUiButtonOn') : hover === k ? 'ypUiButtonHover' : 'ypUiButton';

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
	const showWin = $derived(stateBet.winBookEventAmount > 0);
	// WIN is always on the console (Sumo): $0.00 between wins, counting up while one shows
	const winText = $derived(showWin ? bookEventAmountToCountUpString(winTween.current, stateBet.winBookEventAmount) : numberToCurrencyString(0));
	// "Labels overlapping on large amounts" has come back from certification before
	// (Engine [219]): every caption and figure shrinks to its own plate's width when it
	// would outgrow it (a nine-figure Gold Coin balance, MX$, a long German caption).
	const CELL_PAD = 30;
	let widths = $state<Record<string, number>>({});
	// pixi-svelte's Text reports text.width, which already includes the scale fit() gave it: measured as-is, a fitted
	// figure read back as fitting, came out at full size and overflowed, then shrank again — alternating on every change
	// of the figure (self-check 12-07 [219]). `applied` keeps the scale each text was last given (plain, not reactive), so
	// the width is turned back into the unscaled one.
	const applied: Record<string, number> = {};
	const fit = (k: string, w: number) => (applied[k] = Math.min(1, (w - CELL_PAD) / Math.max(1, widths[k] ?? 1)));
	const measure = (k: string) => ({ width }: { width: number }) => (widths[k] = width / (applied[k] || 1));
	// Replay (self-check 12-07 [174]; Deadwood review 10-04: "the bar next to Replay lacked the card's info"): the console
	// carries all six rows of the replay card (stateReplay.summary, written by ReplayIntro) for as long as the replay is
	// on screen, in a 3 × 2 grid of half-height plates (caption over figure, as the readouts), where BALANCE / WIN / BET
	// (and − / +) stand. Each caption fits its own plate's width (fit / measure, CELL_PAD): German and Russian captions
	// run to 24 letters, and one shared scale on one line had shrunk every row to ~4 px at 1000×452.
	const replayRows = $derived(replay ? stateReplay.summary : []);
	const RG = $derived.by(() => {
		const x0 = G.BAL.x;
		const x1 = portrait ? G.BET.x + G.BET.w : G.INC.x + G.STEP_R;
		const gap = 10;
		return { x0, w: (x1 - x0 - gap * 2) / 3, h: (G.CELL_H - 6) / 2, gap };
	});
	// R1 (12-10 self-check): the caption + figure block sat low on the cream face, 2.1-2.5 px at 1440x900 (box scale 0.75)
	// and 1.0-1.4 px at 425x812 (0.394), measured from screenshots column by column (qa/2026-12-10-v11-fixes/runtime/
	// r1_measure.py). A 3-unit lift centred the wide bar (residual within 0.3 px) but left the portrait one 0.5 px low, so
	// the portrait lift is 4.3 units. Both plate drawings (ypUiOpt, ypUiOptOn) have their face centred in the texture (rows
	// 21-125 and 8-138 of 147): the face centre is the plate's centre lit or not, and one lift serves both. Applied to the
	// caption and the figure alike, so their spacing is unchanged.
	const READOUT_LIFT = $derived(portrait ? 4.3 : 3);
	const readouts = $derived([
		{ k: 'bal', c: G.BAL, label: i18nDerived.balance(), value: replay ? '—' : balanceText, lit: false },
		{ k: 'win', c: G.WIN, label: i18nDerived.win(), value: winText, lit: showWin },
	]);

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
	const STEP = $derived(G.STEP_R * 2);
	// inside the FREE GAME or the BONUS: the stake is fixed, the navy BET plate stays at full
	// strength (at 0.55 it went grey over the cream console, 12-07)
	const inFeature = $derived(stateUi.freeSpinCounterShow);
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
	// BUY BONUS on two lines, split at the space that evens them out (one line for a
	// language that writes it without one), each line filling the tile's width: on one line
	// the caption came out ~6 px tall at 1000x452 (Hairpin's diagnosis named its own buy
	// button for having no readable words). The logical order is kept: the first word on top.
	const buyLines = $derived.by(() => {
		const words = i18nDerived.buyBonus().trim().split(/\s+/);
		if (words.length < 2) return [words.join(' ')];
		let best = 1;
		let bestD = Infinity;
		for (let i = 1; i < words.length; i++) {
			const d = Math.abs(words.slice(0, i).join(' ').length - words.slice(i).join(' ').length);
			if (d < bestD) [best, bestD] = [i, d];
		}
		return [words.slice(0, best).join(' '), words.slice(best).join(' ')];
	});
	const BUY_FONT = $derived(portrait ? 30 : 32);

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
		{ k: 'gameRules' as const, label: i18nDerived.info(), icon: 'ypIconInfo' },
		{ k: 'payTable' as const, label: i18nDerived.payTable(), icon: 'ypIconPayTable' },
		{ k: 'settings' as const, label: i18nDerived.settings(), icon: 'ypIconSettings' },
	]);
	const writeVolume = (which: 'sfx' | 'music', v: number) => {
		if (which === 'sfx') stateSound.volumeValueSoundEffect = v;
		else stateSound.volumeValueMusic = v;
	};
	const setVolume = (which: 'sfx' | 'music', localX: number) =>
		writeVolume(which, Math.round(Math.max(0, Math.min(1, (localX - SLIDER.x0) / (SLIDER.x1 - SLIDER.x0))) * 100));
	// 12-08 (package QA): the speaker / note is a mute key. A tap drops that volume to 0 (the icon takes its muted look),
	// the next tap brings back the level it had (full if it was dragged to 0).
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



	// ∞, drawn: neither Josefin Sans nor Nunito Black has the glyph, and the fallback face's
	// sits small and low beside the figures. A lemniscate `w` wide.
	/** the painted glyphs (art batch C ypGlyph*, 256 px squares whose ink spans 251 px): the sprite's side for a glyph
	 *  whose ink is `ink` units across (the size the code-drawn infinity, stop square, play triangle and note had).
	 *  Navy ink: they sit on the spin disc's paper face and the cream chips only. */
	const glyph = (ink: number) => (ink * 256) / 251;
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
				<PaintedPlate key={hover === 'buy' && !buyDisabled ? 'ypUiBuyHover' : 'ypUiBuy'} centred width={BUY.w} height={BUY.h} border={0.42} tint={pressed === 'buy' ? 0xd8c8a8 : 0xffffff} />
				<!-- the buy tile's art: the buys open the FREE GAME or the BONUS -->
				<Sprite key="ypS" anchor={0.5} y={-BUY.h * (buyLines.length > 1 ? 0.22 : 0.12)} width={BUY.h * (buyLines.length > 1 ? 0.4 : 0.5)} height={BUY.h * (buyLines.length > 1 ? 0.4 : 0.5)} />
				{#each buyLines as line, i (i)}
					<Text
						anchor={0.5}
						y={BUY.h * (buyLines.length > 1 ? 0.08 + i * 0.185 : 0.25)}
						scale={fit(`buy${i}`, BUY.w - 6)}
						text={line}
						style={caption(BUY_FONT, INK)}
						onresize={measure(`buy${i}`)}
					/>
				{/each}
				{#if activation}
					<Container x={BUY.w / 2 - 34} y={-BUY.h / 2 + 22}>
						<PaintedPlate key="ypUiBetBox" centred width={72} height={32} border={0.26} />
						<Text anchor={0.5} text="ON" style={caption(20, MUSTARD)} />
					</Container>
				{/if}
			</Container>
		{/if}

		<!-- ── console ────────────────────────────────────────────────────── -->
		<!-- the painted console: riveted timber round cream paper (12-03: was a code-drawn printed panel) -->
		<PaintedPlate key="ypUiConsole" x={PANEL.x} y={PANEL.y} width={PANEL.w} height={PANEL.h} border={0.62} />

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
			<Rectangle anchor={0.5} width={G.MENU_R * 2 + 8} height={G.MENU_R * 2 + 8} alpha={0.001} backgroundColor={0x000000} />
			<!-- hover / open: the key's own painted face lights (12-08 package QA: a second, larger rope ring stacked behind it
			     read as a doubled, offset frame) -->
			<Sprite
				key={(stateUi.menuOpen ? 'ypIconMenuExit' : 'ypIconMenu') + (hover === 'menu' || stateUi.menuOpen ? 'Lit' : '')}
				anchor={0.5}
				width={G.MENU_R * 2}
				height={G.MENU_R * 2}
			/>
		</Container>

		{#if replayRows.length}
			<!-- replay: the card's six rows (mode, base bet, cost multiplier, total cost, payout multiplier, total win) -->
			{#each replayRows as row, i (row.label)}
				<Container x={RG.x0 + Math.floor(i / 2) * (RG.w + RG.gap)} y={CELL_Y + (i % 2) * (RG.h + 6)}>
					<PaintedPlate key={row.tone === 'win' ? 'ypUiOptOn' : 'ypUiOpt'} x={0} y={0} width={RG.w} height={RG.h} border={0.4} />
					<Text
						x={RG.w / 2}
						y={RG.h * 0.3}
						anchor={0.5}
						scale={fit(`rl${i}`, RG.w)}
						text={row.label.toUpperCase()}
						style={caption(G.LABEL * 0.62, NAVY)}
						onresize={measure(`rl${i}`)}
					/>
					<Text
						x={RG.w / 2}
						y={RG.h * 0.7}
						anchor={0.5}
						scale={fit(`rv${i}`, RG.w)}
						text={row.value}
						style={figure(G.VALUE * 0.56, INK)}
						onresize={measure(`rv${i}`)}
					/>
				</Container>
			{/each}
		{:else}
		<!-- BALANCE and WIN: each figure in its own labelled plate (Sumo), the caption over the
		     amount, both centred; WIN is always there and its plate lights while a win shows -->
		{#each readouts as cell (cell.k)}
			<Container x={cell.c.x} y={CELL_Y}>
				<PaintedPlate key={cell.lit ? 'ypUiOptOn' : 'ypUiOpt'} x={0} y={0} width={cell.c.w} height={CELL_H} border={0.5} />
				<Text
					x={cell.c.w / 2}
					y={CELL_H * 0.285 - READOUT_LIFT}
					anchor={0.5}
					scale={fit(`${cell.k}L`, cell.c.w)}
					text={cell.label}
					style={caption(G.LABEL, cell.k === 'win' && !cell.lit ? RED : NAVY)}
					onresize={measure(`${cell.k}L`)}
				/>
				<Text
					x={cell.c.w / 2}
					y={CELL_H * 0.645 - READOUT_LIFT}
					anchor={0.5}
					scale={fit(`${cell.k}V`, cell.c.w)}
					text={cell.value}
					style={figure(G.VALUE, INK)}
					onresize={measure(`${cell.k}V`)}
				/>
			</Container>
		{/each}

		<!-- BET: the navy plate (lit twin on hover), caption, stake and its level track; opens
		     the amount list -->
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
			<PaintedPlate key={betLit ? 'ypUiBetBoxLit' : 'ypUiBetBox'} x={0} y={0} width={BETBOX.w} height={BETBOX.h} border={0.42} />
			<PaintedPlate key="ypUiTrough" x={22} y={BETBOX.h - 17} width={BETBOX.w - 44} height={8} border={0.08} />
			<PaintedPlate key="ypUiTroughFill" x={22} y={BETBOX.h - 17} width={Math.max(16, (BETBOX.w - 44) * levelFrac)} height={8} border={0.08} />
			<Text
				x={BETBOX.w / 2}
				y={BETBOX.h * 0.29}
				anchor={0.5}
				scale={fit('betL', BETBOX.w)}
				text={i18nDerived.betAmount()}
				style={caption(G.LABEL, betLit ? PAPER : MUSTARD)}
				onresize={measure('betL')}
			/>
			<Text
				x={BETBOX.w / 2}
				y={BETBOX.h * 0.59}
				anchor={0.5}
				scale={fit('betV', BETBOX.w)}
				text={numberToCurrencyString(stateBetDerived.betCost())}
				style={figure(G.VALUE, PAPER)}
				onresize={measure('betV')}
			/>
		</Container>
		{/if}

		<!-- stake up / down (not in a FREE GAME / BONUS: the stake cannot change there, and the
		     dimmed pair read as broken buttons beside the plates) -->
		{#if !replay && !inFeature}
			{#each steppers as c (c.k)}
				<Container
					x={c.x}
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
					<Rectangle anchor={0.5} width={STEP + 12} height={STEP + 12} alpha={0.001} backgroundColor={0x000000} />
					<!-- the painted ± buttons (12-03: were code-drawn chevrons; 12-07: either side of BET, Sumo's size) -->
					<!-- 12-08 (package QA): hover lights the key's own face instead of growing it 4 % -->
					<Sprite
						key={(c.dir > 0 ? 'ypIconIncrease' : 'ypIconDecrease') + (hover === c.k && !c.dis ? 'Lit' : '')}
						anchor={0.5}
						width={STEP}
						height={STEP}
						tint={pressed === c.k ? 0xd8c8a8 : 0xffffff}
						alpha={c.dis ? 0.45 : 1}
					/>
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
					     would also end autoplay; Space-hold play keeps its key. Nor while the bar's own menu is open (it is not a
					     modal; self-check 12-07) -->
					<OnHotkey hotkey="Space" disabled={stateConfig.jurisdiction.disabledSpacebar || stateModal.modal !== null || stateUi.menuOpen || autoPanel || (cannotAfford && !explains) || (!!fx.bigWin && !stateBet.isSpaceHold)} onpress={press} />
					<!-- Engine [228]/[104] (as Tunnel Teller v42, 12-26): with the rounds panel open Space only closes it - it used
					     to start the preselected rounds. Clicking Spin still starts them: that is the panel's own confirm. Kept
					     after the hotkey above, or the press that closes the panel would also bet. -->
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
								? pressed === 'spin' && !dis ? 'ypUiButtonPress' : hover === 'spin' && !dis ? 'ypUiButtonHover' : 'ypUiButton'
								: dis ? 'ypUiSpinDisabled' : pressed === 'spin' ? 'ypUiSpinPress' : hover === 'spin' ? 'ypUiSpinHover' : 'ypUiSpin'}
							anchor={0.5}
							width={SPIN.r * 2.08}
							height={SPIN.r * 2.08}
							alpha={plain && dis ? 0.6 : 1}
						/>
						{#if autoRunning}
							<!-- the rounds left, in ink on the disc's paper face -->
							{#if stateBet.autoSpinsCounter === Infinity}
								<Sprite key={hover === 'spin' ? 'ypGlyphInfinityRed' : 'ypGlyphInfinity'} y={SPIN_FACE_Y} anchor={0.5} width={glyph(SPIN.r * 0.72)} height={glyph(SPIN.r * 0.72)} />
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
								<Sprite key="ypGlyphStop" y={SPIN_FACE_Y} anchor={0.5} width={glyph(SPIN.r * 0.54)} height={glyph(SPIN.r * 0.54)} alpha={dis ? 0.6 : 1} />
							{/if}
							{#if autoPanel && !stopping}
								<!-- autoplay armed: Spin now starts the run -->
								<!-- the painted triangle (coral, ink edge), as tall as the drawn one was (0.68 r) and centred where it was -->
								<Sprite key="ypGlyphPlay" x={SPIN.r * 0.068} y={SPIN_FACE_Y} anchor={0.5} width={glyph(SPIN.r * 0.68)} height={glyph(SPIN.r * 0.68)} />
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
						hitDisc(g, HIT_R, AUTO_CUT);
					}}
				/>
				<Sprite key={ringKey('auto', autoRunning || autoPanel)} anchor={0.5} width={RING} height={RING} />
				<Sprite key="ypIconAutoSpin" anchor={0.5} width={SMALL_ICON} height={SMALL_ICON} />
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
					hitDisc(g, HIT_R, replay && !portrait ? {} : TURBO_CUT);
				}}
			/>
			<Sprite key={ringKey('turbo', stateBet.isTurbo)} anchor={0.5} width={RING} height={RING} />
			<Sprite key="ypIconTurbo" anchor={0.5} width={SMALL_ICON} height={SMALL_ICON} />
		</Container>

		<!-- ── autoplay rounds panel ──────────────────────────────────────── -->
		{#if autoPanel}
			{@const P = { w: 488, h: 288, ...(portrait ? { x: G.W / 2 - 244 * POP, y: G.SPIN.y - G.SPIN.r - 24 - 288 * POP } : G.AUTOPANEL) }}
			<Container x={P.x} y={P.y} scale={POP} eventMode="static" alpha={panelFade} onpointerup={(e) => e.stopPropagation()}>
				<PaintedPlate key="ypUiFrame" x={-10} y={-10} width={P.w + 20} height={P.h + 20} border={0.3} />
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
						<PaintedPlate key={sel ? 'ypUiOptOn' : hover === `r${o}` ? 'ypUiOptHover' : 'ypUiOpt'} x={0} y={0} width={148} height={56} border={0.34} />
						{#if o === '∞'}
							<Sprite key="ypGlyphInfinity" x={74} y={28} anchor={0.5} width={glyph(40)} height={glyph(40)} />
						{:else}
							<!-- on the gold of the picked chip the thin ink figure read grey (v10): a size up and a thin paper
							     edge keep it ink and crisp (bold type keeps its counters open: no ink edge on ink type) -->
							<Text x={74} y={30} anchor={0.5} text={o} style={sel ? { ...figure(31, INK), stroke: { color: PAPER, width: 3, join: 'round' as const } } : figure(28, INK)} />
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
					<Sprite key={hover === 'start' ? 'ypPanelButtonHover' : 'ypPanelButton'} x={74} y={28} anchor={0.5} width={156} height={56} />
					<Text x={74} y={30} anchor={0.5} text={copy('start')} style={caption(22, PAPER)} />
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
				<PaintedPlate key="ypUiFrame" x={-8} y={-8} width={MENU.w + 16} height={MENU.row * MENU_ROWS + 40} border={0.28} />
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
						<PaintedPlate key="ypUiOptHover" x={14} y={4} width={MENU.w - 28} height={MENU.row - 8} border={0.3} visible={hover === row.k} />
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
								<Sprite key={sl.value > 0 ? 'ypIconSoundOn' : 'ypIconSoundOff'} anchor={0.5} width={40} height={40} />
							{:else}
								<Sprite key="ypGlyphNote" anchor={0.5} width={glyph(30)} height={glyph(30)} alpha={sl.value > 0 ? 1 : 0.55} />
								<!-- muted: the speaker key's own painted cross over the note's lower right -->
								<Sprite key="ypGlyphMuteX" x={11} y={9} anchor={0.5} width={17} height={17} visible={sl.value === 0} />
							{/if}
						</Container>
						{@const knobX = SLIDER.x0 + ((SLIDER.x1 - SLIDER.x0) * sl.value) / 100}
						<!-- painted trough, painted fill and a brass lamp for the knob (12-03: were code bars and a disc) -->
						<PaintedPlate key="ypUiTrough" x={SLIDER.x0} y={MENU.row / 2 - 7} width={SLIDER.x1 - SLIDER.x0} height={14} border={0.11} />
						<PaintedPlate key="ypUiTroughFill" x={SLIDER.x0} y={MENU.row / 2 - 7} width={Math.max(20, knobX - SLIDER.x0)} height={14} border={0.11} />
						<Sprite key="ypUiLampOn" anchor={0.5} x={knobX} y={MENU.row / 2} width={30} height={30} />
					</Container>
				{/each}
			</Container>
		</Container>
	</MainContainer>
	</Container>
{/if}
