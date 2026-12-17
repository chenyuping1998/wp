/**
 * Where the floor is in each backdrop (plate px of the 1920x1080 scene, measured 2026-11-27):
 * `floor` is the line a figure standing in the foreground puts its soles on (Spray Monkey's pigeons stand on
 * 985); `keep` is how far down a wide screen must still show (Background.svelte crops the sky first).
 * CastAlchemy stands the figure on `floor` wherever its boots clear the bet bar.
 */
/** `top` (optional): how far up must still show — Spray Monkey's train 55-226, Gallery Night's chandelier / moon, Fjord Saga's oil lamp (the raven was removed 11-29) / moon (2026-11-28) */
export const SCENE_FLOOR: Record<'mg' | 'fg', { floor: number; keep: number; top?: number }> = { mg: { floor: 960, keep: 990, top: 48 }, fg: { floor: 1000, keep: 1030, top: 34 } };

/**
 * The plate's y offset on screen (px) for the cover fit `scale`: keeps plate rows [top, keep] in view when the
 * screen is tall enough — centred inside what is allowed — and splits the shortfall when it is not.
 * (2026-11-28: cropping the sky first cut Spray Monkey's train off wide screens.) Background.svelte and
 * CastAlchemy.svelte both use it, so the figure's floor stays on the painted pavement.
 */
export const plateOffsetY = (canvasHeight: number, scale: number, scene: 'mg' | 'fg') => {
	const f = SCENE_FLOOR[scene];
	const visible = canvasHeight / scale;
	const tMin = f.keep - visible;
	const tMax = f.top ?? 1080;
	const centred = (1080 - visible) / 2;
	const t = tMin <= tMax ? Math.min(tMax, Math.max(tMin, Math.min(centred, tMax))) : (tMin + tMax) / 2;
	return -Math.max(0, Math.min(1080 - visible, t)) * scale;
};
