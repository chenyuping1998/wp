import marg from './margAssets';
import { barKitAssets } from './barKit';
import { CAST_RIGS } from './castRigs';

/**
 * Every texture, by key (the sounds are not here: game/audioEngine.ts fetches them). The game's art is the generated list
 * in margAssets.ts (design/slots/slots.py holds the slots, `python3 design/slots/build_slots.py registry` writes it); the
 * bet bar's parts are in barKit.ts next to their measurements.
 */
// Pictures that are drawn far smaller than they are, at the board's side: with mipmaps, or their ink breaks up.
const SMALL = Object.fromEntries(
	Object.entries(marg)
		.filter(([key]) => /^ma(Fear_|HpBadge$|HpFrame|HpPip|HpLow$)/.test(key))
		.map(([key, asset]) => [key, { ...asset, src: { src: asset.src, data: { autoGenerateMipmaps: true } } as unknown as string }]),
);
// They are drawn at anything between their full size and a tenth of it: with mipmaps, or thin ink would crawl on a phone. The
// loader hands `data` on to the picture of the atlas, and takes an object as well as an address.
const rigAtlases = Object.fromEntries(
	Object.entries(CAST_RIGS).map(([id, { atlas }]) => [
		`rig_${id}`,
		{ type: 'sprites' as const, src: { src: atlas, data: { textureOptions: { autoGenerateMipmaps: true } } } as unknown as string, preload: true },
	]),
);

export default {
	...marg,
	...SMALL,
	...barKitAssets,
	// the cast: each rig's atlas
	...rigAtlases,
} as const;

/** every painting's key: a misspelt one is a type error */
export type MargAssetKey = keyof typeof marg;
