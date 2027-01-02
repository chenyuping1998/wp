// Written by design/build_sfx_attack.py from the sound files. Do not edit.
import type { SfxName } from '../components/Sound.svelte';

/** ms from the start of a cue to its hit */
export const SFX_ATTACK_MS: Partial<Record<SfxName, number>> = {
	act_salute: 20,
	act_spin: 26,
	board_number: 5,
	flare_1: 13,
	flare_2: 13,
	flare_3: 13,
	flare_4: 14,
	flare_5: 15,
	glass_slide: 26,
	mock: 10,
	wild_up: 70,
	win_mega: 10,
	zombie_hit: 94,
	zombie_moan: 122,
	zombie_moan_clerk: 57,
	zombie_moan_jogger: 70,
};
