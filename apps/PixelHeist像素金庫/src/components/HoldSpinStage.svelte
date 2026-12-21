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
	import { stateBet } from 'state-shared';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { getContext } from '../game/context';
	import { SYMBOL_WIDTH, SYMBOL_HEIGHT, BOARD_SIZES, reelCenterX, rowCenterY } from '../game/constants';
	import { createStage, punch, clamp01 } from '../game/featureStage';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';
	import { FEATURE_NAMES } from '../game/featureRules';

	/**
	 * Pixel Heist's Hold & Spin (SPEC §3, animation brief §5), drawn in code until the art batches land.
	 *
	 *   start    the reels give way to the vault room: 20 slots, the trigger's vaults lock in with their cash,
	 *            the feature's name and three respin lamps above the board, the running total below.
	 *   respin   the empty slots flicker for the spin; what lands pops in (V cash, D dynamite, K key, A alarm);
	 *            each dynamite doubles its row (a fuse burns along the row, every cash cell punches to its new
	 *            value); then every key collects: a gold thread from every other cell into the key, which counts
	 *            up. A V or A refills the lamps to 3.
	 *   finish   every cell blinks in reading order into the total; a full board adds GRAND.
	 *
	 * The book's values are the truth at every beat (each event carries the value after its step). Every beat
	 * halves in Turbo. No rings or sparkles (house rule): flat flashes, threads and punches only.
	 */
	type Props = { onready: (api: HoldSpinStageApi) => void };
	const props: Props = $props();
	const context = getContext();

	const speed = () => (stateBet.isTurbo ? 2 : 1);
	const ART = SYMBOL_WIDTH / 64;
	const snap = (v: number) => Math.round(v / ART) * ART;
	const key = (p: { reel: number; row: number }) => `${p.reel}:${p.row}`;
	const centre = (p: { reel: number; row: number }) => ({ x: reelCenterX(p.reel), y: rowCenterY(p.row) });
	const money = (units: number) => bookEventAmountToCurrencyString(units);

	const COLOR = {
		room: 0x0e1119,
		slot: 0x1b2130,
		slotEdge: 0x323b52,
		rivet: 0x4a5470,
		gold: 0xc8973a,
		goldLight: 0xf4c542,
		ink: 0x14161c,
		steel: 0x3a5a8a,
		steelLight: 0x7fa6d8,
		tnt: 0x9a2424,
		tntLight: 0xe0503c,
		alarm: 0xd9822b,
		alarmLight: 0xffd04a,
		lampOff: 0x2a3042,
		thread: 0xffd04a,
	};
	const SLOT_W = SYMBOL_WIDTH * 0.9;
	const SLOT_H = SYMBOL_HEIGHT * 0.86;

	// ── clock and tweens ─────────────────────────────────────────────────────
	let clock = 0;
	type Anim = { start: number; dur: number; update: (u: number) => void; resolve: () => void };
	let anims: Anim[] = [];
	const animate = (dur: number, update: (u: number) => void, delay = 0) =>
		new Promise<void>((resolve) => anims.push({ start: clock + delay, dur: Math.max(0.001, dur), update, resolve }));
	const wait = (seconds: number) => animate(seconds, () => {});
	const sfx = (name: 'multiplier_stamp' | 'wild_pop' | 'plus_spins' | 'meter_fill' | 'duel_flash' | 'board_number' | 'reel_stop' | 'win_cap', volume = 0.85) =>
		context.eventEmitter.broadcast({ type: 'soundCue', name, volume });

	// ── layers ───────────────────────────────────────────────────────────────
	const room = new PIXI.Graphics();
	const slotsLayer = new PIXI.Container();
	const fx = new PIXI.Container();
	const hud = new PIXI.Container();

	const numberStyle = (size: number, fill: number) =>
		new PIXI.TextStyle({
			fontFamily: DISPLAY_FONT,
			fontWeight: DISPLAY_FONT_WEIGHT,
			fontSize: size,
			fill,
			stroke: { color: COLOR.ink, width: Math.max(3, size / 8), join: 'round' },
			align: 'center',
		});

	const title = new PIXI.Text({ text: '', style: numberStyle(52, COLOR.goldLight) });
	title.anchor.set(0.5);
	const lamps: PIXI.Graphics[] = [0, 1, 2].map(() => new PIXI.Graphics());
	const totalText = new PIXI.Text({ text: '', style: numberStyle(58, COLOR.goldLight) });
	totalText.anchor.set(0.5);
	hud.addChild(title, ...lamps, totalText);

	type Slot = { root: PIXI.Container; tile: PIXI.Graphics; label: PIXI.Text; name: string; value: number };
	const slots = new Map<string, Slot>();
	let lampsLit = 3;
	let total = 0;

	const drawRoom = () => {
		room.clear();
		room.rect(0, 0, BOARD_SIZES.width, BOARD_SIZES.height).fill(COLOR.room);
		for (let reel = 0; reel < 5; reel++)
			for (let row = 1; row <= 4; row++) {
				const c = centre({ reel, row });
				room.rect(snap(c.x - SLOT_W / 2), snap(c.y - SLOT_H / 2), snap(SLOT_W), snap(SLOT_H)).fill(COLOR.slot).stroke({ width: ART, color: COLOR.slotEdge, alignment: 1 });
				for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]])
					room.rect(snap(c.x + sx * (SLOT_W / 2 - ART * 3)) - ART, snap(c.y + sy * (SLOT_H / 2 - ART * 3)) - ART, ART * 2, ART * 2).fill(COLOR.rivet);
			}
	};

	const layoutHud = () => {
		title.position.set(BOARD_SIZES.width / 2, -SYMBOL_HEIGHT * 0.42);
		const fit = Math.min(1, (BOARD_SIZES.width * 0.55) / Math.max(1, title.width / title.scale.x));
		title.scale.set(fit);
		lamps.forEach((g, i) => {
			const x = BOARD_SIZES.width * 0.82 + (i - 1) * SYMBOL_WIDTH * 0.22;
			const y = -SYMBOL_HEIGHT * 0.42;
			const lit = i < lampsLit;
			g.clear();
			g.rect(snap(x - ART * 7), snap(y - ART * 5), ART * 14, ART * 10).fill(lit ? COLOR.alarmLight : COLOR.lampOff).stroke({ width: ART, color: COLOR.ink });
			if (lit) g.rect(snap(x - ART * 5), snap(y - ART * 3), ART * 4, ART * 2).fill(0xffffff);
		});
		totalText.position.set(BOARD_SIZES.width / 2, BOARD_SIZES.height + SYMBOL_HEIGHT * 0.36);
		totalText.text = total > 0 ? money(total) : '';
	};

	/** the icon of a cell kind, in art px, centred on (0, 0) */
	const drawTile = (g: PIXI.Graphics, name: string, spent = false) => {
		g.clear();
		const w = SLOT_W - ART * 2;
		const h = SLOT_H - ART * 2;
		const face = { V: COLOR.gold, K: COLOR.steel, D: spent ? 0x4a1414 : COLOR.tnt, A: COLOR.alarm }[name] ?? COLOR.gold;
		const lite = { V: COLOR.goldLight, K: COLOR.steelLight, D: COLOR.tntLight, A: COLOR.alarmLight }[name] ?? COLOR.goldLight;
		g.rect(-w / 2, -h / 2, w, h).fill(face).stroke({ width: ART * 2, color: COLOR.ink, alignment: 1 });
		g.rect(-w / 2 + ART * 2, -h / 2 + ART * 2, w - ART * 4, ART * 2).fill({ color: lite, alpha: 0.85 });
		const u = ART;
		if (name === 'V') {
			// a vault door: a dial and two bolts, upper half (the cash sits below)
			g.circle(0, -h * 0.16, u * 6).fill(COLOR.ink);
			g.circle(0, -h * 0.16, u * 4).fill(lite);
			g.rect(-u, -h * 0.16 - u * 4, u * 2, u * 8).fill(COLOR.ink);
			g.rect(-w * 0.36, -h * 0.22, u * 4, u * 3).fill(COLOR.ink);
			g.rect(w * 0.36 - u * 4, -h * 0.22, u * 4, u * 3).fill(COLOR.ink);
		} else if (name === 'K') {
			// a key: ring bow, shaft, two teeth
			g.circle(-u * 9, -h * 0.14, u * 5).fill(COLOR.goldLight);
			g.circle(-u * 9, -h * 0.14, u * 2).fill(COLOR.steel);
			g.rect(-u * 4, -h * 0.14 - u, u * 16, u * 3).fill(COLOR.goldLight);
			g.rect(u * 7, -h * 0.14 + u * 2, u * 2, u * 4).fill(COLOR.goldLight);
			g.rect(u * 10, -h * 0.14 + u * 2, u * 2, u * 3).fill(COLOR.goldLight);
		} else if (name === 'D') {
			// three sticks of dynamite and a fuse
			for (let i = -1; i <= 1; i++) g.rect(i * u * 5 - u * 2, -u * 7, u * 4, u * 15).fill(spent ? 0x6a2a20 : COLOR.tntLight).stroke({ width: u, color: COLOR.ink });
			g.rect(-u * 8, -u * 1, u * 16, u * 3).fill(COLOR.ink);
			if (!spent) g.rect(u * 1, -u * 11, u, u * 4).fill(COLOR.ink).rect(u * 2, -u * 12, u * 2, u * 2).fill(COLOR.alarmLight);
		} else if (name === 'A') {
			// a siren dome on a base
			g.rect(-u * 8, u * 4, u * 16, u * 4).fill(COLOR.ink);
			g.rect(-u * 6, -u * 6, u * 12, u * 10).fill(COLOR.tntLight).stroke({ width: u, color: COLOR.ink });
			g.rect(-u * 3, -u * 4, u * 3, u * 4).fill(0xffffff);
		}
	};

	const setSlot = (p: { reel: number; row: number }, name: string, value: number) => {
		const k = key(p);
		let slot = slots.get(k);
		if (!slot) {
			const root = new PIXI.Container();
			const tile = new PIXI.Graphics();
			const label = new PIXI.Text({ text: '', style: numberStyle(40, 0xffffff) });
			label.anchor.set(0.5);
			label.y = SLOT_H * 0.22;
			root.addChild(tile, label);
			const c = centre(p);
			root.position.set(c.x, c.y);
			slotsLayer.addChild(root);
			slot = { root, tile, label, name: '', value: -1 };
			slots.set(k, slot);
		}
		if (slot.name !== name) drawTile(slot.tile, name);
		slot.name = name;
		slot.value = value;
		slot.label.text = value > 0 ? money(value) : '';
		slot.label.style.fill = name === 'V' ? COLOR.ink : 0xffffff;
		slot.label.style.stroke = { color: name === 'V' ? COLOR.goldLight : COLOR.ink, width: 5, join: 'round' };
		const fit = Math.min(1, (SLOT_W * 0.86) / Math.max(1, slot.label.width / slot.label.scale.x));
		slot.label.scale.set(fit);
		return slot;
	};

	const punchSlot = (slot: Slot, size = 1) => {
		const d = 0.26 / speed();
		return animate(d, (u) => !slot.root.destroyed && slot.root.scale.set(Math.max(0.01, 1 + (punch(u * d, d) - 1) * size)));
	};

	const flashRect = (x: number, y: number, w: number, h: number, color: number, dur: number, peak = 0.8) => {
		const g = new PIXI.Graphics();
		g.rect(x, y, w, h).fill(color);
		g.blendMode = 'add';
		fx.addChild(g);
		return animate(dur, (u) => {
			g.alpha = peak * (1 - u);
			if (u >= 1) g.destroy();
		});
	};

	const recount = () => {
		total = [...slots.values()].reduce((sum, s) => sum + Math.max(0, s.value), 0);
		layoutHud();
	};

	const show = (kind: HoldKind) => {
		root.visible = true;
		const name = kind === 'MHS' ? FEATURE_NAMES.buy3 : kind === 'SHS' ? FEATURE_NAMES.sfg : FEATURE_NAMES.fg;
		title.text = String(name);
		title.scale.set(1);
		drawRoom();
	};

	const api: HoldSpinStageApi = {
		start: async (kind, vaults, respins) => {
			api.clear();
			show(kind);
			lampsLit = respins;
			total = 0;
			layoutHud();
			root.alpha = 0;
			await animate(0.3 / speed(), (u) => (root.alpha = u));
			for (const v of vaults) {
				const slot = setSlot(v, 'V', v.value);
				sfx('multiplier_stamp', 0.7);
				void punchSlot(slot);
				recount();
				await wait(0.09 / speed());
			}
			await wait(0.3 / speed());
		},
		respin: async (r) => {
			const s = speed();
			// the lamps: one goes out as the spin starts (a reset relights them after the landings)
			lampsLit = Math.max(0, lampsLit - 1);
			layoutHud();
			// the empty slots flicker while the respin runs
			const empty: { reel: number; row: number }[] = [];
			for (let reel = 0; reel < 5; reel++) for (let row = 1; row <= 4; row++) if (!slots.has(key({ reel, row }))) empty.push({ reel, row });
			const flicker = new PIXI.Graphics();
			fx.addChild(flicker);
			sfx('reel_stop', 0.5);
			await animate(0.5 / s, (u) => {
				flicker.clear();
				empty.forEach((p, i) => {
					const c = centre(p);
					const on = Math.floor(u * 10 + i * 0.7) % 2 === 0;
					if (on) flicker.rect(snap(c.x - SLOT_W / 2), snap(c.y - SLOT_H / 2), snap(SLOT_W), snap(SLOT_H)).fill({ color: COLOR.slotEdge, alpha: 0.5 * (1 - u) });
				});
				if (u >= 1) flicker.destroy();
			});
			// landings
			for (const l of r.landed) {
				const slot = setSlot(l, l.name, l.value);
				sfx(l.name === 'V' ? 'multiplier_stamp' : 'wild_pop', 0.85);
				void punchSlot(slot, 1.2);
				recount();
				await wait(0.14 / s);
			}
			if (r.reset) {
				lampsLit = r.respinsLeft;
				layoutHud();
				sfx('plus_spins', 0.8);
				lamps.forEach((g) => void animate(0.3 / s, (u) => (g.alpha = 0.4 + 0.6 * u)));
				await wait(0.2 / s);
			}
			// dynamite, one stick at a time, in reading order: its row doubles
			for (const d of r.dynamite) {
				const c = centre(d);
				sfx('duel_flash', 0.9);
				await flashRect(0, c.y - SYMBOL_HEIGHT / 2, BOARD_SIZES.width, SYMBOL_HEIGHT, COLOR.tntLight, 0.35 / s, 0.6);
				const dslot = slots.get(key(d));
				if (dslot) drawTile(dslot.tile, 'D', true);
				for (const cell of d.cells) {
					const target = slots.get(key(cell));
					const slot = setSlot(cell, target?.name ?? 'V', cell.value);
					void punchSlot(slot, 1.3);
				}
				recount();
				await wait(0.2 / s);
			}
			// keys: each collects every other cell, the book's value after it
			for (const k of r.keys) {
				const to = centre(k);
				const sources = [...slots.entries()].filter(([kk, sl]) => kk !== key(k) && sl.value > 0).map(([kk]) => {
					const [reel, row] = kk.split(':').map(Number);
					return centre({ reel, row });
				});
				const threads = new PIXI.Graphics();
				threads.blendMode = 'add';
				fx.addChild(threads);
				sfx('meter_fill', 0.8);
				await animate(0.42 / s, (u) => {
					threads.clear();
					for (const a of sources) {
						const head = clamp01(u * 1.4);
						const tail = clamp01(u * 1.4 - 0.4);
						threads
							.moveTo(a.x + (to.x - a.x) * tail, a.y + (to.y - a.y) * tail)
							.lineTo(a.x + (to.x - a.x) * head, a.y + (to.y - a.y) * head)
							.stroke({ width: ART * 1.5, color: COLOR.thread, alpha: 0.9 });
					}
					if (u >= 1) threads.destroy();
				});
				const before = slots.get(key(k))?.value ?? 0;
				const slot = setSlot(k, 'K', k.value);
				sfx('board_number', 0.85);
				void punchSlot(slot, 1.4);
				const d = 0.3 / s;
				await animate(d, (u) => {
					slot.label.text = money(Math.round(before + (k.value - before) * u));
				});
				slot.label.text = money(k.value);
				recount();
				await wait(0.12 / s);
			}
			// the book's total is the truth
			total = r.total;
			lampsLit = r.respinsLeft;
			layoutHud();
		},
		finish: async (end) => {
			const s = speed();
			for (const c of end.cells) setSlot(c, c.name, c.value);
			const ordered = [...end.cells].sort((a, b) => a.row - b.row || a.reel - b.reel);
			for (const c of ordered) {
				const slot = slots.get(key(c));
				if (!slot || c.value <= 0) continue;
				void flashRect(centre(c).x - SLOT_W / 2, centre(c).y - SLOT_H / 2, SLOT_W, SLOT_H, 0xffffff, 0.2 / s, 0.5);
				await wait(0.06 / s);
			}
			if (end.grand) {
				sfx('win_cap', 1);
				const banner = new PIXI.Container();
				const band = new PIXI.Graphics();
				band.rect(-BOARD_SIZES.width / 2, -SYMBOL_HEIGHT * 0.45, BOARD_SIZES.width, SYMBOL_HEIGHT * 0.9).fill({ color: COLOR.ink, alpha: 0.88 });
				const word = new PIXI.Text({ text: `GRAND  ${money(end.grandValue)}`, style: numberStyle(80, COLOR.goldLight) });
				word.anchor.set(0.5);
				word.scale.set(Math.min(1, (BOARD_SIZES.width * 0.9) / Math.max(1, word.width)));
				banner.addChild(band, word);
				banner.position.set(BOARD_SIZES.width / 2, BOARD_SIZES.height / 2);
				fx.addChild(banner);
				const d = 0.3 / s;
				await animate(d, (u) => banner.scale.set(1, Math.max(0.01, punch(u * d, d))));
				await wait(1.2 / s);
				await animate(0.2 / s, (u) => (banner.alpha = 1 - u));
				banner.destroy({ children: true });
			}
			total = end.amount;
			layoutHud();
			await wait(0.3 / s);
		},
		restore: (kind, cells, respinsLeft) => {
			api.clear();
			show(kind);
			for (const c of cells) setSlot(c, c.name, c.value);
			lampsLit = respinsLeft;
			recount();
			root.alpha = 1;
		},
		clear: () => {
			for (const slot of slots.values()) slot.root.destroy({ children: true });
			slots.clear();
			fx.removeChildren().forEach((c) => c.destroy({ children: true }));
			total = 0;
			root.visible = false;
		},
	};

	// ── frame ────────────────────────────────────────────────────────────────
	const root = createStage((t) => {
		clock = t;
		const done: Anim[] = [];
		for (const a of anims) {
			if (t < a.start) continue;
			const u = clamp01((t - a.start) / a.dur);
			a.update(u);
			if (u >= 1) done.push(a);
		}
		if (done.length) {
			anims = anims.filter((a) => !done.includes(a));
			done.forEach((a) => a.resolve());
		}
	});
	root.addChild(room, slotsLayer, fx, hud);
	root.zIndex = 8;
	root.visible = false;
	root.label = 'hold-spin-stage';
	props.onready(api);
</script>
