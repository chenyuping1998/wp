import swan from './swanAssets';
import { barKitAssets } from './barKit';
import { CAST_RIGS } from './castRigs';

/**
 * Every texture, by key (the sounds are not here: game/audioEngine.ts fetches them). The game's art is the generated list in swanAssets.ts (design/slots/slots.py
 * holds the slots, `python3 design/slots/build_slots.py registry` writes it); the bet bar's parts are in barKit.ts next to
 * their measurements.
 */
export default {
	...swan,
	...barKitAssets,
	// the cast: each rig's atlas
	...(CAST_RIGS.auctioneer ? { castMg: { type: 'sprites', src: CAST_RIGS.auctioneer.atlas, preload: true } as const } : {}),
	...(CAST_RIGS.swan ? { castFg: { type: 'sprites', src: CAST_RIGS.swan.atlas, preload: true } as const } : {}),
} as const;

/** every painting's key: a misspelt one is a type error */
export type SwanAssetKey = keyof typeof swan;
