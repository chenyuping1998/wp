import lake from './lakeAssets';
import { barKitAssets } from './barKit';
import { CAST_RIGS } from './castRigs';

/**
 * Every texture, by key (the sounds are not here: game/audioEngine.ts fetches them). The game's art is the generated list
 * in lakeAssets.ts (design/slots/slots.py holds the slots, `python3 design/slots/build_slots.py registry` writes it); the
 * bet bar's parts are in barKit.ts next to their measurements.
 */
// They are drawn at anything between their full size and a tenth of it: with mipmaps, or thin ink would crawl on a phone. The
// loader hands `data` on to the picture of the atlas, and takes an object as well as an address.
const MIPMAPS = { autoGenerateMipmaps: true };
const rigAtlases = Object.fromEntries(
	Object.entries(CAST_RIGS as Record<string, { atlas: string }>).map(([id, { atlas }]) => [
		`rig_${id}`,
		{ type: 'sprites' as const, src: { src: atlas, data: { textureOptions: MIPMAPS } } as unknown as string, preload: true },
	]),
);
// The cabinet as well: a reel is 400 px wide on its pictures and 49 to 122 on the page, and its doors hang askew
const cabinet = Object.fromEntries(
	Object.entries(lake)
		.filter(([key]) => key.startsWith('lkLake_'))
		.map(([key, asset]) => [key, { ...asset, src: { src: asset.src, data: MIPMAPS } as unknown as string }]),
);

export default {
	...lake,
	...cabinet,
	...barKitAssets,
	// the cast: each rig's atlas
	...rigAtlases,
} as const;

/** every painting's key: a misspelt one is a type error */
export type LakeAssetKey = keyof typeof lake;
