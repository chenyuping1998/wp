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
	// 12-25: a merging block beats while it spins on (WideReels), and the last beat before it lands
	| 'sfx_merge_beat'
	// 12-25: the hits that carry the beat (design/build_beat_audio.py). windup: the swell that ends where the next hit
	// begins; ladder_hit: the new multiplier struck; plus_three: 1-2-3 and the light on the rung; tier_hit: under each
	// step of the big win and the free games' trigger; count_pickup: the two notes leading into the next step;
	// count_end: the total stands
	| 'sfx_windup'
	| 'sfx_ladder_hit'
	| 'sfx_plus_three'
	| 'sfx_tier_hit'
	| 'sfx_count_pickup'
	| 'sfx_count_end'
	// the WILDs' points dropping into the ladder's meter
	| 'sfx_points_land'
	// the velvet curtains over the converting cards (2026-11-27, WildTransfer): one swish per
	// ring of curtains drawn shut, brighter as the ring spreads; swept open on a gold, parted on a hold
	| 'sfx_drape_shut_1'
	| 'sfx_drape_shut_2'
	| 'sfx_drape_shut_3'
	| 'sfx_drape_shut_4'
	| 'sfx_drape_open'
	| 'sfx_drape_part'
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
