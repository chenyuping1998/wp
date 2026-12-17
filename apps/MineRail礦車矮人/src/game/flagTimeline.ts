/**
 * The chequered flag (static/assets/sprites/hairpinHeat/flag/flag_wave.*, brief 1123D §3).
 *
 * flag_timeline.json's 11-step order was looked at drawing by drawing (new-games/hairpin-heat/qa/1123d/
 * flag_sequence_strip.jpg) and in the game on a stepped clock (qa/1123d/burst/flag_duel0.jpg, one frame every
 * 2/60 s): steps 5 -> 6 -> 7 (flag_wave_05 -> 04 -> 05) flip the cloth from above the pole to under it and
 * back in one drawing each, which reads as a jump. Those two steps are dropped; flag_timeline.json was
 * brought in line with this order on 2026-11-24 (keep the two in step). Order used: 00 01 02 03 06 05 06 03 02, looping (the loop seam 02 -> 00 swings the pole
 * about as far as 01 -> 02 does and reads as the next beat of the wave).
 *
 * Every drawing shares one anchor (the glove, 0.248 / 0.825 of the 479 x 279 canvas) and every drawing is
 * cut straight at its left edge (forearm, rows >= 248) and bottom edge (pole end, columns <= 116): FlagWave
 * stands the canvas on the board housing's top rim, behind the housing, so both cuts are hidden and the
 * arm comes up from behind the frame.
 */
export const FLAG_SHEET = 'hhFlagWave';
export const FLAG_CANVAS = { w: 479, h: 279 } as const;
/** the lowest row any drawing's cut forearm reaches up to (measured: left-edge alpha starts at row 248) */
export const FLAG_CUT_ROW = 244;
export const FLAG_SEQUENCE = ['flag_wave_00', 'flag_wave_01', 'flag_wave_02', 'flag_wave_03', 'flag_wave_06', 'flag_wave_05', 'flag_wave_06', 'flag_wave_03', 'flag_wave_02'] as const;
export const FLAG_HOLDS_60FPS = [6, 4, 5, 5, 5, 5, 5, 5, 5] as const;
export const FLAG_FPS = 60;
/** rise from behind the rim / lower back behind it (s) */
export const FLAG_RISE = 0.14;
export const FLAG_LOWER = 0.2;

/** step index `t` seconds into the wave (looping) */
export const flagStepAt = (t: number) => {
	const total = FLAG_HOLDS_60FPS.reduce((a, b) => a + b, 0);
	let f = Math.floor(Math.max(0, t) * FLAG_FPS) % total;
	for (let i = 0; i < FLAG_HOLDS_60FPS.length; i++) {
		if (f < FLAG_HOLDS_60FPS[i]) return i;
		f -= FLAG_HOLDS_60FPS[i];
	}
	return 0;
};
