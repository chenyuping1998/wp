// 2026-11-28 (user: keep improving; the entry page after Laser Shrimp's): like Laser Shrimp's start screen, the
// entry page's big logo flies into the in-game corner logo when the player starts. CornerBrand writes where its
// logo stands (canvas px = window px: the canvas resizes to the window); IntroFeatures flies its logo there and
// sets `flying` so the corner logo stays hidden until the big one has landed on it.
export const brandHandoff = $state({ rect: null as { x: number; y: number; width: number; height: number } | null, flying: false });
