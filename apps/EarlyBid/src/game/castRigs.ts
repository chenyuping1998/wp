// Written by design/build_game_cast.py: the figures whose rig is in static/assets/castSpine43. null = not delivered, the
// placeholder picture stands there (components/Cast.svelte).
export type CastFiles = { prefix: string; rig: string; atlas: string };

export const CAST_RIGS: Record<'auctioneer' | 'swan', CastFiles | null> = {
	auctioneer: {
		prefix: 'castMg_',
		rig: new URL('../../assets/castSpine43/auctioneer/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/auctioneer/cast_atlas.json', import.meta.url).href,
	},
	swan: {
		prefix: 'castFg_',
		rig: new URL('../../assets/castSpine43/swan/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/swan/cast_atlas.json', import.meta.url).href,
	},
};
