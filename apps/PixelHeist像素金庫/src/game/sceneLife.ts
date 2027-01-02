import { GUARD_BEAM, GUARD_FIRST } from './guardCels';
import { BREACH, guardFrame, sceneFit, type SceneFit } from './sceneTiming';
import { Container, Graphics, Rectangle, Sprite, Texture } from 'pixi.js';

const clamp = (x: number) => Math.max(0, Math.min(1, x));
const pulse = (t: number) => 0.5 + 0.5 * Math.sin(t);
/** Scene objects share a low-resolution render target. Reuse all geometry and
 * texture views while the room is mounted, even when the viewport changes. */
export function makeScenery(parent: Container, scene: string, portrait: boolean, plate: Texture, guard: Texture[]) {
	const layer = new Container();
	parent.addChild(layer);
	const owned: Texture[] = [];
	function crop(x: number, y: number, width: number, height: number) {
		const tex = new Texture({ source: plate.source, frame: new Rectangle(x, y, width, height) });
		owned.push(tex);
		const s = new Sprite(tex);
		layer.addChild(s);
		return s;
	}
	if (portrait) crop(0, 0, 292, 268);
	const g = new Graphics();
	layer.addChild(g);
	const door = sceneFit({ width: portrait ? 292 : 512, height: portrait ? 512 : 300 }, { top: 200, right: 400 }).door;
	const leaves =
		scene !== 'Mg'
			? []
			: [-1, 1].map((dir) => {
					const s = crop(door.x + (dir < 0 ? -door.half : 0), door.y, door.half, door.bottom - door.y);
					s.anchor.set(dir < 0 ? 0 : 1, 0);
					s.position.set(door.x + dir * door.half, door.y);
					return s;
				});
	const front = new Graphics();
	const man = new Sprite(guard[0] ?? Texture.EMPTY);
	man.anchor.set(46 / 92, 89 / 92);
	man.visible = scene === 'Mg' && !!guard.length;
	layer.addChild(front, man);
	const box = (x: number, y: number, w: number, h: number, color: number, alpha = 1, pen = g) =>
		pen.rect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)).fill({ color, alpha });
	const glint = (x: number, y: number, r: number, pen = front) => {
		if (r < 1) return;
		box(x - r, y, 2 * r + 1, 1, 0xfee9a6, 1, pen);
		box(x, y - r, 1, 2 * r + 1, 0xfdfdfd, 1, pen);
		box(x - 1, y - 1, 3, 3, 0xfdfdfd, 1, pen);
	};
	function lobby(t: number, ms: number, fit: SceneFit, reaction?: number) {
		const { guardX: x, foot: y } = fit;
		const markY = portrait ? 31 : 37;
		const open = clamp((ms - BREACH.open) / 540);
		const step = Math.round((1 - Math.cos(open * Math.PI)) * 0.45 * door.half);
		const n = ms < 0 && reaction !== undefined ? reaction : guardFrame(t, ms);
		man.position.set(x, y);
		man.texture = guard[n] ?? Texture.EMPTY;
		for (const leaf of leaves) {
			leaf.visible = step > 0;
			leaf.width = door.half - step;
		}
		// The neon diamond lights from its centre out. Two windows in the city
		// catch a moving reflection. Keep the glass clear during the breach.
		const j = Math.floor(t * 7) % 24;
		for (const side of [-1, 1]) {
			const v = Math.min(j, 20);
			const dx = Math.round(side * v * 1.25);
			box(door.x + dx - 1, markY + 21 - v, 3, 2, 0xfdfdfd, j < 20 ? 0.95 : 0);
		}
		box(door.x - 49, door.y - 14, 98, 2, ms >= 0 ? 0xfedd23 : 0xe239f8, 0.25 + 0.65 * pulse(t * 4));
		if (!step) {
			for (const side of [-1, 1]) {
				const left = door.x + (side < 0 ? -door.half + 6 : 7);
				const w = door.half - 13;
				const glassH = door.bottom - door.y - 26;
				const head = (t * 44 + (side < 0 ? 35 : 0)) % 224;
				for (let a = 0; a < w; a += 2) {
					const v = Math.round(head - a);
					if (v > 0 && v < glassH) box(left + a, door.y + 5 + v, 2, Math.min(5, glassH - v), 0xfee9a6, 0.28);
				}
			}
		} else {
			box(door.x - door.half, door.y, door.half * 2, door.bottom - door.y, 0xfdab05);
			for (const [inset, color] of [
				[2, 0xfedd23],
				[5, 0xfee9a6],
				[9, 0xfdfdfd],
			]) {
				const half = Math.max(1, step - inset);
				box(door.x - half, door.y + inset, 2 * half, door.bottom - door.y - inset, color);
			}
			for (const side of [-1, 1]) box(door.x + side * step - 1, door.y, 2, door.bottom - door.y, 0xfee9a6, 1, front);
			front
				.poly([
					door.x - step,
					door.bottom,
					door.x + step,
					door.bottom,
					door.x + step + 30,
					door.bottom + 48,
					door.x - step - 100,
					door.bottom + 48,
				])
				.fill({ color: 0xfedd23, alpha: open * 0.72 });
			for (let a = 0; a < 18; a++) {
				const p = (ms / 680 + a * 0.393) % 1;
				box(
					door.x + Math.sin(a * 7) * step * 1.45,
					door.bottom - p * 128,
					2,
					2 + (a % 4),
					a % 2 ? 0xfdfdfd : 0xfdab05,
					1,
					front,
				);
			}
		}
		// The guard shines a torch left, following his wrist on the patrol cels.
		box(x - (n >= 15 && n < 20 ? 36 : 19), y - 2, n >= 15 && n < 20 ? 72 : 39, 4, 0x0f0212, 0.6, front);
		if (n < 5 || n >= 20) {
			const pose = n < 5 ? n : n - 15;
			const face = GUARD_BEAM[n - GUARD_FIRST];
			const tx = x - (face?.[0] ?? [22,22,23,24,25,22,23,24,25,26,27,28,28,28,28,27,26,24,23,22,21,22,22,23,22][pose]),
				ty = y - (face?.[1] ?? [33,33,34,36,38,34,35,36,37,39,40,41,42,41,40,39,38,36,35,34,33,34,33,31,32][pose]);
			const tip = ty + Math.round(21 * Math.sin(t * 1.6) + 13);
			for (const [r, alpha] of [
				[18, 0.15],
				[9, 0.22],
			]) {
				front.poly([tx, ty - 2, tx - 60, tip - r, tx - 60, tip + r, tx, ty + 2]).fill({ color: 0xfee9a6, alpha });
			}
		}
		if (ms >= 0 && ms < 410) {
			const ty = y - 93 - Math.round(3 * pulse(ms / 45));
			box(x - 3, ty, 7, 13, 0x0f0212, 1, front);
			box(x - 1, ty + 1, 3, 10, 0xfedd23, 1, front);
			box(x - 2, ty + 14, 5, 5, 0x0f0212, 1, front);
			box(x - 1, ty + 15, 3, 3, 0xfedd23, 1, front);
		}
		if (n >= 17 && n < 20)
			for (let i = 0; i < 3; i++) {
				const a = ms / 135 + (i * Math.PI * 2) / 3;
				glint(x + 15 + Math.cos(a) * 16, y - 39 + Math.sin(a) * 5, 2 + i);
			}
		const dust = (ms - BREACH.thud) / 320;
		if (dust >= 0 && dust < 1)
			for (const side of [-1, 1])
				for (let i = 0; i < 5; i++) {
					const dx = side * (13 + i * 3 + dust * 17);
					const dy = 3 + (i % 3) * 3 + Math.sin(dust * Math.PI) * 9;
					box(x + dx, y - dy, Math.ceil(5 - 4 * dust), 2, 0xbdc2d9, 1 - dust, front);
				}
		// Teller's monitor and the reflections along the brass grille.
		if (!portrait) {
			box(23, 160, 24, 18, 0x013c46);
			for (let i = 0; i < 4; i++) box(25, 162 + i * 4, 4 + ((i * 11 + Math.floor(t * 6)) % 16), 1, 0x49e7fb, 0.85);
		}
		for (let i = 0; i < 3; i++)
			glint(
				(portrait ? 8 : 17) + i * (portrait ? 36 : 25),
				(portrait ? 60 : 81) + i * 7,
				Math.round(4 * Math.max(0, Math.sin(t * 3 - i * 2)) ** 6),
			);
	}
	function vault(t: number) {
		const gold = scene === 'Cb';
		const x = portrait ? (gold ? 141 : 159) : gold ? 347 : 375;
		const y = portrait ? (gold ? 96 : 90) : gold ? 112 : 111;
		const gap = portrait ? 16 : 20;
		const chase = Math.floor(t * 7) % 8;
		for (let i = 0; i < 5; i++) {
			const dist = Math.abs(i - Math.min(chase, 8 - chase));
			if (dist > 1) continue;
			box(x - 3, y + i * gap - 3, 7, 7, dist ? 0xfc1f1f : 0xfd7c13, 0.9);
			if (!dist) box(x - 2, y + i * gap - 2, 4, 4, 0xfee9a6);
		}
		const cx = portrait ? 223 : 448;
		const cy = portrait ? 127 : 158;
		for (let i = 0; i < 3; i++) {
			const a = t * 1.55 + (i * Math.PI * 2) / 3;
			const r = portrait ? 45 : 58;
			glint(cx + Math.cos(a) * r, cy + Math.sin(a) * r, Math.round(4 * pulse(t * 5 + i)));
		}
		if (gold) {
			for (let i = 0; i < 7; i++)
				glint(
					10 + ((i * 37) % 84),
					29 + ((i * 47) % (portrait ? 135 : 190)),
					Math.round(5 * pulse(t * 3 + i * 2) ** 6),
				);
		} else {
			const sy = Math.round((t * 36) % (portrait ? 108 : 151)) + 60;
			box(0, sy, 104, 2, 0x49e7fb, 0.48);
			box(0, sy - 6, 104, 6, 0x49e7fb, 0.1);
			const lit = Math.round(pulse(t * 5) * 6) / 6;
			const lamp = portrait ? cx : 481;
			g.poly([lamp, 12, lamp - 120, 52 + lit * 44, lamp + 100, 52 + lit * 44]).fill({
				color: 0xfc1f1f,
				alpha: 0.16 * lit,
			});
		}
	}
	return {
		update(t: number, ms: number, fit: SceneFit, reaction?: number) {
			layer.y = fit.shift;
			g.clear();
			front.clear();
			if (scene === 'Mg') lobby(t, ms, fit, reaction);
			else vault(t);
		},
		destroy() {
			layer.destroy({ children: true });
			owned.forEach((tex) => tex.destroy(false));
		},
	};
}
