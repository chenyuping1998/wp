/**
 * How Hypno Monkey's sounds share the mix when many fire at once — ported from Dragon Tide
 * (Pearl Storm, live 2026-11-18; new-games/sea-dragon/qa-1110/mixlab, Stone 11-10: the music, the
 * reel stops and the clears blur together). The policy makes room by role while a sound rings:
 *   - hero beats (win marks, paper bursts, the gaze, watch hits, scatter, feature stings) dip the
 *     music's low-mids and mids, pull the circus ambience back, and push the small ticks under them;
 *   - ticks (reel stops, drops, watch flights, clicks) dip the music's mids a little;
 * and sounds that come in bursts keep only their newest copies ringing.
 * Unlike Dragon Tide there is no standing cut on the music (idle 0 dB): the circus bed keeps the
 * loudness it was published with, only the dips are new.
 */

/** A hero beat, a voice, a tick, or a sound that does no ducking (the big win has its own). */
export type MixClass = 'hero' | 'voice' | 'tick' | 'none';

/** loops that run under a beat of their own (the readout count, the scatter tease) */
const NO_DUCK = ['sfx_mult_count', 'sfx_scatter_tease'];
/** small, frequent sounds: they give way to the hero beats */
const TICKS = ['sfx_reel_stop', 'sfx_drop', 'sfx_orb_fly', 'sfx_spin', 'sfx_button', 'sfx_buybonus_hover', 'sfx_watch_tick', 'sfx_balloon_squeak'];

export const mixClass = (cue: string): MixClass => {
	if (cue.startsWith('vo_')) return 'voice';
	if (/^sfx_bigwin_\d_loop/.test(cue) || NO_DUCK.includes(cue)) return 'none';
	if (TICKS.some((tick) => cue.startsWith(tick))) return 'tick';
	return 'hero';
};

/** How long a sound of each class holds the ducking, at most. */
export const DUCK_HOLD_S: Record<Exclude<MixClass, 'none'>, number> = { hero: 0.8, voice: 9, tick: 0.2 };
/** Time constants (setTargetAtTime) going down and coming back. */
export const DUCK_ATTACK_S = 0.015;
export const DUCK_RELEASE_S = 0.18;

export type DuckTarget = 'musicLowMid' | 'musicMid' | 'musicGain' | 'ambienceGain' | 'tickGain';
/** dB each stage sits at: `idle` when nothing rings, otherwise the deepest value of the classes ringing. */
export const DUCK_DB: Record<DuckTarget, Partial<Record<MixClass, number>> & { idle?: number; release?: number }> = {
	musicLowMid: { hero: -5, voice: -5, tick: -2 },
	musicMid: { hero: -6, voice: -4, tick: -3 },
	musicGain: { hero: -1.5, voice: -1.5 },
	ambienceGain: { hero: -8, voice: -6, tick: -3, release: 0.4 },
	tickGain: { hero: -6, voice: -4 },
};
/** Stage filters: the music's low-mid and mid bells. */
export const MUSIC_LOW_MID = { frequency: 320, q: 0.8 };
export const MUSIC_MID = { frequency: 1100, q: 0.7 };

/** Bursts: at most this many copies ring at once; the oldest gives way in 40 ms. */
export const CUE_CAP: Record<string, number> = {
	sfx_reel_stop: 3,
	sfx_drop: 2,
	sfx_orb_fly: 3,
	sfx_orb_hit_s: 2,
	sfx_orb_hit_m: 2,
	sfx_orb_hit_l: 2,
	sfx_gaze_beam: 2,
	sfx_orb_crack: 3,
	sfx_orb_crack_2: 3,
	sfx_scatter_land_1: 2,
	sfx_scatter_land_2: 2,
	sfx_scatter_land_3: 2,
	sfx_scatter_land_4: 2,
	sfx_scatter_land_5: 2,
	sfx_win_mark: 2,
};
export const CAP_FADE_S = 0.04;
