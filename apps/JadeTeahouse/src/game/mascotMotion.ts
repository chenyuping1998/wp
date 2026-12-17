/**
 * Cross-fade seconds INTO each move (2026-11-22, Volt Monster's mixFor): snap
 * into a hit (a hop, a jump, the throw) so it lands with impact; ease back out
 * into the idle so the settle reads as relaxation, not a cut; the small acts in
 * between. The throw keeps its authored release beat.
 */
const MIX_INTO: Record<string, number> = {
	idle: 0.38, anticipation: 0.3, dance: 0.2,
	throwit: 0.1, cheer: 0.12, hopHop: 0.1, taDa: 0.1, chestbeat: 0.14, flinch: 0.08, alert: 0.16, wiggle: 0.16,
	nod: 0.2, peek: 0.18, glance: 0.26, headBob: 0.25, shakeHead: 0.2, bow: 0.25,
	lookout: 0.3, sigh: 0.3, weightShift: 0.35, stretch: 0.35, nodOff: 0.35,
	control: 0.3, ping: 0.12,
	chuckle: 0.14, doubleTake: 0.2, rubHands: 0.26, proudNod: 0.26, breathe: 0.42, shuffle: 0.36,
	victory: 0.12, fistPump: 0.12, wave: 0.25, shrugBig: 0.22,
};
export const mascotMix = (name: string) => MIX_INTO[name] ?? 0.24;
