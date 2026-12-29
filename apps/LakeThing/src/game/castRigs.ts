/**
 * The figures that move: which rig file, which pictures, how it stands. Written by design/build_game_cast.py from the
 * delivered rigs; one that is not there yet is a plain stand-in (components/Figure.svelte).
 *
 * `box`: in units of its rig, [left, top, right, bottom] round the middle between its feet. `height`: the man of the house in those units,
 * for both of them: a page says how high he is on it.
 */
export type CastId = 'host' | 'neighbour';
export type CastRigFiles = { rig: string; atlas: string; prefix: string; box: readonly [number, number, number, number]; height: number };
export const CAST_RIGS: Partial<Record<CastId, CastRigFiles>> = {
	host: {
		rig: new URL('../../assets/castSpine43/host/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/host/cast_atlas.json', import.meta.url).href,
		prefix: 'castHost_',
		box: [-241.5, -1500, 250.5, 0],
		height: 1500,
	},
	neighbour: {
		rig: new URL('../../assets/castSpine43/neighbour/cast.json', import.meta.url).href,
		atlas: new URL('../../assets/castSpine43/neighbour/cast_atlas.json', import.meta.url).href,
		prefix: 'castNeighbour_',
		box: [-358, -1229, 357, -2],
		height: 1500,
	},
};
