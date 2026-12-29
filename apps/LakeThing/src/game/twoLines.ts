/**
 * BUY BONUS is written on two lines on the buy sign (game/barKit.ts buy.lines): split at the
 * break that leaves the two lines most even ("BUY / BONUS", "BONUS / KAUFEN"). A label without a space (Japanese,
 * Chinese) breaks between words (Intl.Segmenter: ボーナス / 購入, 購買 / 獎勵); one word, or no Segmenter, stays one
 * line. Split the LOGICAL string: an Arabic label is then reordered line by line, its first word on top.
 */
export function twoLines(s: string): string[] {
	const t = s.trim();
	// candidate breaks: [end of line 1, start of line 2]
	const cuts: [number, number][] = [];
	for (let i = 0; i < t.length; i++) if (t[i] === ' ') cuts.push([i, i + 1]);
	if (!cuts.length && typeof Intl !== 'undefined' && 'Segmenter' in Intl) {
		const seg = new Intl.Segmenter(undefined, { granularity: 'word' });
		for (const { index } of seg.segment(t)) if (index > 0) cuts.push([index, index]);
	}
	let best: [number, number] | null = null;
	let cost = Infinity;
	for (const [a, b] of cuts) {
		const c = Math.max(a, t.length - b);
		if (c < cost) {
			cost = c;
			best = [a, b];
		}
	}
	return best ? [t.slice(0, best[0]).trim(), t.slice(best[1]).trim()] : [t];
}

/**
 * A heading in HTML ends its lines between words in every language: with `word-break: keep-all` Korean and Chinese do so by themselves, and
 * Japanese, written without spaces, is told here where it may: after the kana that end a word, before the kanji, katakana or Latin letters of
 * the next one (部品がひとつ / 足りない？), but not after the honorific that begins it. The words stay as they are; what goes in has no width.
 */
export const phrases = (text: string) => text.replace(/([\u3041-\u3093])(?=[\u30a1-\u30fa\u4e00-\u9fffA-Z])/g, (kana) => (kana === 'お' || kana === 'ご' ? kana : `${kana}\u200b`));
/** the same for a sentence, with `&:lang(ja) { word-break: keep-all }`: also before a figure. The other languages have spaces, or, Chinese, words too short to miss */
export const phrased = (text: string) => (/[\u3041-\u3093]/.test(text) ? phrases(text).replace(/([\u3041-\u3093])(?=\d)/g, '$1\u200b') : text);
