/**
 * The opening page's own pictures (design/cels/build_zombie_intro.py) and how its canvases draw them. They are not in the
 * pixi registry: the page is HTML, it is gone after the first tap, and its pictures go with it (`dropIntroArt`).
 * Everything is drawn one canvas px to the art px; CSS scales the canvas.
 */
export const INTRO_ART = {
	horde: new URL('../../assets/sprites/zombieSiege/ui/intro/horde.json', import.meta.url).href,
	bits: new URL('../../assets/sprites/zombieSiege/ui/intro/bits.json', import.meta.url).href,
	card: new URL('../../assets/sprites/zombieSiege/ui/intro/card.png', import.meta.url).href,
	plank: new URL('../../assets/sprites/zombieSiege/ui/intro/plank.png', import.meta.url).href,
	tag: new URL('../../assets/sprites/zombieSiege/ui/intro/tag.png', import.meta.url).href,
	track: new URL('../../assets/sprites/zombieSiege/ui/intro/track.png', import.meta.url).href,
	go: new URL('../../assets/sprites/zombieSiege/ui/intro/go.png', import.meta.url).href,
	goLit: new URL('../../assets/sprites/zombieSiege/ui/intro/go_lit.png', import.meta.url).href,
	goDown: new URL('../../assets/sprites/zombieSiege/ui/intro/go_down.png', import.meta.url).href,
} as const;

type Cel = { x: number; y: number; w: number; h: number; ax: number; ay: number };
export type Atlas = { img: HTMLImageElement; cels: Record<string, Cel>; list: Cel[]; /** art px per picture px */ k: number };

const pictures = new Map<string, Promise<HTMLImageElement>>();
const atlases = new Map<string, Promise<Atlas>>();

export const loadPicture = (src: string) => {
	let found = pictures.get(src);
	if (!found) {
		const img = new Image();
		img.src = src;
		pictures.set(src, (found = img.decode().then(() => img)));
	}
	return found;
};
export const loadAtlas = (src: string) => {
	let found = atlases.get(src);
	if (!found) {
		found = (async () => {
			const doc = await (await fetch(src)).json();
			const img = await loadPicture(new URL(doc.meta.image, new URL(src, location.href)).href);
			type Entry = { frame: { x: number; y: number; w: number; h: number }; anchor?: { x: number; y: number } };
			const cels: Record<string, Cel> = {};
			for (const [name, { frame, anchor }] of Object.entries(doc.frames as Record<string, Entry>))
				cels[name] = { ...frame, ax: (anchor?.x ?? 0.5) * frame.w, ay: (anchor?.y ?? 0.5) * frame.h };
			return { img, cels, list: Object.values(cels), k: 1 / (doc.meta.artFactor ?? 1) };
		})();
		atlases.set(src, found);
	}
	return found;
};
export const dropIntroArt = () => {
	pictures.clear();
	atlases.clear();
};

/** draws a cel with its anchor on (x, y); `sx` < 0 mirrors it, |sx| < 1 turns it about its upright */
export const blit = (ctx: CanvasRenderingContext2D, atlas: Atlas | undefined, which: string | number, x: number, y: number, sx = 1, sy = 1) => {
	const cel = typeof which === 'number' ? atlas?.list[which] : atlas?.cels[which];
	if (!atlas || !cel) return;
	const [w, h] = [Math.max(1, Math.round(cel.w * atlas.k * Math.abs(sx))), Math.max(1, Math.round(cel.h * atlas.k * sy))];
	const [ax, ay] = [Math.round(cel.ax * atlas.k * Math.abs(sx)), Math.round(cel.ay * atlas.k * sy)];
	const [px, py] = [Math.round(x), Math.round(y)];
	if (sx < 0) {
		ctx.save();
		ctx.translate(px, 0);
		ctx.scale(-1, 1);
		ctx.drawImage(atlas.img, cel.x, cel.y, cel.w, cel.h, -ax, py - ay, w, h);
		ctx.restore();
	} else ctx.drawImage(atlas.img, cel.x, cel.y, cel.w, cel.h, px - ax, py - ay, w, h);
};

/** the page's pictures move on one clock, ms since it opened */
export const introClock = { start: 0 };
export const reducedMotion = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
