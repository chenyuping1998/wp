/**
 * Cross-fade seconds INTO each move (2026-11-22, Volt Monster's mixFor): snap
 * into a hit (a hop, a jump, the throw) so it lands with impact; ease back out
 * into the idle so the settle reads as relaxation, not a cut; the small acts in
 * between. The throw keeps its authored release beat. The hits were 0.08–0.14 s
 * until 2026-12-04: from a pose other than rest (a glance with the putter out)
 * they jerked the cut arms; 0.16–0.22 still lands on the beat (the putt's first
 * 0.2 s is its wind-up).
 */
const MIX_INTO: Record<string, number> = {
	idle: 0.38, anticipation: 0.3, dance: 0.2,
	throwit: 0.1, cheer: 0.22, hopHop: 0.16, taDa: 0.16, chestbeat: 0.2, flinch: 0.12, alert: 0.16, wiggle: 0.16,
	nod: 0.2, peek: 0.18, glance: 0.26, headBob: 0.25, shakeHead: 0.2, bow: 0.25,
	lookout: 0.3, sigh: 0.3, weightShift: 0.35, stretch: 0.35, nodOff: 0.35,
	control: 0.3, ping: 0.12,
	victory: 0.12, fistPump: 0.12, wave: 0.25, shrugBig: 0.22,
};
/**
 * Cross-fade seconds OUT of a move whose hands are away from rest (2026-12-04,
 * review: "the main character is breaking mid-animations"). The golfer's arms
 * are cut pieces on IK: in the putt's two-handed grip the arm is nearly
 * straight (the IK's touchy spot), so a 0.1 s snap drags the hand target ~26 px a frame, the forearm
 * turns ~29° in one frame and the putter head whips ~200 px. Leaving these
 * moves early (the laugh taking over a practice putt, a cast swap) needs time
 * for the hands to travel home. design/swing/check_pops.mjs reads both tables.
 */
const MIX_OUT_OF: Record<string, number> = {
	cheer: 0.5, throwit: 0.5, hopHop: 0.3, taDa: 0.3, nodOff: 0.3,
};
export const mascotMix = (name: string, from?: string) =>
	Math.max(MIX_INTO[name] ?? 0.24, (from && from !== name && MIX_OUT_OF[from]) || 0);
