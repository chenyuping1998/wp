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
	control: 0.3, ping: 0.12, zap: 0.14,
	fistPump: 0.12, salute: 0.2, wave: 0.2, checkRemote: 0.28, tapHelmet: 0.26, heroPose: 0.18, capeSwirl: 0.2, floaty: 0.2,
	scratchHead: 0.28, potSlip: 0.22, skySearch: 0.28, shiver: 0.18, netSwing: 0.18,
};
export const mascotMix = (name: string) => MIX_INTO[name] ?? 0.24;

/**
 * Where a move lands, seconds from its start (design/cast_v2/acts.mjs). `beats`: a groove that dips on every beat
 * and has to start on one; its clip is written in beats, so the time follows the music.
 */
const ACCENT: Record<string, number> = {
	nod: 0.36, ping: 0.28, alert: 0.32, hopHop: 0.36, fistPump: 0.38, cheer: 0.4, taDa: 0.46, salute: 0.46, wave: 0.44, heroPose: 0.52,
	capeSwirl: 0.52, floaty: 0.56, netSwing: 0.5, glance: 0.44, peek: 0.42, bow: 0.9, checkRemote: 0.62, tapHelmet: 0.68,
	skySearch: 0.55, scratchHead: 0.6, potSlip: 0.42, lookout: 0.5, weightShift: 0.5, stretch: 0.95, nodOff: 0.8, shiver: 0.2,
};
export const mascotAccent = (name: string, beat: number) =>
	name === 'headBob' || name === 'wiggle' ? { at: 0.66 * beat, beats: true } : { at: ACCENT[name] ?? 0.36, beats: false };
