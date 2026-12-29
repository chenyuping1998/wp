import { BitmapFont, Cache, type DynamicBitmapFont, type TextStyleFontWeight } from 'pixi.js';

/**
 * Figures that change while they are looked at (a count, the numbers on the doors, WIN) are set from glyphs that were drawn once: a canvas
 * text is drawn anew and sent to the graphics card for every single change. One font for every way they are written; it goes away a moment
 * after the last text that uses it.
 */
type Way = { family: string; weight: TextStyleFontWeight; size: number; fill: number; edge: number | null; edgeWidth: number; resolution: number };
/** every figure is drawn beforehand; a currency's own signs are added when they are first written */
const FIGURES = '0123456789.,×$ ';
const users = new Map<string, number>();
/**
 * Pixi keeps the canvases of a font that has gone for the next one, and wipes them but leaves them scaled: on a screen of two px to one the
 * next font would be drawn twice too large and cut off (after a phone was turned WIN was empty). So the scale is undone first.
 */
const throwAway = (name: string) => {
	const font: DynamicBitmapFont | undefined = Cache.has(`${name}-bitmap`) ? Cache.get(`${name}-bitmap`) : undefined;
	for (const { canvasAndContext } of font?.pages ?? []) canvasAndContext?.context.resetTransform();
	BitmapFont.uninstall(name);
};
export const figureFont = ({ family, weight, size, fill, edge, edgeWidth, resolution }: Way) => {
	const name = `figures ${family} ${weight} ${size} ${fill} ${edge} ${edgeWidth} ${resolution}`.replaceAll('"', '');
	if (!users.has(name)) {
		users.set(name, 0);
		BitmapFont.install({
			name,
			chars: [...FIGURES],
			resolution,
			padding: Math.ceil(edgeWidth) + 2,
			style: { fontFamily: family, fontWeight: weight, fontSize: size, fill, ...(edge === null ? {} : { stroke: { color: edge, width: edgeWidth, join: 'round' as const } }) },
		});
	}
	return name;
};
/** for an effect: this font is in use until what it gives back is called */
export const holdFont = (name: string) => {
	users.set(name, (users.get(name) ?? 0) + 1);
	return () => {
		users.set(name, (users.get(name) ?? 1) - 1);
		setTimeout(() => {
			if (users.get(name) !== 0) return;
			users.delete(name);
			throwAway(name);
		}, 2000);
	};
};
