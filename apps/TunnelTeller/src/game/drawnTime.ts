/**
 * Hand-drawn timing (12-14, Stone: 「全面消除 AI 感，要有專業動畫師手畫的水準」): drawings are exposed on twos /
 * threes, time counted in 24ths of a second; a drawing held for `n` of them is "on n" (twos = 12 a second).
 *
 * 12-16 (front v35 rejected the fourth time, now with "Performance issues" next to "Poor animations"; Stone chose
 * 「把移動改回每格都動」): only the CHOICE OF DRAWING stays on twos / threes (`beatAt` for sprite keys). Everything
 * that moves - places, sizes, turns, shakes, fades - runs every rendered frame again: `onBeat` / `drawnAt` return
 * the time unchanged, and value tables that were read one entry per drawing are interpolated between entries
 * (`drawnTable`, `drawnCycle`, `jitterAt`). Moving things that only changed place 12 times a second read as
 * dropped frames to a player who does not know it is a style.
 */
/** set to false to put motion back on the drawings (the 12-14 look, front v29-v35) */
export const SMOOTH_MOTION = true;

/** which drawing is on show at `seconds`, each held for `n` 24ths (an integer: use it to pick a drawing) */
export const beatAt = (seconds: number, n: number) => Math.floor((seconds * 24) / n + 1e-6);
/** the same count as a continuous number (drawing 3.4 = 40% of the way from drawing 3 to 4) */
export const beatPos = (seconds: number, n: number) => (SMOOTH_MOTION ? (seconds * 24) / n : beatAt(seconds, n));
/** `seconds` snapped back to the start of its drawing (held for `n` 24ths); with SMOOTH_MOTION the time itself */
export const onBeat = (seconds: number, n: number) => (SMOOTH_MOTION ? seconds : (beatAt(seconds, n) * n) / 24);
/** a fixed -1..1 value per drawing: the same drawing always gets the same offset */
export const jitter = (i: number, salt: number) => {
	const v = Math.sin(i * 127.1 + salt * 311.7) * 43758.5453;
	return (v - Math.floor(v)) * 2 - 1;
};
const smooth = (u: number) => u * u * (3 - 2 * u);
/** jitter read at a continuous drawing position: eased from one drawing's offset to the next (a shake that moves
 *  every frame instead of jumping 12 times a second) */
export const jitterAt = (pos: number, salt: number) => {
	if (!SMOOTH_MOTION) return jitter(Math.floor(pos), salt);
	const i = Math.floor(pos);
	return jitter(i, salt) + (jitter(i + 1, salt) - jitter(i, salt)) * smooth(pos - i);
};
/** a table of one value per drawing (entry k is drawing k), read at `seconds` for drawings on `n`s: past the end it
 *  is `after` (default the last entry). With SMOOTH_MOTION the value glides from entry to entry every frame. */
export const drawnTable = (table: readonly number[], seconds: number, n: number, after?: number) => {
	if (seconds < 0) return table[0];
	const end = after ?? table[table.length - 1];
	if (!SMOOTH_MOTION) return table[beatAt(seconds, n)] ?? end;
	const pos = (seconds * 24) / n;
	const i = Math.floor(pos);
	if (i >= table.length) return end;
	const next = i + 1 < table.length ? table[i + 1] : end;
	return table[i] + (next - table[i]) * (pos - i);
};
/** a looping table of one value per drawing (a held pulse, a wobble), read every frame: eased between entries */
export const drawnCycle = (table: readonly number[], seconds: number, n: number) => {
	const pos = (seconds * 24) / n;
	const len = table.length;
	const i = ((Math.floor(pos) % len) + len) % len;
	if (!SMOOTH_MOTION) return table[i];
	return table[i] + (table[(i + 1) % len] - table[i]) * smooth(pos - Math.floor(pos));
};
/** the vault coin's six flip drawings there and back; the nugget's six tumble drawings loop */
const COIN_SEQ = [1, 2, 3, 4, 5, 6, 5, 4, 3, 2];
/** the drawing of gold piece `i` at `age` seconds (on twos); every third piece is a coin */
export const goldKey = (i: number, age: number, coin = i % 3 === 2) => {
	const n = beatAt(Math.max(0, age), 2) + i * 3;
	return coin ? `ttFxCoin${COIN_SEQ[n % 10]}` : `ttFxNugget${(n % 6) + 1}`;
};
/** `now` (ms) snapped back to the drawing on show, counted from `from` (ms): what a beat that began at `from`
 *  should be drawn at when it is exposed on `n`s. Before `from` it is `now` itself. With SMOOTH_MOTION: `now`. */
export const drawnAt = (now: number, from: number, n = 2) =>
	SMOOTH_MOTION || now <= from ? now : from + onBeat((now - from) / 1000, n) * 1000;

/** the burst of rays as four drawings of the same burst, traced again by hand (12-14): drawing `n` of its boil */
const BURST_KEYS = ['ttBurst', 'ttBurst2', 'ttBurst3', 'ttBurst4'] as const;
export const burstKey = (n: number) => BURST_KEYS[((Math.floor(n) % 4) + 4) % 4];
