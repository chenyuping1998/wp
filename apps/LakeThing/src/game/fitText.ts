import { CanvasTextMetrics, TextStyle } from 'pixi.js';

import { GAME_FONT, GAME_FONT_WEIGHT } from './fonts';

const LINE = 1.14;
/** Japanese and Chinese are written without spaces: a line may end after any of their characters ... */
const NO_SPACES = /[\u3040-\u30ff\u4e00-\u9fff]/;
/** ... but none of these begins one */
const NEVER_FIRST = /[、。，・：！？」』）ーっゃゅょッャュョ]/;
/** ... and a word or a figure among them is not cut in two */
const OF_A_WORD = /[\p{Script=Latin}\d.,×]/u;
const STOPS = /[、。，・：！？」』）]/;
/** words of this game that the browser's dictionary does not have, and cuts in two */
const OURS = /門板|立好/g;
const KANA = /[\u3041-\u3093]/;
const HAN = /[\u4e00-\u9fff]/;
/** Japanese ends its lines where a phrase does: after the kana that close it, before the kanji, katakana or figure of the next */
const PARTICLE = /^(?:が|は|を|に|で|と|も|へ|の|から|まで|より)$/;
const NEW_PHRASE = /[\u30a1-\u30fa\u4e00-\u9fff\p{Script=Latin}\d]/u;

const styleOf = (size: number) => ({ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: size, lineHeight: size * LINE, align: 'center' }) as const;

/** what no line cuts, its width in sizes of its letters, and what it costs to begin a line with it: 0 between words or phrases, 1 in the middle of one */
type Piece = { text: string; ems: number; cost: number };
const piecesOf = (text: string): { pieces: Piece[]; space: number } => {
	const style = new TextStyle({ ...styleOf(100) });
	const ems = (words: string) => CanvasTextMetrics.measureText(words, style, undefined, false).width / 100;
	if (!NO_SPACES.test(text)) return { pieces: text.split(' ').map((word) => ({ text: word, ems: ems(word), cost: 0 })), space: ems('a a') - ems('aa') };
	/** where a word begins, and the word before it */
	const words = new Map<number, string>();
	let last = '';
	if ('Segmenter' in Intl)
		for (const { index, segment } of new Intl.Segmenter(undefined, { granularity: 'word' }).segment(text)) {
			if (!PARTICLE.test(segment)) words.set(index, last);
			last = segment;
		}
	for (const { index, 0: word } of text.matchAll(OURS)) for (let i = 1; i < word.length; i++) words.delete(index + i);
	const japanese = KANA.test(text);
	const pieces: { text: string; cost: number }[] = [];
	for (let i = 0; i < text.length; i++) {
		const [before, char] = [text[i - 1] ?? '', text[i]];
		if (i && (NEVER_FIRST.test(char) || (OF_A_WORD.test(before) && OF_A_WORD.test(char)))) {
			pieces[pieces.length - 1].text += char;
			continue;
		}
		const phrase = japanese ? (KANA.test(before) && !/[おご]/.test(before) && NEW_PHRASE.test(char)) || PARTICLE.test(words.get(i) ?? '') : words.has(i);
		// two Japanese words with nothing between them (一度立ったら) are parted where no phrase ends in time: sooner than a word is cut
		const pair = japanese && HAN.test(before) && HAN.test(char) && words.has(i);
		// at a comma sooner than between two Chinese words
		const cost = !i || STOPS.test(before) ? 0 : !phrase ? (pair ? 0.5 : 1) : japanese ? 0 : 0.1;
		pieces.push({ text: char, cost });
	}
	return { pieces: pieces.map((piece) => ({ ...piece, ems: ems(piece.text) })), space: 0 };
};

/** The lines a text takes in a box so many letters wide: ended between words, as few and as even as they come, so that no word stands alone under the others. */
const linesIn = ({ pieces, space }: ReturnType<typeof piecesOf>, width: number, most: number) => {
	type Way = { cost: number; cuts: number[] };
	// best[n][i]: the first i pieces on n lines
	let best: (Way | null)[] = pieces.map(() => null);
	best = [{ cost: 0, cuts: [] }, ...best];
	let found = null as Way | null;
	for (let n = 1; n <= most; n++) {
		const next: (Way | null)[] = [null, ...pieces.map(() => null)];
		for (let end = 1; end <= pieces.length; end++) {
			let long = 0;
			for (let from = end - 1; from >= 0; from--) {
				long += pieces[from].ems + (from < end - 1 ? space : 0);
				if (long > width) break;
				const way = best[from];
				if (!way) continue;
				const cost = way.cost + (from ? pieces[from].cost * 4 : 0) + (1 - long / width) ** 2;
				const other = next[end];
				if (!other || cost < other.cost) next[end] = { cost, cuts: [...way.cuts, from] };
			}
		}
		const whole = next[pieces.length];
		if (whole && (!found || whole.cost + n * 0.4 < found.cost)) found = { cost: whole.cost + n * 0.4, cuts: whole.cuts };
		best = next;
	}
	return found;
};

/** how wide a line of figures is that is set glyph by glyph (game/inkFigures.ts), in sizes of its letters */
export const emsOf = (text: string) => {
	const style = new TextStyle({ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: 100 });
	return [...text].reduce((sum, glyph) => sum + CanvasTextMetrics.measureText(glyph, style).width, 0) / 100;
};

/** A few lines of running text for a box: its lines, and the style with the largest letters, up to `size`, with which they stay inside it. */
export const fitLines = (marked: string, { width, height, size }: { width: number; height: number; size: number }) => {
	// Arabic comes wrapped in the marks that say which way it runs (i18nText.ts canvasLine): every line gets its own pair
	const [, open, text, close] = marked.match(/^([\u2067]?)([^]*?)([\u2069]?)$/)!;
	const words = piecesOf(text);
	const at = (px: number) => {
		const lines = linesIn(words, (width / px) * 0.995, Math.floor(height / (px * LINE) + 0.001));
		if (!lines) return null;
		const { pieces } = words;
		const joint = NO_SPACES.test(text) ? '' : ' ';
		return { text: lines.cuts.map((from, n) => `${open}${pieces.slice(from, lines.cuts[n + 1]).map((piece) => piece.text).join(joint)}${close}`).join('\n'), style: styleOf(px), whole: lines.cuts.every((from) => pieces[from].cost < 1) };
	};
	let first: ReturnType<typeof at> = null;
	for (let px = size; px >= size * 0.5; px *= 0.975) {
		const found = at(px);
		if (!found) continue;
		if (found.whole) return found;
		// a word cut in two at this size: a little smaller it may not have to be
		first ??= found;
		if (px < first.style.fontSize * 0.88) break;
	}
	return first ?? { text: marked, style: { ...styleOf(size * 0.5), wordWrap: true, wordWrapWidth: width }, whole: false };
};
