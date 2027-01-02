/**
 * The props drawn through a deforming mesh: the big-win plaque, the free-game sign and the free-spin counter's plate. (The symbols are Spine rigs: assets/spines/bloomWins.)
 */
import { settled, type MeshWinSpec } from './meshRig';
import { bannerSpec } from './banner';
import { SIGN } from './fsSign';
import { COUNTER } from './fsCounter';

export type { MeshWinSpec } from './meshRig';
export { bannerSpec, SIGN, COUNTER };

/** Every mesh in the game, for design/check_mesh_wins.mjs. */
export const MESH_ALL: Record<string, MeshWinSpec> = {
	banner: settled(bannerSpec('gbWinBannerEpic')),
	fsSign: settled(SIGN),
	fsCounter: settled(COUNTER),
};
