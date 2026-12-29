/**
 * How wide words are before anything is drawn, in letter sizes: the layout has to know it (game/pageLayout.ts), and a Chinese character is
 * one and a half times as wide as a Latin capital, an Arabic letter half as wide.
 *
 * Josefin Sans 700 is in the game, so its capitals are measured one by one. Every other script comes from the machine the game runs on:
 * those are the widths of a whole kind of letter, a little on the wide side (design/qa_tools/wall_lines.mjs holds them against the
 * browser). No value imports: plain node loads this file.
 */
const LATIN: Record<string, number> = {
	A: 0.7, B: 0.65, C: 0.7, D: 0.77, E: 0.67, F: 0.6, G: 0.76, H: 0.81, I: 0.34, J: 0.4, K: 0.7, L: 0.64, M: 0.95, N: 0.85, O: 0.85, P: 0.64, Q: 0.89, R: 0.69, S: 0.58, T: 0.59, U: 0.76, V: 0.74, W: 1.02, X: 0.72, Y: 0.72, Z: 0.72,
	0: 0.63, 1: 0.34, 2: 0.58, 3: 0.53, 4: 0.55, 5: 0.52, 6: 0.56, 7: 0.5, 8: 0.53, 9: 0.55, '×': 0.52,
	Đ: 0.8, Ł: 0.66, ' ': 0.33, '.': 0.17, ',': 0.2, '’': 0.2, "'": 0.2, '-': 0.31,
};
/** the wide ones first */
const CYRILLIC: readonly [RegExp, number][] = [[/[ЩЮ]/, 1.12], [/[ЖМФШ]/, 1], [/[ДИЙНОЦЫ]/, 0.84], [/./, 0.73]];
/** a vowel sign that has a place of its own in the line, and the letters they belong to */
const DEVANAGARI = { letter: 0.68, sign: 0.28 };

/** the letter without what stands over or under it: an accent takes no room of its own */
const bare = (glyph: string) => glyph.normalize('NFD').charAt(0);
/** `tracked`: the px between two letters, which scripts that are joined or square do without (game/i18nText.ts trackingFor) */
const advanceOf = (glyph: string): { wide: number; tracked: boolean } => {
	if (/[\p{Mn}\p{Me}\p{Cf}]/u.test(glyph)) return { wide: 0, tracked: false };
	if (/\p{Script=Devanagari}/u.test(glyph)) return { wide: /\p{Mc}/u.test(glyph) ? DEVANAGARI.sign : DEVANAGARI.letter, tracked: false };
	if (/\p{Script=Arabic}/u.test(glyph)) return { wide: 0.42, tracked: false };
	if (/\p{Script=Hangul}/u.test(glyph)) return { wide: 0.88, tracked: false };
	if (/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\u3000-\u303f\u30fb\u30fc\uff00-\uffef]/u.test(glyph)) return { wide: 1, tracked: false };
	if (/\p{Script=Cyrillic}/u.test(glyph)) return { wide: CYRILLIC.find(([which]) => which.test(bare(glyph).toUpperCase()))![1], tracked: true };
	return { wide: LATIN[glyph] ?? LATIN[bare(glyph)] ?? 0.7, tracked: true };
};
/** px one row of words is wide in letters of `size`, without the edge round them */
export const wordsWidth = (row: string, size: number) =>
	[...row].reduce((sum, glyph) => {
		const { wide, tracked } = advanceOf(glyph);
		return sum + wide * size + (tracked ? 1 : 0);
	}, 0);
