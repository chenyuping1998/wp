/**
 * The chord the music stands on (2027-01-02). Every note the board plays (a reel, a caught poster, a cell of a win line)
 * used to be E minor whatever the guitar was holding; now it takes the nearest note of the bar it is heard in, so a run up
 * to a beat ends on the harmony instead of beside it.
 *
 * One chord a bar, 32 bars a loop: the same lists as design/scarlet/build_west_audio.py (BASE, S_CHORDS, D_CHORDS),
 * compared by design/check_harmony.mjs.
 */
export type Tune = 'base' | 'fs_scarlett' | 'fs_delilah';
/** pitch classes, C = 0 */
export const CHORDS: Record<string, readonly number[]> = {
	Em: [4, 7, 11], G: [7, 11, 2], C: [0, 4, 7], D: [2, 6, 9], Am: [9, 0, 4], B: [11, 3, 6, 9], F: [5, 9, 0],
};
export const BARS: Record<Tune, readonly string[]> = {
	base: 'Em C G D Am Em B B  G D Am Em C G Am B  Em C G D Am Em B Em  C G Am Em F C B B'.split(/\s+/),
	fs_scarlett: 'Em D C B Em D C B  G D Am Em C G B B  Am Em B Em Am C B B  Em D C B Em C B Em'.split(/\s+/),
	fs_delilah: 'Em F Em F C G Am B  Em F Em F Am Em B Em  Am Em C G Am F B B  Em F G F Am Em B Em'.split(/\s+/),
};
const E_MINOR = CHORDS.Em;
/** the notes that fit at `beats` into the loop; E minor without music */
export const chordAt = (tune: Tune | null, beats: number | null): readonly number[] => {
	if (!tune || beats === null) return E_MINOR;
	const bar = Math.floor(beats / 4 + 1e-3);
	return CHORDS[BARS[tune][((bar % 32) + 32) % 32]] ?? E_MINOR;
};
const has = (chord: readonly number[], midi: number) => chord.includes(((midi % 12) + 12) % 12);
/** semitones from `midi` to the nearest note of the chord (never more than 2; the lower one when both are as near) */
export const toChord = (midi: number, chord: readonly number[]) => {
	for (const d of [0, -1, 1, -2, 2]) if (has(chord, midi + d)) return d;
	return 0;
};
/** semitones from `midi` to the n-th note of a climb through the chord that starts at the nearest one to `midi` */
export const climb = (midi: number, n: number, chord: readonly number[]) => {
	let d = toChord(midi, chord);
	for (let left = Math.max(0, n); left > 0 && d < 24;) { d++; if (has(chord, midi + d)) left--; }
	return d;
};
