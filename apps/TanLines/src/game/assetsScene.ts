/**
 * Scene art. Backdrops: Tan Lines batch D (new-games/tan-lines/art/2026-12-17-batch1,
 * tools/export_D.py), one layer per moving object. Frames / transition: still
 * the Wild Alchemy 2026-11-10 delivery until batch E replaces them.
 * Also the board and block frames, the logo and the MG↔FG transition.
 *
 * Merged into game/assets.ts. Placement of the backdrop layers lives in
 * game/sceneLayout.json, their motion in components/SceneLife.svelte.
 *
 * Picks between a/b candidates (manifest.json ab_recommendations):
 *   logo b, transition drop a, sigil a, rays a, panel b.
 */
// Each URL is a literal: Vite rewrites a templated `new URL()` into a glob
// over src/, which cannot see static/ and yields `undefined`.
const scene = (src: string) => ({ type: 'sprite' as const, src, preload: true });

export default {
	// ── MG: the beach court by day (Tan Lines batch D, 12-17). Object PNGs are
	// 1.5x their size on the 1920 plate: sceneLayout.json draws them at s <= 0.67.
	// The right-hand palm of the brief was dropped (it stood behind the cast).
	waSceneMgBase: scene(new URL('../../assets/sprites/tanLinesScene/mg/base.jpg', import.meta.url).href),
	tlSceneMgPalmTrunkL: scene(new URL('../../assets/sprites/tanLinesScene/mg/palm_trunk_l.png', import.meta.url).href),
	tlSceneMgPalmCrownL: scene(new URL('../../assets/sprites/tanLinesScene/mg/palm_crown_l.png', import.meta.url).href),
	tlSceneMgPole: scene(new URL('../../assets/sprites/tanLinesScene/mg/pole.png', import.meta.url).href),
	tlSceneMgFlagCoral: scene(new URL('../../assets/sprites/tanLinesScene/mg/flag_coral.png', import.meta.url).href),
	tlSceneMgFlagTeal: scene(new URL('../../assets/sprites/tanLinesScene/mg/flag_teal.png', import.meta.url).href),
	tlSceneMgFlagYellow: scene(new URL('../../assets/sprites/tanLinesScene/mg/flag_yellow.png', import.meta.url).href),
	tlSceneMgCloudL: scene(new URL('../../assets/sprites/tanLinesScene/mg/cloud_l.png', import.meta.url).href),
	tlSceneMgCloudM: scene(new URL('../../assets/sprites/tanLinesScene/mg/cloud_m.png', import.meta.url).href),
	tlSceneMgCloudS: scene(new URL('../../assets/sprites/tanLinesScene/mg/cloud_s.png', import.meta.url).href),
	tlSceneMgGullUp: scene(new URL('../../assets/sprites/tanLinesScene/mg/gull_up.png', import.meta.url).href),
	tlSceneMgGullLevel: scene(new URL('../../assets/sprites/tanLinesScene/mg/gull_level.png', import.meta.url).href),

	// ── FG: the same court at night, floodlit, fireworks over the sea ───────
	waSceneFgBase: scene(new URL('../../assets/sprites/tanLinesScene/fg/base.jpg', import.meta.url).href),
	tlSceneFgMoon: scene(new URL('../../assets/sprites/tanLinesScene/fg/moon.png', import.meta.url).href),
	tlSceneFgBurstCoral: scene(new URL('../../assets/sprites/tanLinesScene/fg/burst_coral.png', import.meta.url).href),
	tlSceneFgBurstTeal: scene(new URL('../../assets/sprites/tanLinesScene/fg/burst_teal.png', import.meta.url).href),
	tlSceneFgBurstYellow: scene(new URL('../../assets/sprites/tanLinesScene/fg/burst_yellow.png', import.meta.url).href),
	tlSceneFgStar4: scene(new URL('../../assets/sprites/tanLinesScene/fg/star4.png', import.meta.url).href),
	tlSceneFgStar8: scene(new URL('../../assets/sprites/tanLinesScene/fg/star8.png', import.meta.url).href),
	tlSceneFgStarDot: scene(new URL('../../assets/sprites/tanLinesScene/fg/star_dot.png', import.meta.url).href),
	tlSceneFgStarDash: scene(new URL('../../assets/sprites/tanLinesScene/fg/star_dash.png', import.meta.url).href),
	tlSceneFgCrowdDown: scene(new URL('../../assets/sprites/tanLinesScene/fg/crowd_down.png', import.meta.url).href),
	tlSceneFgCrowdUp: scene(new URL('../../assets/sprites/tanLinesScene/fg/crowd_up.png', import.meta.url).href),

	// ── frames ──────────────────────────────────────────────────────────────
	waBoardFrame: scene(new URL('../../assets/sprites/tanLinesHud/board.png', import.meta.url).href),
	waBlockFrameMerge: scene(new URL('../../assets/sprites/tanLinesHud/block_frame_merge.png', import.meta.url).href),
	waBlockFrameStopped: scene(new URL('../../assets/sprites/wildAlchemyScene/frames/block_frame_stopped_silver.png', import.meta.url).href),

	// ── brand ───────────────────────────────────────────────────────────────
	waLogo: scene(new URL('../../assets/sprites/tanLinesHud/logo.png', import.meta.url).href),

	// ── MG↔FG transition ────────────────────────────────────────────────────
	waTransDrop: scene(new URL('../../assets/sprites/wildAlchemyScene/transition/transition-drop-a.png', import.meta.url).href),
	waTransSigil: scene(new URL('../../assets/sprites/wildAlchemyScene/transition/transition-sigil-a.png', import.meta.url).href),
	waTransRays: scene(new URL('../../assets/sprites/wildAlchemyScene/transition/transition-rays-a.png', import.meta.url).href),
	// the CONGRATULATIONS panel's plate (FreeSpinIntro / FreeSpinOutro have not
	// been moved onto it yet)
	waTransPanel: scene(new URL('../../assets/sprites/wildAlchemyScene/transition/transition-panel-b.png', import.meta.url).href),
} as const;
