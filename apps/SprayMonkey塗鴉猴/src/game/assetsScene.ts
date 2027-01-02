// Runtime scene registry. Animated backdrops load through SceneLife.
const scene = (src: string) => ({ type: 'sprite' as const, src, preload: true });

export default {
	// ── frames ──────────────────────────────────────────────────────────────
	waBoardFrame: scene(new URL('../../assets/sprites/wildAlchemyScene/frames/board.png', import.meta.url).href),
	waBlockFrameMerge: scene(new URL('../../assets/sprites/wildAlchemyScene/frames/block_frame_merge_jade.png', import.meta.url).href),
	waBlockFrameStopped: scene(new URL('../../assets/sprites/wildAlchemyScene/frames/block_frame_stopped_silver.png', import.meta.url).href),

	// ── brand ───────────────────────────────────────────────────────────────
	waLogo: scene(new URL('../../assets/sprites/wildAlchemyScene/brand/logo.png', import.meta.url).href),

} as const;
