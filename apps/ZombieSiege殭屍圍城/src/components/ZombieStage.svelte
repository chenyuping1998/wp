<script lang="ts" module>
	import type { Position } from '../game/types';
	import type { BookShot, BookStickyWild } from '../game/typesBookEvent';

	export type ZombieStageApi = {
		shoot: (shots: BookShot[], sticky: BookStickyWild[], free: boolean, onCell: (p: Position) => void) => Promise<void>;
		dawn: (sticky: BookStickyWild[]) => Promise<void>;
		setSticky: (sticky: BookStickyWild[]) => void;
		spinEnd: () => void;
		clear: () => void;
	};
</script>

<script lang="ts">
	import * as PIXI from 'pixi.js';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { SYMBOL_WIDTH, SYMBOL_HEIGHT, BOARD_SIZES, reelCenterX, rowCenterY } from '../game/constants';
	import { createStage, punch, clamp01, plateNumberStyle } from '../game/featureStage';

	/**
	 * Zombie Siege's board layer (SPEC §3, animation brief §4), drawn in code until the art batches land:
	 *
	 *   shoot   each survivor row in turn, top first: a muzzle flash at reel 1's right edge, one bullet streak
	 *           running the row; every zombie it reaches flashes, drops pixel chunks and turns W (onCell);
	 *           a sticky W already in the row takes +1 (its plate punches, "+1" rises).
	 *   dawn    the last free spin: an amber band sweeps the board left to right; each plate doubles as it passes.
	 *   sticky  a barricade frame round every sticky W and its multiplier plate (x2 and up).
	 *
	 * Base-game W from a shot last one spin (spinEnd); sticky W stay until the free games end (clear).
	 * Placeholder look: pixel chunks and flat bands, no rings or sparkles (house rule); every beat halves in Turbo.
	 */
	type Props = { onready: (api: ZombieStageApi) => void };
	const props: Props = $props();
	const context = getContext();

	const speed = () => (stateBet.isTurbo ? 2 : 1);
	const ART = SYMBOL_WIDTH / 64;
	const snap = (v: number) => Math.round(v / ART) * ART;
	const key = (p: { reel: number; row: number }) => `${p.reel}:${p.row}`;
	const centre = (p: { reel: number; row: number }) => ({ x: reelCenterX(p.reel), y: rowCenterY(p.row) });

	const COLOR = {
		ink: 0x14161c,
		wood: 0x5b3a22,
		woodLight: 0x8a5a32,
		blood: 0x4f8a2b,
		bloodLight: 0x8be04a,
		muzzle: 0xffe08a,
		tracer: 0xfff4c4,
		dawn: 0xffb347,
	};

	// sounds: Hero Squad's cues stand in until the Zombie Siege pack (sound brief) is made
	// ── clock and tweens ─────────────────────────────────────────────────────
	let clock = 0;
	type Anim = { start: number; dur: number; update: (u: number) => void; resolve: () => void };
	let anims: Anim[] = [];
	const animate = (dur: number, update: (u: number) => void, delay = 0) =>
		new Promise<void>((resolve) => anims.push({ start: clock + delay, dur: Math.max(0.001, dur), update, resolve }));
	const wait = (seconds: number) => animate(seconds, () => {});

	// ── layers ───────────────────────────────────────────────────────────────
	const frames = new PIXI.Container();
	const plates = new PIXI.Container();
	const fx = new PIXI.Container();

	type Cell = { mult: number; sticky: boolean; frame: PIXI.Graphics; plate: PIXI.Container | null };
	const cells = new Map<string, Cell>();

	const drawFrame = (g: PIXI.Graphics, p: Position) => {
		const c = centre(p);
		const w = SYMBOL_WIDTH * 0.94;
		const h = SYMBOL_HEIGHT * 0.94;
		const t = snap(ART * 3);
		g.clear();
		g.rect(c.x - w / 2, c.y - h / 2, w, h).stroke({ width: t, color: COLOR.wood, alignment: 1 });
		g.rect(c.x - w / 2 + t, c.y - h / 2 + t, w - 2 * t, h - 2 * t).stroke({ width: ART, color: COLOR.woodLight, alignment: 1 });
		// nail heads in the four corners (one art px squares)
		for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]])
			g.rect(snap(c.x + sx * (w / 2 - t * 1.5)) - ART, snap(c.y + sy * (h / 2 - t * 1.5)) - ART, ART * 2, ART * 2).fill(COLOR.ink);
	};

	const makePlate = (mult: number, p: Position) => {
		const plate = new PIXI.Container();
		const num = new PIXI.Text({ text: `×${mult}`, style: plateNumberStyle(mult, 64) });
		num.anchor.set(0.5);
		const fit = Math.min(1, (SYMBOL_WIDTH * 0.5) / Math.max(1, num.width), (SYMBOL_HEIGHT * 0.34) / Math.max(1, num.height));
		num.scale.set(fit);
		const back = new PIXI.Graphics();
		const bw = snap(num.width + ART * 6);
		const bh = snap(num.height * 0.8 + ART * 2);
		back.rect(-bw / 2, -bh / 2, bw, bh).fill({ color: COLOR.ink, alpha: 0.82 }).stroke({ width: ART, color: COLOR.woodLight });
		plate.addChild(back, num);
		const c = centre(p);
		plate.position.set(c.x + SYMBOL_WIDTH * 0.24, c.y + SYMBOL_HEIGHT * 0.28);
		return plate;
	};

	const setCell = (p: Position, mult: number, sticky: boolean) => {
		const k = key(p);
		let cell = cells.get(k);
		if (!cell) {
			const frame = new PIXI.Graphics();
			frames.addChild(frame);
			cell = { mult: 0, sticky, frame, plate: null };
			cells.set(k, cell);
		}
		cell.sticky = sticky;
		cell.frame.visible = sticky;
		if (sticky) drawFrame(cell.frame, p);
		if (cell.mult !== mult) {
			cell.plate?.destroy({ children: true });
			cell.plate = mult >= 2 ? makePlate(mult, p) : null;
			if (cell.plate) plates.addChild(cell.plate);
			cell.mult = mult;
		}
		return cell;
	};

	const dropCell = (k: string) => {
		const cell = cells.get(k);
		if (!cell) return;
		cell.frame.destroy();
		cell.plate?.destroy({ children: true });
		cells.delete(k);
	};

	const punchPlate = (cell: Cell | undefined) => {
		const plate = cell?.plate;
		if (!plate) return Promise.resolve();
		const d = 0.24 / speed();
		return animate(d, (u) => !plate.destroyed && plate.scale.set(Math.max(0.01, punch(u * d, d))));
	};

	const floatText = (text: string, at: { x: number; y: number }, color: number) => {
		const t = new PIXI.Text({ text, style: { ...plateNumberStyle(2, 44), fill: color } });
		t.anchor.set(0.5);
		t.position.set(at.x, at.y);
		fx.addChild(t);
		const d = 0.55 / speed();
		return animate(d, (u) => {
			t.y = at.y - SYMBOL_HEIGHT * 0.35 * u;
			t.alpha = u < 0.6 ? 1 : 1 - (u - 0.6) / 0.4;
			if (u >= 1) t.destroy();
		});
	};

	/** the hit: the cell flashes pale, then pixel chunks fall out of it */
	const hit = (p: Position) => {
		const c = centre(p);
		const flash = new PIXI.Graphics();
		flash.rect(c.x - SYMBOL_WIDTH / 2, c.y - SYMBOL_HEIGHT / 2, SYMBOL_WIDTH, SYMBOL_HEIGHT).fill(0xffffff);
		flash.blendMode = 'add';
		fx.addChild(flash);
		const chunks = new PIXI.Graphics();
		fx.addChild(chunks);
		const bits = Array.from({ length: 14 }, (_, i) => ({
			x: c.x + (((i * 37) % 13) - 6) * ART * 2,
			y: c.y + (((i * 53) % 9) - 4) * ART * 2,
			vx: (((i * 29) % 11) - 5) * ART * 12,
			vy: -(((i * 17) % 7) + 3) * ART * 12,
			s: ART * (1 + (i % 3)),
			col: i % 3 === 0 ? COLOR.bloodLight : COLOR.blood,
		}));
		const d = 0.5 / speed();
		return animate(d, (u) => {
			flash.alpha = 0.7 * (1 - clamp01(u * 3));
			chunks.clear();
			const t = u * d * speed();
			for (const b of bits)
				chunks.rect(snap(b.x + b.vx * t), snap(b.y + b.vy * t + ART * 220 * t * t), b.s, b.s).fill({ color: b.col, alpha: 1 - u });
			if (u >= 1) {
				flash.destroy();
				chunks.destroy();
			}
		});
	};

	/** one survivor row: muzzle flash, a streak to the row's far end, every target / lift on contact */
	const fireRow = async (shot: BookShot, free: boolean, onCell: (p: Position) => void, sticky: Map<string, number>) => {
		const s = speed();
		const y = rowCenterY(shot.row);
		const x0 = reelCenterX(0) + SYMBOL_WIDTH * 0.42;
		const x1 = reelCenterX(4) + SYMBOL_WIDTH * 0.5;
		const muzzle = new PIXI.Graphics();
		muzzle.ellipse(x0, y, SYMBOL_WIDTH * 0.12, SYMBOL_HEIGHT * 0.16).fill(COLOR.muzzle);
		muzzle.blendMode = 'add';
		fx.addChild(muzzle);
		void animate(0.16 / s, (u) => {
			muzzle.alpha = 1 - u;
			muzzle.scale.set(1);
			if (u >= 1) muzzle.destroy();
		});
		context.eventEmitter.broadcast({ type: 'soundCue', name: 'wild_release', volume: 0.9 });
		const events = [
			...shot.targets.map((p) => ({ p, kind: 'target' as const })),
			...shot.lifted.map((p) => ({ p, kind: 'lift' as const })),
		].sort((a, b) => a.p.reel - b.p.reel);
		const streak = new PIXI.Graphics();
		fx.addChild(streak);
		const dur = 0.26 / s;
		const done = new Set<string>();
		const pending: Promise<void>[] = [];
		await animate(dur, (u) => {
			const head = x0 + (x1 - x0) * u;
			streak.clear();
			streak.rect(Math.max(x0, head - SYMBOL_WIDTH * 0.9), snap(y) - ART, Math.min(SYMBOL_WIDTH * 0.9, head - x0), ART * 2).fill({ color: COLOR.tracer, alpha: 0.9 });
			for (const e of events) {
				const k = key(e.p);
				if (done.has(k) || reelCenterX(e.p.reel) > head) continue;
				done.add(k);
				if (e.kind === 'target') {
					onCell(e.p);
					context.eventEmitter.broadcast({ type: 'soundCue', name: 'wild_pop', volume: 0.85 });
					pending.push(hit(e.p));
					const cell = setCell(e.p, free ? 1 : shot.multiplier, free);
					pending.push(punchPlate(cell));
				} else {
					const cell = setCell(e.p, sticky.get(k) ?? 1, true);
					context.eventEmitter.broadcast({ type: 'soundCue', name: 'multiplier_stamp', volume: 0.8 });
					pending.push(punchPlate(cell), floatText('+1', centre(e.p), COLOR.bloodLight));
				}
			}
			if (u >= 1) streak.destroy();
		});
		await Promise.all(pending);
	};

	const api: ZombieStageApi = {
		shoot: async (shots, sticky, free, onCell) => {
			const after = new Map(sticky.map((w) => [key(w), w.multiplier]));
			for (const shot of shots) {
				await fireRow(shot, free, onCell, after);
				await wait(0.08 / speed());
			}
			// the book's sticky set after the shots is the truth
			if (free) api.setSticky(sticky);
		},
		dawn: async (sticky) => {
			const s = speed();
			const band = new PIXI.Graphics();
			band.blendMode = 'add';
			fx.addChild(band);
			const next = new Map(sticky.map((w) => [key(w), w]));
			const doubled = new Set<string>();
			const pending: Promise<void>[] = [];
			context.eventEmitter.broadcast({ type: 'soundCue', name: 'volley_multiplier', volume: 1 });
			const d = 0.9 / s;
			await animate(d, (u) => {
				const x = -SYMBOL_WIDTH + (BOARD_SIZES.width + SYMBOL_WIDTH * 2) * u;
				band.clear();
				for (let i = 0; i < 6; i++)
					band.rect(x - SYMBOL_WIDTH * (0.15 * i), 0, SYMBOL_WIDTH * 0.15, BOARD_SIZES.height).fill({ color: COLOR.dawn, alpha: 0.32 * (1 - i / 6) });
				for (const [k, w] of next) {
					if (doubled.has(k) || reelCenterX(w.reel) > x) continue;
					doubled.add(k);
					const cell = setCell(w, w.multiplier, true);
					pending.push(punchPlate(cell), floatText('×2', centre(w), COLOR.dawn));
				}
				if (u >= 1) band.destroy();
			});
			api.setSticky(sticky);
			await Promise.all(pending);
		},
		setSticky: (sticky) => {
			const keep = new Set(sticky.map(key));
			for (const [k, cell] of cells) if (cell.sticky && !keep.has(k)) dropCell(k);
			for (const w of sticky) setCell(w, w.multiplier, true);
		},
		spinEnd: () => {
			for (const [k, cell] of cells) if (!cell.sticky) dropCell(k);
		},
		clear: () => {
			for (const k of [...cells.keys()]) dropCell(k);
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
		// while lines are drawn, a plate off the paying cells steps back
		const winning = context.stateGame.winningCells;
		for (const [k, cell] of cells) {
			if (!cell.plate) continue;
			const [reel, row] = k.split(':').map(Number);
			cell.plate.alpha = winning.length > 0 && !winning.some((w) => w.reel === reel && w.row === row) ? 0.45 : 1;
		}
	});
	root.addChild(frames, plates, fx);
	root.zIndex = 7;
	root.label = 'zombie-stage';
	props.onready(api);
</script>
