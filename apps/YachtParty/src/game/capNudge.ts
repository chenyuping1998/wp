// How far (px) a button's word sits above its box centre, so the box can pad that much more on top
// (12-07 self-check, measured with ui_center_audit at 1440×900 and 425×812).
// Josefin Sans capitals ride ~2 px high in their line box; the Korean and Devanagari fallbacks
// ~1-1.5 px; Cyrillic, Arabic and CJK (Nunito / Noto / PingFang) sit centred. Decided by the
// word itself, not the language: the buy cards' mode tags read "FREE GAME" in Latin letters
// under ru / ar / zh too.
export function capNudge(text: string): string {
	if (/[가-힯ᄀ-ᇿ]/.test(text)) return '1px';
	if (/[ऀ-ॿ]/.test(text)) return '1.5px';
	if (/^[\p{Script=Latin}\p{N}\p{P}\p{S}\s]+$/u.test(text)) return '2px';
	return '0px';
}
