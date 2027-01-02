<script lang="ts" module>
	import type { BookHoldCell, BookRespin, BookHoldEnd } from '../game/typesBookEvent';
	import type { HoldKind } from './HoldSpinLayer.svelte';

	export type HoldSpinStageApi = {
		start: (kind: HoldKind, vaults: BookHoldCell[], respins: number) => Promise<void>;
		respin: (respin: BookRespin) => Promise<void>;
		finish: (end: BookHoldEnd) => Promise<void>;
		restore: (kind: HoldKind, cells: BookHoldCell[], respinsLeft: number) => void;
		clear: () => void;
	};
</script>

<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { getContextApp } from 'pixi-svelte';
	import { stateBet } from 'state-shared';
	import { BOOK_AMOUNT_MULTIPLIER } from 'constants-shared/bet';
	import { MAX_WIN_MULTIPLE } from '../game/winLevelMap';
	import { impact, pixelPen } from '../game/heistFx';
	import { fracture, vaultMetal } from '../game/vaultFx';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { cashLevel, cashFit, cashInk, cashPanel } from '../game/cashPlate';
	import { getContext } from '../game/context';
	import { lockInPlace } from '../game/symbolFrameAct';
	import { BOARD_ART_DOT as U, BOARD_FRAME_ART, BOARD_SIZES, SYMBOL_CARD, VALUE_PLATE, reelCenterX, rowCenterY, artNameOf, vaultArtOf } from '../game/constants';
	import { stateGame, type CastCue } from '../game/stateGame.svelte';
	import { createStage, clamp01 } from '../game/featureStage';
	import { CREW_LIGHT, heroPick } from '../game/heroPick.svelte';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { FEATURE_NAMES } from '../game/featureRules';
	import { musicClock } from '../game/musicClock';

	/**
	 * Pixel Heist's Hold & Spin (animation brief §2-4), on the drawn art (12-26).
	 *
	 *   start    every cell that is not a vault breaks into its own pixels and falls away; the trigger's vaults throw
	 *            their bolts one after the other and are clamped to the board.
	 *   respin   each empty cell is its own small reel, stopping left to right; what lands plays its landing. Then, one
	 *            at a time: every dynamite (the crew member presses → the blast → fire along the row → each cash rolls
	 *            to its new value → a burnt hole), every key (the crew member turns it → cash streams in from the other
	 *            cells → the key turns and counts up), the lamps.
	 *   finish   a full board first shuts the vault for GRAND; then the crew member empties the cells one by one, top
	 *            left to bottom right, into the bag on the frame.
	 *
	 * The book's values are the truth at every beat (each event carries the value after its step). Turbo runs every
	 * beat at twice the speed and drops none. One art px = U; everything moves in whole art px and nothing is scaled
	 * or rotated.
	 */
	type HoldSfx = 'vault_lock' | 'cell_land' | 'cell_stop' | 'blast' | 'double' | 'key_pull' | 'key_gain' | 'lamp_on' | 'lamp_off' | 'heartbeat' | 'collect' | 'door_run' | 'door_shut' | 'ways_hit' | 'grand' | 'crumble' | 'siren';
	type Props = { onready: (api: HoldSpinStageApi) => void };
	const props: Props = $props();
	const context = getContext();
	const app = getContextApp();

	const FRAME = 1 / 60;
	const speed = () => (stateBet.isTurbo ? 2 : 1);
	const snap = (v: number) => Math.round(v / U) * U;
	type Cell = { reel: number; row: number };
	const id = (p: Cell) => `${p.reel}:${p.row}`;
	const centre = (p: Cell) => ({ x: reelCenterX(p.reel), y: rowCenterY(p.row) });
	const money = (units: number) => bookEventAmountToCurrencyString(units);
	const reading = (a: Cell, b: Cell) => a.row - b.row || a.reel - b.reel;
	const W = BOARD_SIZES.width;
	const H = BOARD_SIZES.height;

	const INK = 0x0f0212;
	const NIGHT = 0x20172e;
	const CASH = [0x78dc90, 0x3aa060, 0xfedd23];

	const tex = (name: string): PIXI.Texture => {
		const found = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[name];
		return found instanceof PIXI.Texture ? found : PIXI.Texture.EMPTY;
	};
	/** a sprite at the board's art scale, on its texture's own anchor */
	const sprite = (name: string) => {
		const s = new PIXI.Sprite(tex(name));
		s.anchor.set(0.5);
		s.scale.set(U);
		return s;
	};
	const run = (name: string, set: string, from: number, to: number) => Array.from({ length: to - from + 1 }, (_, i) => `ph${name}${set}${from + i}`);

	// ── clock ────────────────────────────────────────────────────────────────
	let clock = 0;
	type Anim = { start: number; dur: number; update: (u: number) => void; resolve: () => void };
	let anims: Anim[] = [];
	const animate = (dur: number, update: (u: number) => void, delay = 0) =>
		new Promise<void>((resolve) => anims.push({ start: clock + delay, dur: Math.max(0.001, dur), update, resolve }));
	const wait = (seconds: number) => animate(seconds, () => {});
	const sfx = (name: HoldSfx, volume = 0.85, rate = 1, duration?: number) => context.eventEmitter.broadcast({ type: 'soundCue', name, volume, rate, duration });
	/** the more cash, the higher the bell: 0 below 5x, one step up at 5x, 15x, 50x and 100x */
	const cashStep = (units: number) => musicClock.stepRate(cashLevel(units));
	/** drawings with their holds (60 fps frames) on one sprite */
	const cels = (target: PIXI.Sprite, names: string[], hold: number | number[], alive = () => true) => {
		const holds = typeof hold === 'number' ? names.map(() => hold) : hold;
		const total = holds.reduce((a, b) => a + b, 0);
		return animate((total * FRAME) / speed(), (u) => {
			if (target.destroyed || !alive()) return;
			let f = u * total;
			let i = 0;
			while (i < holds.length - 1 && f >= holds[i]) f -= holds[i++];
			target.texture = tex(names[i]);
		});
	};
	/** the same as a one-off effect in `fx`, gone when it is over */
	const burst = (names: string[], hold: number, x: number, y: number, set?: (s: PIXI.Sprite) => void) => {
		const s = sprite(names[0]);
		if (s.texture.defaultAnchor) s.anchor.copyFrom(s.texture.defaultAnchor);
		s.position.set(snap(x), snap(y));
		set?.(s);
		fx.addChild(s);
		return cels(s, names, hold).then(() => void (!s.destroyed && s.destroy()));
	};
	/** the crew member's part: cue it and give the seconds until the drawing on which it takes effect */
	const crew = async (kind: CastCue, fallback = 0.3) => {
		stateGame.castSkillRelease = 0;
		stateGame.castReaction = { kind, seq: stateGame.castReaction.seq + 1 };
		await wait(0.04);
		const lead = (stateGame.castSkillRelease - performance.now()) / 1000;
		await wait(lead > 0 ? Math.min(lead, 1.2) : fallback / speed());
	};

	// ── layers ───────────────────────────────────────────────────────────────
	const board = new PIXI.Container();
	const boardMask = new PIXI.Graphics().rect(0, 0, W, H).fill(0xffffff);
	board.mask = boardMask;
	const room = new PIXI.Container();
	const spinners = new PIXI.Container();
	const tiles = new PIXI.Container();
	const debris = new PIXI.Container();
	const doors = new PIXI.Container();
	// The GRAND doors slide over the occupied cells. Clip only the moving leaves
	// so the tile labels and key glows can still extend beyond the sockets.
	const doorMask = new PIXI.Graphics().rect(0, 0, W, H).fill(0xffffff);
	doors.mask = doorMask;
	board.addChild(room, spinners, debris);
	const fx = new PIXI.Container();
	const hud = new PIXI.Container();
	const hudFx = new PIXI.Container();
	const metal = (effect: Parameters<typeof vaultMetal>[1], at: { x: number; y: number }, seconds: number, layer = fx) => {
		const graphic = new PIXI.Graphics();
		graphic.position.set(at.x, at.y);
		graphic.label = 'vault-fx:' + effect;
		layer.addChild(graphic);
		const pen = pixelPen(graphic, U);
		return animate(seconds / speed(), (u) => {
			if (graphic.destroyed) return;
			if (u >= 1) { graphic.destroy(); return; }
			graphic.clear();
			vaultMetal(pen, effect, u, Math.round(at.x / U));
		});
	};

	const text = (size: number, fill: number, edge: number, width: number) => {
		const t = new PIXI.Text({
			text: '',
			style: { fontFamily: DISPLAY_FONT, fontWeight: DISPLAY_FONT_WEIGHT, fontSize: size, fill, stroke: { color: edge, width, join: 'miter' }, align: 'center' },
		});
		t.anchor.set(0.5);
		return t;
	};
	const fit = (t: PIXI.Text, width: number) => {
		t.scale.set(1);
		if (t.width > width) t.scale.set(width / t.width);
	};

	// the row above the frame: feature name, three lamps, running total
	const HUD_Y = -(BOARD_FRAME_ART.insetY + 13) * U;
	const title = text(20 * U, 0xfedd23, INK, 3 * U);
	const totalText = text(20 * U, 0x78dc90, INK, 3 * U);
	title.anchor.set(0, 0.5);
	totalText.anchor.set(1, 0.5);
	title.position.set(0, HUD_Y);
	totalText.position.set(W, HUD_Y);
	const lamps = [0, 1, 2].map((i) => {
		const s = sprite('phLampOff');
		s.position.set(snap(W / 2 + (i - 1) * 26 * U), HUD_Y);
		return s;
	});
	const bag = sprite('phBag1');
	bag.visible = false;
	hud.addChild(title, ...lamps, totalText, bag);

	for (let reel = 0; reel < 5; reel++)
		for (let row = 1; row <= 4; row++) {
			const c = centre({ reel, row });
			const back = new PIXI.Graphics().rect(c.x - 32 * U, c.y - 24 * U, 64 * U, 48 * U).fill(NIGHT);
			const slot = sprite('phSlot');
			slot.label = 'slot';
			slot.position.set(c.x, c.y);
			room.addChild(back, slot);
		}

	type Slot = { root: PIXI.Container; glow: PIXI.Graphics; tile: PIXI.Sprite; lock: PIXI.Sprite; panel: PIXI.Graphics; label: PIXI.Text; name: string; value: number; grown: number; busy: boolean; glint?: boolean };
	const slots = new Map<string, Slot>();
	let lampsLit = 3;
	let alarmed = false;
	let total = 0;
	let nextGlint = 2;
	// The last respin can be worth more than the room is allowed to pay.
	// Keep its individual values intact but never roll the HUD past the cap.
	const limit = MAX_WIN_MULTIPLE * BOOK_AMOUNT_MULTIPLIER;
	let counterRun = 0;
	/** the cells are being emptied: no idle glint may draw a shut door over an open one */
	let emptying = false;

	const drawLamps = () => lamps.forEach((s, i) => (s.texture = tex(i < lampsLit ? (alarmed ? 'phLampAlarm' : 'phLampOn') : 'phLampOff')));
	const drawTotal = () => {
		totalText.text = total > 0 ? money(Math.min(limit,total)) : '';
		fit(totalText, 110 * U);
	};
	const rollTotal = (amount: number) => {
		const to = Math.min(amount,limit);
		const from = Math.min(total,limit);
		total = to;
		if (from === to) return;
		const run = ++counterRun;
		void animate(0.35 / speed(), (u) => {
			if(run !== counterRun) return;
			totalText.y = HUD_Y - Math.round(3*Math.sin(u*Math.PI))*U;
			totalText.text = money(Math.round(from + (to - from) * u));
			fit(totalText, 110 * U);
			if (u >= 1) drawTotal();
		});
	};

	const staticKey = (name: string, value: number) => (name === 'D' ? 'phDSpent' : `ph${artNameOf({ name, value })}`);
	const setLabel = (slot: Slot, value: number) => {
		slot.label.text = value > 0 ? money(value) : '';
		slot.label.style.fill = cashInk(value);
		slot.label.scale.set(1);
		slot.label.scale.set(cashFit(slot.label.width, slot.label.height));
		cashPanel(slot.panel, value);
	};
	const newSlot = (p: Cell, name: string, value: number): Slot => {
		slots.get(id(p))?.root.destroy({ children: true });
		const root = new PIXI.Container();
		const glow = new PIXI.Graphics();
		const tile = sprite(staticKey(name, value));
		const lock = sprite('phLock');
		lock.visible = false;
		const panel = new PIXI.Graphics();
		panel.position.set(0, VALUE_PLATE.y);
		const label = text(11 * U, cashInk(value), INK, 0);
		label.label = 'vault-cash';
		label.position.set(0, VALUE_PLATE.y);
		root.addChild(glow, tile, lock, panel, label);
		const c = centre(p);
		root.position.set(c.x, c.y);
		tiles.addChild(root);
		const slot: Slot = { root, glow, tile, lock, panel, label, name, value, grown: 0, busy: false };
		slots.set(id(p), slot);
		return slot;
	};
	/** a cell at rest: clamped when it carries cash */
	const settle = (slot: Slot) => {
		slot.tile.texture = tex(slot.name === 'D' ? 'phDSpent' : staticKey(slot.name, slot.value));
		slot.lock.visible = slot.name === 'V' || slot.name === 'K';
		slot.busy = false;
		slot.glint = false;
		setLabel(slot, slot.value);
	};
	/** the hop of a cell whose cash changes: whole art px, 40 ms a step */
	const HOP = [2, 4, 5, 4, 2, 0, 1, 0];
	const hop = (p: Cell, slot: Slot) => {
		const y = centre(p).y;
		return animate(0.32 / speed(), (u) => !slot.root.destroyed && (slot.root.y = y - HOP[Math.min(HOP.length - 1, Math.floor(u * HOP.length))] * U));
	};
	// Stamp only the change explicitly granted by this book event. Keep the
	// lower cash panel readable while the upper half of the vault reacts.
	const gain = (p:Cell, label:string, color:number) => {
		const c = centre(p);
		const badge = text(14*U,color,INK,3*U);
		badge.text=label;
		fit(badge,50*U);
		if (badge.height>12*U) badge.scale.set(badge.scale.x*12*U/badge.height);
		const half = Math.min(30,Math.ceil(badge.width/(2*U))+4);
		const flash=new PIXI.Graphics();
		flash.position.set(c.x,c.y);
		fx.addChild(flash,badge);
		void animate(0.6/speed(), u=>{
			if(badge.destroyed) return;
			flash.clear();
			const box=pixelPen(flash,U);
			impact((x,y,w,h,color,alpha) => {
				if (y+h <= 5) box(x,y,w,h,color,alpha);
			},heroPick.hero,{x:0,y:-5},u,p.reel+p.row);
			const lift=Math.round(7+4*Math.min(1,u*6)+4*Math.max(0,u*5-4));
			badge.position.set(c.x,c.y-lift*U);
			badge.alpha=u<0.8?1:u<0.94?0.65:0.3;
			box(-half,-lift-7,2*half,15,INK,badge.alpha);
			box(-half+1,-lift+7,2*half-2,1,color,badge.alpha);
			if(u>=1) {badge.destroy();flash.destroy();}
		});
	};
	/** a cell's figure rolling to the value the book gives it; a vault takes the door its cash deserves at the end */
	const rollTo = (p: Cell, slot: Slot, value: number, seconds: number) => {
		const from = slot.value;
		if (slot.glint) settle(slot);
		slot.value = value;
		void hop(p, slot);
		return animate(seconds / speed(), (u) => {
			if (slot.root.destroyed) return;
			setLabel(slot, Math.round(from + (value - from) * u));
			if (u >= 1 && slot.name === 'V') slot.tile.texture = tex(staticKey('V', value));
		});
	};
	const sumSlots = () => [...slots.values()].reduce((sum, s) => sum + Math.max(0, s.value), 0);

	/** what has just landed plays its landing; cash slams onto its plate as the bolts shoot out */
	const land = async (cell: BookHoldCell) => {
		const slot = newSlot(cell, cell.name, cell.value);
		slot.busy = true;
		setLabel(slot, 0);
		const c = centre(cell);
		const art = artNameOf(cell);
		if (cell.name === 'V') sfx('vault_lock', 0.85, cashStep(cell.value));
		else sfx('cell_land', 0.85);
		void burst(run('Dust', '', 1, 8), 3, c.x, c.y + 22 * U);
		const drawings = cell.name === 'V' ? run(art, 'k', 1, 8) : run(cell.name, 'l', 1, 8);
		const playing = cels(slot.tile, drawings, [2, 3, 3, 3, 4, 4, 4, 5]);
		await wait((15 * FRAME) / speed());
		if (slot.root.destroyed) return;
		setLabel(slot, cell.value);
		slot.lock.visible = cell.name === 'V' || cell.name === 'K';
		if (slot.lock.visible) void metal('lock', c, 0.34);
		void hop(cell, slot);
		await playing;
		slot.busy = false;
		// the dynamite keeps its lit fuse until it blows
		if (cell.name !== 'D') settle(slot);
	};

	// ── the empty cells' little reels ────────────────────────────────────────
	const STRIP = ['phSlot', 'phV1', 'phSlot', 'phSlot', 'phA', 'phSlot', 'phV2', 'phSlot', 'phD', 'phSlot', 'phV1', 'phSlot', 'phSlot', 'phK'];
	const PITCH = 48;
	const spinCell = (p: Cell, stopAt: number, landing?: BookHoldCell) => {
		const c = centre(p);
		const box = new PIXI.Container();
		box.position.set(c.x, c.y);
		const mask = new PIXI.Graphics().rect(-30 * U, -22 * U, 60 * U, 44 * U).fill(0xffffff);
		const back = new PIXI.Graphics().rect(-30 * U, -22 * U, 60 * U, 44 * U).fill(INK);
		const a = sprite('phSlot');
		const b = sprite('phSlot');
		box.addChild(back, a, b, mask);
		box.mask = mask;
		spinners.addChild(box);
		const offset = (p.reel * 5 + p.row * 3) % STRIP.length;
		const total60 = stopAt / FRAME;
		return animate(stopAt / speed(), (u) => {
			if (box.destroyed) return;
			// 11 art px a frame, gathering over the first 8 frames
			const f = u * total60;
			const run60 = f < 8 ? (f * f) / 16 : f - 4;
			const d = Math.round(run60 * 11);
			const n = Math.floor(d / PITCH);
			const y = d % PITCH;
			a.texture = tex(STRIP[(offset + n) % STRIP.length]);
			b.texture = tex(STRIP[(offset + n + 1) % STRIP.length]);
			a.y = y * U;
			b.y = (y - PITCH) * U;
			if (u >= 1) box.destroy({ children: true });
		}).then(() => {
			if (landing) return land(landing);
			// nothing here: the empty slot knocks two dots down and back
			const s = sprite('phSlot');
			s.position.set(c.x, c.y);
			spinners.addChild(s);
			return animate(0.1 / speed(), (u) => {
				if (s.destroyed) return;
				s.y = c.y + (u < 0.4 ? 2 : u < 0.8 ? 1 : 0) * U;
				if (u >= 1) s.destroy();
			});
		});
	};

	// ── a symbol breaking into its own pixels ────────────────────────────────
	const crumble = (p: Cell, name: string, delay: number) => {
		const c = centre(p);
		const group = new PIXI.Container();
		group.position.set(c.x, c.y);
		debris.addChild(group);
		const owned: PIXI.Texture[] = [];
		group.once('destroyed', () => owned.forEach((texture) => texture.destroy(false)));
		const pieces: { s: PIXI.Sprite; x: number; y: number; vx: number; vy: number }[] = [];
		const slice = (key: string, w: number, h: number, step: number) => {
			const source = tex(key);
			if (source === PIXI.Texture.EMPTY) return;
			for (let y = 0; y < h; y += step)
				for (let x = 0; x < w; x += step) {
					const t = new PIXI.Texture({ source: source.source, frame: new PIXI.Rectangle(source.frame.x + x, source.frame.y + y, Math.min(step, w - x), Math.min(step, h - y)) });
					owned.push(t);
					const s = new PIXI.Sprite(t);
					s.scale.set(U);
					const px = x - w / 2;
					const py = y - h / 2;
					s.position.set(px * U, py * U);
					group.addChild(s);
					const k = ((x * 7 + y * 13 + p.reel * 31 + p.row * 17) % 23) / 23;
					pieces.push({ s, x: px, y: py, vx: px * (1.2 + k), vy: -30 - 70 * k });
				}
		};
		if (/^[HL]\d$/.test(name)) {
			slice(SYMBOL_CARD[name], 60, 44, 15);
			slice(`ph${name}`, 42, 42, 14);
		} else slice(`ph${name}`, 60, 44, 15);
		const cracks = new PIXI.Graphics();
		group.addChild(cracks);
		const seconds = 0.75;
		const pen = pixelPen(cracks, U);
		return animate(seconds / speed(), (u) => {
			if (group.destroyed) return;
			const t = Math.max(0, u - 0.19) * seconds;
			cracks.clear();
			fracture(pen, u, p.reel + p.row * 5);
			for (const q of pieces) q.s.position.set(Math.round(q.x + q.vx * t) * U, Math.round(q.y + q.vy * t + 560 * t * t) * U);
			if (u >= 1) group.destroy({ children: true });
		}, delay / speed());
	};

	// ── cash running from one place to another ───────────────────────────────
	const stream = (from: { x: number; y: number }, to: { x: number; y: number }, seconds: number, delay: number, colors: readonly number[]) => {
		const g = new PIXI.Graphics();
		fx.addChild(g);
		return animate(seconds / speed(), (u) => {
			if (g.destroyed) return;
			g.clear();
			for (let i = 0; i < 7; i++) {
				const k = clamp01(u * (1 + i * 0.045) - i * 0.045);
				if (k <= 0 || k >= 1) continue;
				const e = k * k * (3 - 2 * k);
				const x = snap(from.x + (to.x - from.x) * e);
				const y = snap(from.y + (to.y - from.y) * e - Math.sin(k * Math.PI) * 14 * U);
				if(i===0) {
					// The leading banknote flips on its way to the key or the bag.
					const half=[6,4,2,4][Math.floor(k*12)%4];
					g.rect(x-half*U,y-4*U,half*2*U,8*U).fill(INK)
						.rect(x-(half-1)*U,y-3*U,(half-1)*2*U,6*U).fill(0x78dc90)
						.rect(x-U,y-2*U,2*U,4*U).fill(0x146432);
				} else {
					const size = (i < 3 ? 3 : 2) * U;
					g.rect(snap(x-size/2),snap(y-size/2),size,size).fill(colors[i%colors.length]);
				}
			}
			if (u >= 1) g.destroy();
		}, delay / speed());
	};

	const drawGlow = (slot: Slot, on: boolean) => {
		slot.glow.clear();
		if (!on || slot.grown <= 0) return;
		// one art px thicker for every respin it has collected on, up to four
		const n = Math.min(4, slot.grown);
		for (let i = n; i > 0; i--) slot.glow.rect((-32 - i) * U, (-24 - i) * U, (64 + 2 * i) * U, (48 + 2 * i) * U).fill({ color: i === 1 ? 0xfdfdfd : 0x49e7fb, alpha: i === 1 ? 0.95 : 0.35 + 0.12 * (n - i) });
	};

	const explode = async (d: { reel: number; row: number; cells: { reel: number; row: number; value: number }[] }) => {
		const c = centre(d);
		await context.eventEmitter.broadcastAsync({ type: 'crewStrike', skill: 'dynamite', targets: [d] });
		const s = speed();
		sfx('blast', 0.95, 1, 0.92 / s);
		void burst(run('Blast', '', 1, 16), 3, c.x, c.y);
		await wait((9 * FRAME) / s);
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.6 });
		const own = slots.get(id(d));
		if (own) settle(own);
		// what stands above and below is shaken; the row itself hops as its cash doubles
		for (let reel = d.reel - 1; reel <= d.reel + 1; reel++)
			for (const row of [d.row - 1, d.row + 1]) {
				const other = slots.get(id({ reel, row }));
				if (other) void wait((0.04 * (1 + Math.abs(reel - d.reel))) / s).then(() => hop({ reel, row }, other));
			}
		// the fire runs both ways along the row; each cash cell answers as it passes
		const WAVE = 0.075;
		const wave = (dir: 1 | -1) => {
			const steps = dir > 0 ? 4 - d.reel : d.reel;
			if (steps <= 0) return Promise.resolve();
			const w = sprite('phWave1');
			w.scale.x = dir * U;
			fx.addChild(w);
			return animate((WAVE * (steps + 0.5)) / s, (u) => {
				if (w.destroyed) return;
				w.position.set(snap(c.x + dir * u * (steps + 0.5) * 64 * U), c.y);
				w.texture = tex(`phWave${1 + (Math.floor(u * (steps + 0.5) * WAVE * 24) % 8)}`);
				if (u >= 1) w.destroy();
			});
		};
		const heard = new Set<number>();
		const rolls = d.cells.map(async (cell) => {
			await wait((Math.abs(cell.reel - d.reel) * WAVE) / s);
			const slot = slots.get(id(cell));
			if (!slot) return;
			const distance = Math.abs(cell.reel - d.reel);
			if (!heard.has(distance) && cell.value > slot.value) {
				heard.add(distance);
				sfx('double', s > 1 ? 0.48 : 0.62, musicClock.stepRate(distance), 0.29 / s);
			}
			if (cell.value > 0 && cell.value === slot.value * 2) {
				void metal('heat', centre(cell), 0.43);
				gain(cell, '×2', 0xfedd23);
			}
			await rollTo(cell, slot, cell.value, 0.4);
		});
		await Promise.all([wave(1), wave(-1), ...rolls]);
		rollTotal(sumSlots());
		await wait(0.12 / s);
	};

	const collectKey = async (k: { reel: number; row: number; value: number }) => {
		const slot = slots.get(id(k));
		if (!slot) return;
		const to = centre(k);
		await context.eventEmitter.broadcastAsync({ type: 'crewStrike', skill: 'key', targets: [k] });
		const s = speed();
		const sources = [...slots.entries()].filter(([key, other]) => key !== id(k) && other.value > 0);
		sfx('key_pull', slot.grown > 0 ? 0.57 : 0.78, s > 1 ? 1.24 : 1, 0.4 / s);
		slot.grown += 1;
		slot.busy = true;
		slot.lock.visible = false;
		tiles.addChild(slot.root); // over its neighbours while it glows
		drawGlow(slot, true);
		const colors = [CREW_LIGHT[heroPick.hero].hi, CREW_LIGHT[heroPick.hero].band, ...CASH];
		void metal('charge', to, 0.4);
		// Stagger by source distance so the farthest cash completes the transfer.
		sources.sort(([a], [b]) => {
			const distance = (key: string) => {
				const [reel, row] = key.split(':').map(Number);
				return Math.abs(reel - k.reel) + Math.abs(row - k.row);
			};
			return distance(a) - distance(b);
		});
		const stagger = 0.08 / Math.max(1, sources.length - 1);
		sources.forEach(([key, other], i) => {
			const [reel, row] = key.split(':').map(Number);
			void hop({ reel, row }, other);
			void stream(centre({ reel, row }), to, 0.31, i * stagger, colors);
		});
		const turning = cels(slot.tile, run('K', 'c', 1, 16), 3);
		await wait(0.4 / s);
		sfx('key_gain', 0.85, cashStep(k.value));
		if (k.value > slot.value) {
			void metal('release', to, 0.48);
			gain(k, '+' + money(k.value - slot.value), cashInk(k.value));
		}
		await Promise.all([rollTo(k, slot, k.value, 0.4), turning]);
		if (slot.root.destroyed) return;
		settle(slot);
		drawGlow(slot, slot.grown > 1);
		rollTotal(sumSlots());
	};

	const grand = async (value: number) => {
		await crew('grand');
		const s = speed();
		const left = sprite('phDoorL');
		const right = sprite('phDoorR');
		left.anchor.set(0, 0);
		right.anchor.set(0, 0);
		const wheel = sprite('phWheel1');
		wheel.position.set(W / 2, H / 2);
		wheel.visible = false;
		doors.addChild(left, right, wheel);
		/** the doors, `open` art px out from shut */
		const place = (open: number) => {
			left.x = -Math.round(open) * U;
			right.x = W / 2 + Math.round(open) * U;
		};
		place(160);
		sfx('door_run', 0.68, s > 1 ? 1.22 : 1, 0.45 / s);
		await animate(0.45 / s, (u) => !left.destroyed && place(160 * (1 - u * u)));
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 1.4 });
		sfx('door_shut', 0.9, 1, 0.9 / s);
		wheel.visible = true;
		// the wheel turns the vault shut: 24 drawings, slower and slower
		const turns = Array.from({ length: 24 }, (_, i) => `phWheel${1 + (i % 8)}`);
		void cels(wheel, turns, turns.map((_, i) => (i < 14 ? 2 : i < 20 ? 3 : 5)));
		await wait(0.7 / s);
		const word = sprite('phWordGrand');
		const amount = text(34 * U, 0xfedd23, INK, 4 * U);
		amount.text = money(value);
		fit(amount, 250 * U);
		amount.position.set(W / 2, H / 2 + 34 * U);
		amount.visible = false;
		const plate = new PIXI.Graphics().rect(0, 0, W, 112 * U).fill({ color: INK, alpha: 0.86 }).rect(0, 0, W, 2 * U).fill(0xfdab05).rect(0, 110 * U, W, 2 * U).fill(0xfdab05);
		plate.position.set(0, H / 2 - 52 * U);
		plate.visible = false;
		word.x = W / 2;
		fx.addChild(plate, word, amount);
		// falls, lands with a two-step knock
		await animate(0.3 / s, (u) => !word.destroyed && (word.y = snap(-60 * U + (H / 2 - 22 * U + 60 * U) * u * u)));
		if (word.destroyed) return;
		plate.visible = true;
		amount.visible = true;
		sfx('grand', 1, s > 1 ? 1.55 : 1, s > 1 ? 1.43 : 2.55);
		context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 1 });
		await animate(0.16 / s, (u) => !word.destroyed && (word.y = H / 2 - 22 * U + (u < 0.4 ? 3 : u < 0.8 ? 1 : 0) * U));
		await animate(0.8 / s, (u) => {
			if (amount.destroyed) return;
			amount.text = money(Math.round(value * u));
			fit(amount, 250 * U);
		});
		rollTotal(total + value);
		await wait(1.1 / s);
		if (left.destroyed) return;
		for (const n of [plate, word, amount, wheel]) n.destroy();
		await animate(0.35 / s, (u) => !left.destroyed && place(160 * u * u));
		if (!left.destroyed) left.destroy();
		if (!right.destroyed) right.destroy();
	};

	/** the crew member empties every cash cell into the bag, which stands on the frame where the lamps were */
	const emptyCells = async (cells: BookHoldCell[], granted: number) => {
		const paid = cells.filter((c) => c.value > 0).sort(reading);
		lamps.forEach((l) => (l.visible = false));
		bag.anchor.set(0.5, 53 / 56);
		bag.position.set(W / 2, -(BOARD_FRAME_ART.insetY - 3) * U);
		bag.texture = tex('phBag1');
		bag.visible = true;
		const mouth = { x: bag.x, y: bag.y - 34 * U };
		const s = speed();
		let sum = granted;
		total = sum;
		drawTotal();
		await crew('collect');
		let cued = clock;
		const flights: Promise<void>[] = [];
		for (const [i, cell] of paid.entries()) {
			const slot = slots.get(id(cell));
			if (!slot) continue;
			if (clock - cued > 0.8 / s) {
				cued = clock;
				stateGame.castReaction = { kind: 'collect', seq: stateGame.castReaction.seq + 1 };
			}
			const c = centre(cell);
			slot.busy = true;
			slot.lock.visible = false;
			drawGlow(slot, false);
			void hop(cell, slot);
			sfx('collect', 0.43, musicClock.stepRate(i % 7), 0.19 / s);
			void (slot.name === 'V' ? cels(slot.tile, run(vaultArtOf(slot.value), 'o', 1, 8), 3) : cels(slot.tile, run('K', 'c', 1, 16), 2));
			void burst(run('Cash', '', 1, 8), 4, c.x, c.y - 8 * U);
			flights.push(
				stream(c, mouth, 0.42, 0.1, CASH).then(() => {
					sum += cell.value;
					if (i % (s > 1 ? 3 : 2) === 0 || i === paid.length - 1)
						sfx('ways_hit', i === paid.length - 1 ? 0.85 : 0.57, musicClock.stepRate(i === paid.length - 1 ? 5 : i % 5), 0.27 / s);
					total = sum;
					drawTotal();
					if (!slot.root.destroyed && root.visible) {
						slot.root.visible = false;
						void metal('empty', c, 0.31);
						void metal('bag', mouth, 0.28, hudFx);
					}
					bag.texture = tex(`phBag${1 + Math.min(7, Math.ceil(((i + 1) / paid.length) * 7))}`);
					bag.y = -(BOARD_FRAME_ART.insetY - 3) * U + 2 * U;
					void animate(0.07 / s, (u) => u >= 1 && (bag.y = -(BOARD_FRAME_ART.insetY - 3) * U));
				}),
			);
			// one cell a sixteenth and a half apart at most, on the music when it plays
			await wait(stateBet.isTurbo ? 0.1 : Math.max(0.13, musicClock.beat() / 3));
		}
		await Promise.all(flights);
	};

	const show = (kind: HoldKind) => {
		root.visible = true;
		stateGame.holdActive = true;
		// the slots' texture may not have been decoded when this component was created
		room.children.forEach((c) => c.label === 'slot' && ((c as PIXI.Sprite).texture = tex('phSlot')));
		title.text = String(kind === 'MHS' ? FEATURE_NAMES.buy3 : kind === 'SHS' ? FEATURE_NAMES.sfg : FEATURE_NAMES.fg);
		fit(title, 112 * U);
		alarmed = false;
		lamps.forEach((l) => (l.visible = true));
		bag.visible = false;
	};

	const api: HoldSpinStageApi = {
		start: async (kind, vaults, respins) => {
			api.clear();
			// the trigger board stands in the vault room as it stopped
			const held = new Set(vaults.map(id));
			const falling: { p: Cell; name: string }[] = [];
			for (let reel = 0; reel < 5; reel++)
				for (let row = 1; row <= 4; row++) {
					const raw = stateGame.board[reel]?.reelState.symbols[row]?.rawSymbol;
					if (raw && !held.has(id({ reel, row }))) falling.push({ p: { reel, row }, name: artNameOf(raw) });
				}
			show(kind);
			lampsLit = 0;
			drawLamps();
			total = 0;
			drawTotal();
			for (const v of vaults) setLabel(newSlot(v, 'V', v.value), v.value);
			const s = speed();
			const crumbling = falling.map(({ p, name }) => crumble(p, name, 0.45 + (p.reel + p.row) * 0.05));
			await wait(0.45 / s);
			sfx('crumble', 0.7);
			await Promise.all(crumbling);
			for (const v of [...vaults].sort(reading)) {
				const slot = slots.get(id(v));
				if (!slot) continue;
				sfx('vault_lock', 0.75, cashStep(v.value));
				slot.busy = true;
				void hop(v, slot);
				void cels(slot.tile, lockInPlace(artNameOf(v)), 3).then(() => !slot.root.destroyed && settle(slot));
				void wait(0.14 / s).then(() => {
					if (!slot.root.destroyed) void metal('lock', centre(v), 0.31);
				});
				total += v.value;
				drawTotal();
				await wait(0.12 / s);
			}
			await wait(0.3 / s);
			for (let i = 1; i <= respins; i++) {
				lampsLit = i;
				drawLamps();
				sfx('lamp_on', 0.6, musicClock.stepRate(i - 1));
				await wait(0.12 / s);
			}
			await wait(0.3 / s);
		},
		respin: async (r) => {
			const s = speed();
			alarmed = false;
			// one lamp goes out as the cells start to run
			lampsLit = Math.max(0, lampsLit - 1);
			drawLamps();
			sfx('lamp_off', lampsLit === 0 ? 0.72 : 0.45, 1, 0.25 / s);
			if (lampsLit === 0) sfx('heartbeat', 0.74, s > 1 ? 1.3 : 1, 0.98 / s);
			const landing = new Map(r.landed.map((l) => [id(l), l]));
			const running: Promise<void>[] = [];
			const last = lampsLit === 0 ? 0.35 : 0;
			for (let reel = 0; reel < 5; reel++)
				for (let row = 1; row <= 4; row++) {
					const p = { reel, row };
					if (slots.has(id(p))) continue;
					running.push(spinCell(p, 0.45 + reel * 0.13 + row * 0.03 + last, landing.get(id(p))));
				}
			// the empty cells stop column by column: one tick a column, not one a cell
			const columns = new Set([...Array(5).keys()].filter((reel) => [1, 2, 3, 4].some((row) => !slots.has(id({ reel, row })))));
			for (const reel of columns) void wait((0.45 + reel * 0.13 + 0.08 + last) / s).then(() => root.visible && sfx('cell_stop', 0.45, 1 + reel * 0.03));
			await Promise.all(running);
			rollTotal(sumSlots());
			for (const d of r.dynamite) await explode(d);
			for (const l of r.landed) {
				const slot = l.name === 'D' ? slots.get(id(l)) : undefined;
				if (slot) settle(slot); // one with nothing to double is spent all the same
			}
			for (const k of r.keys) await collectKey(k);
			if (r.reset) {
				const sirens = r.landed.filter((l) => l.name === 'A');
				if (sirens.length) {
					alarmed = true;
					sfx('siren', 0.8);
					stateGame.castReaction = { kind: 'alarm', seq: stateGame.castReaction.seq + 1 };
					for (const a of sirens) {
						const slot = slots.get(id(a));
						if (slot) void cels(slot.tile, [...run('A', 's', 1, 12), ...run('A', 's', 1, 12)], 3).then(() => !slot.root.destroyed && settle(slot));
					}
				}
				for (let i = lampsLit; i <= r.respinsLeft; i++) {
					lampsLit = i;
					drawLamps();
					sfx('lamp_on', 0.7, musicClock.stepRate(i - 1));
					await wait(0.09 / s);
				}
				if (sirens.length) await wait(0.7 / s);
			}
			// the book's figures are the truth
			lampsLit = r.respinsLeft;
			drawLamps();
			rollTotal(r.total);
			await wait(0.15 / s);
		},
		finish: async (end) => {
			emptying = true;
			for (const c of end.cells) {
				const slot = slots.get(id(c)) ?? newSlot(c, c.name, c.value);
				slot.name = c.name;
				slot.value = c.value;
				settle(slot);
			}
			await wait(0.35 / speed());
			if (end.grand) await grand(end.grandValue);
			await emptyCells(end.cells, end.grand ? end.grandValue : 0);
			rollTotal(end.amount);
			await wait(0.6 / speed());
		},
		restore: (kind, cells, respinsLeft) => {
			api.clear();
			show(kind);
			for (const c of cells) settle(newSlot(c, c.name, c.value));
			lampsLit = respinsLeft;
			drawLamps();
			total = sumSlots();
			drawTotal();
		},
		clear: () => {
			// nothing may be left waiting on a board that is gone
			const pending = anims;
			anims = [];
			for (const slot of slots.values()) slot.root.destroy({ children: true });
			slots.clear();
			for (const layer of [fx, hudFx, spinners, debris, doors]) layer.removeChildren().forEach((c) => c.destroy({ children: true }));
			pending.forEach((a) => a.resolve());
			total = 0;
			counterRun++;
			totalText.y = HUD_Y;
			emptying = false;
			root.visible = false;
			stateGame.holdActive = false;
		},
	};

	// ── frame ────────────────────────────────────────────────────────────────
	const root = createStage((t) => {
		clock = t;
		const running = anims;
		const done: Anim[] = [];
		for (const a of running) {
			if (t < a.start) continue;
			const u = clamp01((t - a.start) / a.dur);
			a.update(u);
			if (u >= 1) done.push(a);
		}
		if (done.length) {
			anims = anims.filter((a) => !done.includes(a));
			done.forEach((a) => a.resolve());
		}
		// Let one idle vault catch the light between waves.
		if (root?.visible && !emptying && t > nextGlint) {
			nextGlint = t + 1.35 + ((t * 997) % 1.2);
			const still = [...slots.values()].filter((slot) => slot.name === 'V' && !slot.busy);
			const slot = still[Math.floor(t * 991) % Math.max(1, still.length)];
			if (slot) {
				slot.busy = true;
				slot.glint = true;
				void cels(slot.tile, run(vaultArtOf(slot.value), 'i', 1, 12), 5, () => !!slot.glint).then(() => !slot.root.destroyed && slot.glint && settle(slot));
			}
		}
	});
	root.addChild(boardMask, board, tiles, doorMask, doors, fx, hud, hudFx);
	root.zIndex = 8;
	root.visible = false;
	root.label = 'hold-spin-stage';
	props.onready(api);
</script>
