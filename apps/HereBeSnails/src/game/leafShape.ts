/**
 * The leaf that turns over the screen, as a bent sheet: pure geometry, no pixi (components/PageTurn.svelte draws it).
 *
 * Shutting, it hangs on the right edge of the screen and falls over it from the right; opening, it hangs on the left edge and
 * goes over to the left. Both times that is a page turned forward, so the same side leads. The free edge lags behind the
 * hinge, which bends the sheet, and what comes up towards the reader is drawn larger.
 */
export const COLUMNS = 28;
export const ROWS = 6;

type Size = { width: number; height: number };
/** x, y per point, row by row; `shade` per point: 0 lit, 0.5 plain, 1 in the dark; `edge`: where the free edge is, `lift` 0..1 */
export type LeafShape = { positions: Float32Array; shades: Float32Array; edge: number; lift: number };

/** the eye is this many screen widths over the page */
const EYE = 2.3;
const LAG = 0.95;

/** `cover` 0..1 comes down over the screen, 1..2 leaves it (game/pageTurn.svelte.ts) */
export const leafShape = (cover: number, { width, height }: Size, into?: LeafShape): LeafShape => {
	const shape = into ?? { positions: new Float32Array((COLUMNS + 1) * (ROWS + 1) * 2), shades: new Float32Array((COLUMNS + 1) * (ROWS + 1)), edge: 0, lift: 0 };
	const opening = cover > 1;
	const u = Math.min(1, Math.max(0, opening ? cover - 1 : cover));
	const bend = LAG * Math.sin(Math.PI * u) * (opening ? 1 : 1 - 0.35 * u);
	const hinge = opening ? 0 : width;
	const step = width / COLUMNS;
	const far = Math.max(width, height * 0.75) * EYE;
	// the turn starts where the first bit of the sheet comes in sight and ends where the last one goes: no time passes off screen
	const sight = Math.atan(width / 2 / far);
	const turn = opening ? (Math.PI / 2 - sight) * u : Math.PI / 2 + sight + (Math.PI / 2 - sight) * u;
	let x = hinge;
	let z = 0;
	for (let i = 0; i <= COLUMNS; i++) {
		// the angle of the sheet here: flat to the right is 0, flat to the left is a half turn
		const angle = Math.max(0, turn - bend * (i / COLUMNS) ** 1.4);
		if (i) {
			x += Math.cos(angle) * step;
			z += Math.sin(angle) * step;
		}
		const near = far / Math.max(far * 0.2, far - z);
		const steep = Math.sin(angle);
		// light comes from the left: a sheet that faces it is bright, one that leans over is dark
		const shade = 0.5 + (opening ? 0.5 * steep * (0.35 + 0.65 * (i / COLUMNS)) - 0.18 * Math.sin(Math.PI * (i / COLUMNS)) * steep : 0.55 * steep * (0.3 + 0.7 * (i / COLUMNS)) - 0.2 * Math.sin(Math.PI * (i / COLUMNS)) * steep);
		// columns run from the left of the picture to its right in both halves
		const column = opening ? i : COLUMNS - i;
		for (let row = 0; row <= ROWS; row++) {
			const at = row * (COLUMNS + 1) + column;
			shape.positions[at * 2] = width / 2 + (x - width / 2) * near;
			shape.positions[at * 2 + 1] = height / 2 + ((row / ROWS) * height - height / 2) * near;
			shape.shades[at] = Math.min(1, Math.max(0, shade));
		}
		if (i === COLUMNS) shape.edge = width / 2 + (x - width / 2) * near;
	}
	shape.lift = Math.min(1, z / width);
	return shape;
};

export const leafIndices = (columns = COLUMNS, rows = ROWS) => {
	const out: number[] = [];
	for (let row = 0; row < rows; row++)
		for (let column = 0; column < columns; column++) {
			const a = row * (columns + 1) + column;
			const b = a + columns + 1;
			out.push(a, a + 1, b, a + 1, b + 1, b);
		}
	return new Uint32Array(out);
};
/** the picture fills the screen; what does not fit is cut off on the left, where there is nothing but paper */
export const leafUvs = ({ width, height }: Size, art: { w: number; h: number }) => {
	const k = Math.max(width / art.w, height / art.h);
	const [w, h] = [width / (art.w * k), height / (art.h * k)];
	const uvs = new Float32Array((COLUMNS + 1) * (ROWS + 1) * 2);
	for (let row = 0; row <= ROWS; row++)
		for (let column = 0; column <= COLUMNS; column++) {
			const at = (row * (COLUMNS + 1) + column) * 2;
			uvs[at] = 1 - w + (column / COLUMNS) * w;
			uvs[at + 1] = (1 - h) / 2 + (row / ROWS) * h;
		}
	return uvs;
};

/** a piece of the sheet, of its width and height: what is printed there lies on it and bends with it */
export type Print = { x: number; y: number; width: number; height: number };
const PRINT_COLUMNS = 14;
const PRINT_ROWS = 4;
/** its points where the sheet has carried them; `leafIndices(PRINT_COLUMNS, PRINT_ROWS)` joins them, as they join the sheet's */
export const printOn = ({ positions }: LeafShape, { x, y, width, height }: Print, into = new Float32Array((PRINT_COLUMNS + 1) * (PRINT_ROWS + 1) * 2)) => {
	for (let row = 0; row <= PRINT_ROWS; row++)
		for (let column = 0; column <= PRINT_COLUMNS; column++) {
			const c = Math.min(COLUMNS - 1e-6, Math.max(0, (x + (width * column) / PRINT_COLUMNS) * COLUMNS));
			const r = Math.min(ROWS - 1e-6, Math.max(0, (y + (height * row) / PRINT_ROWS) * ROWS));
			const [left, top] = [Math.floor(c), Math.floor(r)];
			const at = (row * (PRINT_COLUMNS + 1) + column) * 2;
			for (const axis of [0, 1]) {
				const point = (a: number, b: number) => positions[((top + b) * (COLUMNS + 1) + left + a) * 2 + axis];
				const upper = point(0, 0) + (point(1, 0) - point(0, 0)) * (c - left);
				const lower = point(0, 1) + (point(1, 1) - point(0, 1)) * (c - left);
				into[at + axis] = upper + (lower - upper) * (r - top);
			}
		}
	return into;
};
export const printIndices = () => leafIndices(PRINT_COLUMNS, PRINT_ROWS);
/** the whole picture, once */
export const printUvs = () => Float32Array.from({ length: (PRINT_COLUMNS + 1) * (PRINT_ROWS + 1) * 2 }, (_, i) => (i % 2 ? Math.floor((i >> 1) / (PRINT_COLUMNS + 1)) / PRINT_ROWS : ((i >> 1) % (PRINT_COLUMNS + 1)) / PRINT_COLUMNS));
/**
 * Where the emblem and the name under it stand on the page, both of its size: in the middle of the paper beside the vine. Without
 * a name the emblem has that to itself. `emblem` and `name`: width to height of either picture.
 */
export const printsOn = ({ width, height }: Size, art: { w: number; h: number; clear: number }, emblem: number, name: number | null): { emblem: Print; name: Print | null } => {
	const free = width - (1 - art.clear) * art.w * Math.max(width / art.w, height / art.h);
	const high = Math.min(height * (name ? 0.4 : 0.46), (free * 0.66) / emblem);
	const under = name ? Math.min((free * 0.9) / name, height * 0.17) : 0;
	const gap = under * 0.18;
	const top = (height - high - gap - under) / 2;
	const middle = (y: number, w: number, h: number): Print => ({ x: (free - w) / 2 / width, y: y / height, width: w / width, height: h / height });
	return { emblem: middle(top, high * emblem, high), name: name ? middle(top + high + gap, under * name, under) : null };
};
