import type { Plate } from './artMetrics';
import type { FullPage } from './fullPage';

/**
 * The two plates of a big win: how large, where, and how the title lands. It comes down much larger than it stays, and the whole
 * plate is on the page all the way: over a page that is not wide enough for that where it stands, it comes from its
 * middle, and from above. It never hides the lead's face.
 * No runtime imports: plain node loads this file (design/check_margin_layout.mjs).
 */
type Canvas = { width: number; height: number };
export type TitlePlates = { x: number; y: number; width: number; titleH: number; amountW: number; amountH: number; titleY: number; amountY: number; /** how far to the left the title may come: up to the lead's face */ from: number };
/** px between the plate and the edge of the page, at the least */
const EDGE = 4;

export const titlePlates = ({ words, tall }: FullPage, title: Plate, amount: Plate): TitlePlates => {
	// it grows to 1.14 times this by the last title
	const width = Math.min(words.width * 0.85, words.height * (tall ? 0.9 : 1.12), 1100);
	const titleH = (width * title.h) / title.w;
	const amountW = width * 0.78;
	const amountH = (amountW * amount.h) / amount.w;
	return { x: words.x + words.width / 2, y: words.y + words.height * (tall ? 0.5 : 0.48), width, titleH, amountW, amountH, titleY: -amountH * 0.52, amountY: titleH * 0.5, from: words.x * 0.7 };
};

/** it dips by less than it has grown since the title before: no title is ever smaller than the last one */
const slam = (u: number) => 1 + 1.8 * (u - 1) ** 3 + 0.8 * (u - 1) ** 2;
/** a plate that cannot come in as large as it should falls instead: by this much of its height for every time its size it lacks */
const DROP = 0.9;
/**
 * `since`: s since the title came in; `power`: 1 to 5, every title lands harder than the one before it; `t`: s of the whole banner.
 * `scale`, `x` and `y` are the title's, `shake` that of both plates.
 */
export const titleAt = (plates: TitlePlates, canvas: Canvas, { since, power, t }: { since: number; power: number; t: number }) => {
	const landing = 0.36 + 0.03 * power;
	const rest = 1 + 0.03 * (power - 1);
	const left = Math.max(0, 1 - since / (0.3 + 0.07 * power)) ** 2 * (plates.titleH / 322) * (4 + 5 * power);
	const shake = { x: Math.sin(since * 90) * Math.min(left, canvas.width / 2 - EDGE - (plates.width / 2) * rest), y: Math.cos(since * 73) * left };
	const cy = plates.y + plates.titleY;
	const most = Math.min(((canvas.width - plates.from) / 2 - left - EDGE) / (plates.width / 2), (Math.min(cy, canvas.height - cy) - left - EDGE) / (plates.titleH / 2));
	const wanted = 0.22 + 0.16 * power;
	const fall = Math.max(0, Math.min(wanted, most / rest - 1));
	const up = since < landing ? 1 - slam(Math.max(0, since) / landing) : 0;
	const scale = rest * (since < landing ? 1 + fall * up : 1 + 0.018 * Math.sin(t * 3.2));
	const reach = (plates.width / 2) * scale + Math.abs(shake.x) + EDGE;
	const above = cy - (plates.titleH / 2) * scale - left - EDGE;
	return {
		scale,
		shake,
		x: Math.max(plates.from + reach, Math.min(plates.x, canvas.width - reach)) - plates.x,
		y: -Math.max(0, Math.min(above, (wanted - fall) * DROP * plates.titleH * up)),
	};
};
