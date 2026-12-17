/**
 * 12-07: BUY BONUS is written on two lines on the buy sign (Hairpin Heat 12-07; Hypno 12-09; Tan Lines 12-17: game/barKit.ts buy.lines): split at the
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
