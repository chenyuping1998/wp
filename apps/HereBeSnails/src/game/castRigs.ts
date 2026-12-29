// Written by design/build_game_cast.py: the figures whose rigs are in static/assets/castSpine43. All measures are in the
// rig's own units round the floor between its feet: [left, top, right, bottom], y down.
type Box = readonly [number, number, number, number];
export type CastFiles = {
	prefix: string;
	rig: string;
	atlas: string;
	/** the figure as it stands */
	box: Box;
	/** all it ever touches, in any clip but the one it comes in with, in any look, in any change from one clip to another;
	 *  a crown that is thrown off is not in it */
	reach: Box;
	/** a lead: the same by sort of clip, each with its own limit in the margin (marginLayout.ts leadIn, design/cast_rig.mjs SORTS) */
	still?: Box;
	often?: Box;
	rare?: Box;
	/** a beast: while it only breathes, in any look */
	idle?: Box;
	/** as it lies there, beaten */
	down?: Box;
	/** what a wounded beast wears: drawing -> another one of the same slot, or none (game/beastActs.ts) */
	looks?: Partial<Record<string, Record<string, string | null>>>;
};
export type CastId = 'knight' | 'scribe' | 'dragon' | 'hare' | 'cat' | 'snail' | 'lion' | 'owl';

export const CAST_RIGS: Record<CastId, CastFiles> = {
	knight: {
		prefix: 'castKnight_',
		rig: new URL('../../assets/castSpine43/knight/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/knight/cast_atlas.json', import.meta.url).href,
		box: [-428, -1489, 410, 4],
		reach: [-609.8, -1706.4, 565.8, 11.1],
		still: [-485.1, -1522.2, 553.4, 5],
		often: [-562.3, -1534.9, 565.8, 11.1],
		rare: [-609.8, -1706.4, 559.7, 10.4],
	},
	scribe: {
		prefix: 'castScribe_',
		rig: new URL('../../assets/castSpine43/scribe/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/scribe/cast_atlas.json', import.meta.url).href,
		box: [-391, -1487, 472, 15],
		reach: [-594.5, -1924.9, 600.4, 16.1],
		still: [-529.7, -1712.4, 565.3, 16],
		often: [-542.7, -1846.7, 600.4, 16.1],
		rare: [-594.5, -1924.9, 587.8, 16],
	},
	dragon: {
		prefix: 'castDragon_',
		rig: new URL('../../assets/castSpine43/dragon/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/dragon/cast_atlas.json', import.meta.url).href,
		box: [-454, -963, 414, 6],
		reach: [-521.2, -1039.5, 532.9, 12.1],
		idle: [-481.1, -988.2, 414, 6],
		down: [-463, -811.8, 432, 10],
		looks: {"whole": {}, "cracked": {"tail_band_none": "tail_band", "ko_band_none": "ko_band"}, "worn": {"tail_band_none": "tail_band", "wing": "wing_torn", "ko_body": "ko_body_worn", "ko_band_none": "ko_band", "head_idle": "head_worn", "head_blink": "head_worn_blink", "head_hit": "head_worn_hit", "head_taunt": "head_worn_taunt", "head_brace": "head_worn_brace", "head_dizzy": "head_worn_dizzy"}},
	},
	hare: {
		prefix: 'castHare_',
		rig: new URL('../../assets/castSpine43/hare/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/hare/cast_atlas.json', import.meta.url).href,
		box: [-368, -970, 329, 0],
		reach: [-477.4, -1083.9, 449.7, 9.7],
		idle: [-379.6, -1023.1, 351.1, 9.1],
		down: [-406, -616.8, 381, 8.7],
		looks: {"whole": {}, "cracked": {"shield": "shield_crack1", "ear_band_none": "ear_band", "ko_shield": "ko_shield_crack1", "ko_band_none": "ko_band"}, "worn": {"shield": "shield_crack2", "ear_band_none": null, "ko_shield": "ko_shield_crack2", "ko_band_none": "ko_band", "ko_tape_none": "ko_tape", "ear_near_ink1": "ear_near_fold_ink1", "ear_near1": "ear_near_fold1", "ear_near_ink2": null, "ear_near2": null, "ear_near_ink3": null, "ear_near3": null, "ear_near_ink4": null, "ear_near4": null, "head_idle": "head_worn", "head_blink": "head_worn_blink", "head_hit": "head_worn_hit", "head_taunt": "head_worn_taunt", "head_brace": "head_worn_brace", "head_dizzy": "head_worn_dizzy"}},
	},
	cat: {
		prefix: 'castCat_',
		rig: new URL('../../assets/castSpine43/cat/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/cat/cast_atlas.json', import.meta.url).href,
		box: [-427, -918, 456, 2],
		reach: [-581.8, -1071.5, 604.2, 11.7],
		idle: [-463.7, -940, 511.2, 2],
		down: [-442.6, -872.4, 473, 6],
		looks: {"whole": {}, "cracked": {"tail4": "tail4_band", "ko_band_none": "ko_band"}, "worn": {"tail4": "tail4_band", "ko_band_none": "ko_band", "ko_tape_none": "ko_tape", "ear_near": "ear_near_bit", "head_idle": "head_worn", "head_blink": "head_worn_blink", "head_hit": "head_worn_hit", "head_taunt": "head_worn_taunt", "head_brace": "head_worn_brace", "head_dizzy": "head_worn_dizzy"}},
	},
	snail: {
		prefix: 'castSnail_',
		rig: new URL('../../assets/castSpine43/snail/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/snail/cast_atlas.json', import.meta.url).href,
		box: [-523, -768, 464, 3],
		reach: [-686.2, -945.6, 640.2, 24],
		idle: [-652.3, -785.6, 464.8, 3],
		down: [-597, -873.6, 463.1, 2],
		looks: {"whole": {}, "cracked": {"shell": "shell_crack1"}, "worn": {"shell": "shell_crack2", "shell_crack1": "shell_crack2", "ko_hurt_none": "ko_hurt", "head_idle": "head_worn", "head_blink": "head_worn_blink", "horn_far_ball": "horn_far_worn", "horn_far_shut": "horn_far_worn", "horn_far_dizzy": "horn_far_worn", "horn_near_ball": "horn_near_worn", "pupil_far": null, "pupil_far_small": null, "pupil_near": null, "pupil_near_small": null, "head_hit": "head_worn_hit", "head_taunt": "head_worn_taunt", "head_brace": "head_worn_brace", "head_dizzy": "head_worn_dizzy"}},
	},
	lion: {
		prefix: 'castLion_',
		rig: new URL('../../assets/castSpine43/lion/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/lion/cast_atlas.json', import.meta.url).href,
		box: [-445, -960, 450, 0],
		reach: [-589, -1175.1, 605.2, 3.2],
		idle: [-488.5, -981.7, 605.2, 3],
		down: [-495.7, -921.9, 556.2, 3],
		looks: {"whole": {}, "s1": {"mane": "mane1", "crown": "crown_tilt"}, "s2": {"mane": "mane2", "crown": "crown_tilt2"}, "s3": {"mane": "mane3", "crown": null, "face_idle": "face_worn", "face_blink": "face_worn_blink", "face_roll": "face_worn", "face_hit": "face_worn_hit", "face_yawn": "face_worn_yawn", "face_alarm": "face_worn_alarm", "face_dizzy": "face_worn_dizzy", "face_pout": "face_worn_pout"}},
	},
	owl: {
		prefix: 'castOwl_',
		rig: new URL('../../assets/castSpine43/owl/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/owl/cast_atlas.json', import.meta.url).href,
		box: [-368, -982, 515, 3],
		reach: [-543.2, -1232.2, 728.2, 14.7],
		idle: [-498.3, -1008.7, 563.7, 6.1],
		down: [-514.2, -967.4, 559.1, 6.1],
		looks: {"whole": {}, "s1": {"hood": "hood1", "crown": "crown_tilt"}, "s2": {"hood": "hood2", "crown": "crown_tilt2"}, "s3": {"hood": "hood3", "crown": null, "face_idle": "face_worn", "face_blink": "face_worn_blink", "face_roll": "face_worn", "face_hit": "face_worn_hit", "face_scorn": "face_worn_scorn", "face_alarm": "face_worn_alarm", "face_dizzy": "face_worn_dizzy", "face_pout": "face_worn_pout"}},
	},
};
/** the beasts by slot, and from the middle of each to the middle of the next one so that they never touch, whatever both do */
export const CAST_BEASTS = ['dragon', 'hare', 'cat', 'snail', 'lion', 'owl'] as const;
export const CAST_APART = [970, 978, 1236, 1163, 1147];
