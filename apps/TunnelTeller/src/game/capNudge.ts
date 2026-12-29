/**
 * How far a popup button's caption is moved DOWN (negative: up) so its ink sits on the painted plate's centre, by the
 * script the caption is written in (12-08, ported from Starboard Sweetheart's 12-07 self-check fix; Tunnel's own
 * numbers). The button pads that much more on top and that much less below, so its height never changes:
 *   padding: calc(P + var(--tt-cap-nudge, 0em)) X calc(P - var(--tt-cap-nudge, 0em))
 *
 * Measured with ui_center_audit.js and a with/without-caption screenshot diff at 1440x900 and 425x812 on the buy
 * cards (Archivo 800 16px), CONFIRM (Archivo 400 17px) and the replay card's start (Archivo 700 16.8 / 12.6 px):
 * Latin (Archivo), CJK and Arabic sat within 0.7 px; Cyrillic (the bundled OswaldCyr) 1.4-2.5 px LOW on all three;
 * Hangul 0.9-2.1 px HIGH on all three; Devanagari 1.3-1.5 px HIGH on the heavy (800) buy caption and 0.4-1.1 px LOW
 * on the regular (400) CONFIRM (the 700 replay start sat within 1 px, so it gets neither).
 * In em so the replay caption, which shrinks on a phone, keeps the same share. Decided by the caption itself, not
 * the page language. Hangul and Devanagari come from the system's fallback face (measured on macOS / iOS fonts);
 * the Cyrillic face ships with the game, so that one holds on every device.
 */
export function capNudge(text: string, opts: { heavy?: boolean; regular?: boolean } = {}): string {
	if (/[Ѐ-ԯ]/.test(text)) return '-0.125em';
	if (/[가-힯ᄀ-ᇿ㄰-㆏]/.test(text)) return '0.09em';
	if (opts.heavy && /[ऀ-ॿ]/.test(text)) return '0.09em';
	if (opts.regular && /[ऀ-ॿ]/.test(text)) return '-0.03em';
	return '0em';
}
