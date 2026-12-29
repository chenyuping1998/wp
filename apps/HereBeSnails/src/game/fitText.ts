import { CanvasTextMetrics, TextStyle } from 'pixi.js';

import { GAME_FONT, GAME_FONT_WEIGHT } from './fonts';

const LINE = 1.14;
/** Japanese and Chinese are written without spaces: a line may end after any of their characters ... */
const NO_SPACES = /[\u3040-\u30ff\u4e00-\u9fff]/;
/** ... but none of these begins one */
const NEVER_FIRST = /[、。，・：！？」』）ーっゃゅょッャュョ]/;
CanvasTextMetrics.canBreakChars = (_char, next, _token, _index, breakWords) => breakWords && !NEVER_FIRST.test(next);

const styleOf = (text: string, size: number, width: number) =>
	({
		fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: size, lineHeight: size * LINE,
		align: 'center', wordWrap: true, wordWrapWidth: width, breakWords: NO_SPACES.test(text),
	}) as const;

/** A few lines of running text for a box: the style with the largest letters, up to `size`, that stay inside it. */
export const fitLines = (text: string, { width, height, size }: { width: number; height: number; size: number }) => {
	for (let px = size; ; px *= 0.95) {
		const style = styleOf(text, px, width);
		const measured = CanvasTextMetrics.measureText(text, new TextStyle(style));
		if (px < size * 0.5 || (measured.height <= height && measured.maxLineWidth <= width)) return style;
	}
};
