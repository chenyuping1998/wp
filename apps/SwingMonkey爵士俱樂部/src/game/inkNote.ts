/**
 * The printed eighth notes that leave an instrument on the beats it is heard on (components/SymbolFrameAct.svelte).
 *
 * Drawn once as vector shapes in the club's two inks (burgundy on a paper edge, the colours of the ink notes the older
 * mesh act typeset) and shared by every copy on the board. A note springs out of the instrument, rides up in a slow
 * sway and is gone before the next bar: nothing lingers over the board.
 */
import { Graphics, GraphicsContext, type Container } from 'pixi.js';

const INK = 0x8e2936, PAPER = 0xf4e7c8;
const LIFE = 640;

/** a note head: an ellipse leaning up to the right */
const head = (cx: number, cy: number, rx = 7.6, ry = 5.6) => {
	const points: number[] = [], c = Math.cos(-0.4), s = Math.sin(-0.4);
	for (let k = 0; k < 18; k++) {
		const x = Math.cos((k / 18) * Math.PI * 2) * rx, y = Math.sin((k / 18) * Math.PI * 2) * ry;
		points.push(cx + x * c - y * s, cy + x * s + y * c);
	}
	return points;
};
const stem = (x: number, top: number, bottom: number) => [x - 1.3, top, x + 1.3, top, x + 1.3, bottom, x - 1.3, bottom];
/** the flag, one swelling stroke */
const flag = [1.2, -20, 3.4, -13, 9.4, -9.4, 12.2, -3, 11, 4.6, 9.6, 5, 9.2, -0.4, 6.4, -4.8, 1.2, -7.4];
const SHAPES = [
	[head(-5.6, 12), stem(1.2, -20, 11), flag],
	[head(-11.6, 13), head(8.4, 9), stem(-4.8, -13, 12), stem(15.2, -17, 8), [-6.1, -14, 16.5, -18, 16.5, -11, -6.1, -7]],
];

let contexts: GraphicsContext[] | null = null;
const context = (kind: number) => {
	contexts ??= SHAPES.map((parts) => {
		const drawing = new GraphicsContext();
		for (const part of parts) drawing.poly(part).stroke({ width: 5, color: PAPER, join: 'round' });
		for (const part of parts) drawing.poly(part).fill(INK);
		return drawing;
	});
	return contexts[kind % contexts.length];
};

export type InkNotes = {
	/** a note leaves (x, y) at `hit` ms; every other one is a beamed pair and drifts the other way */
	add: (hit: number, x: number, y: number, index: number) => void;
	draw: (ms: number) => void;
};

/** the notes live in `parent` and go with it */
export const createInkNotes = (parent: Container): InkNotes => {
	const notes: { hit: number; x: number; y: number; way: number; view: Graphics }[] = [];
	return {
		add: (hit, x, y, index) => {
			const view = new Graphics(context(index));
			view.visible = false;
			parent.addChild(view);
			notes.push({ hit, x, y, way: index % 2 ? 1 : -1, view });
		},
		draw: (ms) => {
			for (const { hit, x, y, way, view } of notes) {
				const u = (ms - hit) / LIFE;
				view.visible = u > 0 && u < 1;
				if (!view.visible) continue;
				const rise = 1 - (1 - u) ** 2.2;
				view.position.set(x + way * (10 * rise + 5 * Math.sin(u * 7)), y - 50 * rise);
				view.rotation = way * (0.05 + 0.16 * Math.sin(u * 6));
				view.scale.set(u < 0.16 ? 0.3 + (u / 0.16) * 0.9 : 1.2 - 0.25 * Math.min(1, (u - 0.16) / 0.2));
				view.alpha = u < 0.6 ? 1 : 1 - ((u - 0.6) / 0.4) ** 1.6;
			}
		},
	};
};
