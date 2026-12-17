import { createSound } from 'utils-sound';

export type MusicName =
	| 'bgm_main'
	| 'bgm_freespin'
	| 'bgm_winlevel_big'
	| 'bgm_winlevel_epic'
	| 'bgm_winlevel_max'
	| 'bgm_winlevel_mega'
	| 'bgm_winlevel_superwin';

export type SoundEffectName =
	| 'jng_intro_fs'
	| 'sfx_light_land'
	| 'sfx_light_sweep_1'
	| 'sfx_light_sweep_2'
	| 'sfx_light_sweep_3'
	| 'sfx_light_sweep_4'
	| 'sfx_light_double'
	| 'sfx_lights_carry'
	| 'jng_tier_lockdown'
	| 'jng_tier_riot'
	| 'jng_tier_breakout'
	| 'sfx_anticipation'
	| 'sfx_anticipation_start'
	| 'sfx_bigwin_coinloop'
	| 'sfx_btn_general'
	| 'sfx_btn_spin'
	| 'sfx_fs_respins'
	| 'sfx_multiplier_combine_a'
	| 'sfx_multiplier_combine_b'
	| 'sfx_multiplier_explosion_a'
	| 'sfx_multiplier_explosion_b'
	| 'sfx_multiplier_explosion_c'
	| 'sfx_multiplier_landing'
	| 'sfx_multiplier_reset'
	| 'sfx_multiplier_up'
	| 'sfx_multiplier_update'
	| 'sfx_multiplier_win'
	// One stop click for all five reels, and a raised one for a reel that is
	// TEASING. The five-rung pitch ladder this replaces (0.94 → 1.14, a step per
	// reel) made every ordinary losing spin sound like it was building to
	// something, so the rise meant nothing by the time a real tease arrived —
	// and an ear cannot reliably hear a 5% step anyway. Flat by default, and the
	// pitch jump reserved for the one moment it is supposed to signal.
	| 'sfx_reel_stop'
	| 'sfx_reel_stop_tease'
	| 'sfx_royals_landing'
	| 'sfx_scatter_reveal'
	| 'sfx_scatter_stop_1'
	| 'sfx_scatter_stop_2'
	| 'sfx_scatter_stop_3'
	| 'sfx_scatter_stop_4'
	| 'sfx_scatter_stop_5'
	| 'sfx_scatter_win'
	| 'sfx_scatter_win_v2'
	| 'sfx_superfreespin'
	| 'sfx_symbols_landing'
	| 'sfx_wild_explode'
	// the conversion (2026-11-23): the swarm leaving the prop, landing, a cell gathering,
	// the colour change to gold, a person holding (WildTransfer / CastStream / CastAlchemy)
	| 'sfx_cast_release'
	| 'sfx_cast_impact'
	| 'sfx_theme_cast'
	// 11-29: the hub at the board's centre linking to each converting card (Gallery / Fjord)
	| 'sfx_theme_link'
	| 'sfx_theme_exit'
	| 'sfx_theme_banner'
	| 'sfx_theme_big'
	| 'sfx_convert_charge'
	| 'sfx_convert_gold'
	| 'sfx_convert_seal'
	// a new WILD settling with weight (boardKick, 11-27): the merged-block stop, lower
	| 'sfx_wild_land'
	// the conversion's cover landing in rings on the sixteenth grid (11-27, WildTransfer)
	| 'sfx_cover_ring_1'
	| 'sfx_cover_ring_2'
	| 'sfx_cover_ring_3'
	| 'sfx_cover_ring_4'
	| 'sfx_shield_off'
	| 'sfx_shield_slide'
	// a note per paying line, one step up D Dorian each line (2026-11-24, WinLines)
	| 'sfx_line_note_1'
	| 'sfx_line_note_2'
	| 'sfx_line_note_3'
	| 'sfx_line_note_4'
	| 'sfx_line_note_5'
	// a line value landing in the WIN meter (WinFlyLayer)
	| 'sfx_meter_land'
	| 'sfx_winlevel_end'
	| 'sfx_winlevel_big'
	| 'sfx_winlevel_superwin'
	| 'sfx_winlevel_mega'
	| 'sfx_winlevel_epic'
	| 'sfx_winlevel_max'
	| 'sfx_winlevel_nice'
	| 'sfx_winlevel_small'
	| 'sfx_winlevel_standard'
	| 'sfx_winlevel_substantial'
	| 'sfx_youwon_panel'
	| 'tumble_win_1'
	| 'tumble_win_2'
	| 'tumble_win_3'
	| 'tumble_win_4';

export type SoundName = MusicName | SoundEffectName;

const sound = createSound<SoundName>();

export { sound };
