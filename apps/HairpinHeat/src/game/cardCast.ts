import { SPINE_MOVES } from './castSet';
import { EventTimeline } from '../vendor/spine-core-4.3.13/index.js';
import { loadCast, type CastLoaded, type CastWho } from './castRig43';

/**
 * The side characters' rigs on the feature cards (1126J, self-check 1126 H2; drawn by
 * components/CardCast.svelte): the FG / SFG intro and outro (the rival) and the BIG / SUPER / MEGA / MAX
 * screens (driver, rival, driver), in place of the 1123C stills people/driver.png / rival.png.
 *
 * Nothing here loads twice: castRig43.loadCast is memoised per figure for the session (the side cast,
 * Cast.svelte, asks for the same promise), and every CastSpine43 built from it shares the one atlas.
 * A card decides rig or still when it mounts, from what has already resolved: a rig still loading then
 * (a slow network, the first big win) keeps the still for that whole showing — it never swaps mid-card.
 */

const resolved = new Map<CastWho, CastLoaded | null>();
/** Start (or join) the figure's load so a card can read it synchronously later. */
export const preloadCardCast = (who: CastWho) => {
	if (resolved.has(who)) return;
	loadCast(who).then(
		(loaded) => resolved.set(who, loaded),
		() => resolved.set(who, null),
	);
};
/** The rig if it has loaded; null when not exported (index.json) or failed; undefined while loading. */
export const cardCastNow = (who: CastWho) => resolved.get(who);

/** What a card asks its figure to do; a new `seq` starts `clip` from its own first frame. */
export type CardClip = 'idle' | 'win_big' | 'watch' | 'enter';
export type CardAct = { clip: CardClip; seq: number };

/** what follows each clip (the last one loops) */
const FOLLOW: Record<CardClip, string[]> = { idle: [], win_big: ['idle'], watch: ['watch_loop'], enter: ['idle'] };
/** a clip the rig lacks is replaced by the nearest one it has (as CastSpine.svelte does) */
const NEAREST: Record<string, string[]> = {
	enter: ['enter', 'idle'],
	watch: ['watch', 'watch_loop', 'idle'],
	watch_loop: ['watch_loop', 'watch', 'idle'],
	win_big: ['win_big', 'win_small', 'idle'],
	idle: ['idle'],
};
const pick = (clips: Set<string>, name: string) => (NEAREST[name] ?? [name]).find((clip) => clips.has(clip)) ?? null;

/** The clip to play for `act` and its follow-ups (empty entries dropped; null when the rig has none of them). */
export const cardClipChain = (clips: Set<string>, clip: CardClip) => {
	const first = pick(clips, clip);
	if (!first) return null;
	const then = FOLLOW[clip].map((name) => pick(clips, name)).filter((name): name is string => name !== null);
	// a looping first clip (idle) has nothing after it
	return { first, then: first === 'idle' ? [] : then, loop: first === 'idle' || then.length === 0 };
};

/** Seconds into `clip` at which the rig keys `event` (win_big's `pump`), or null. */
export const clipEventTime = (loaded: CastLoaded, clip: string, event: string): number | null => {
	const animation = loaded.data.findAnimation(clip);
	if (!animation) return null;
	for (const timeline of animation.timelines)
		if (timeline instanceof EventTimeline) {
			const hit = timeline.events.find((e) => e.data.name === event);
			if (hit) return hit.time;
		}
	return null;
};

/** The meshes' 2-per-vertex positions under a CastSpine43 view (its slot layers hold one mesh per drawing). */
type MeshLike = { visible: boolean; geometry?: { positions?: Float32Array }; children?: MeshLike[] };
/**
 * Height of the drawn ink above the feet (skeleton units) in the pose the figure shows now — read right
 * after construction, that is idle t = 0, the rest drawing the still was cut from (crown to soles; the
 * view's y is flipped, so the crown is the most negative y).
 */
export const inkTop = (view: MeshLike) => {
	let top = 0;
	const walk = (node: MeshLike) => {
		if (!node.visible) return;
		const positions = node.geometry?.positions;
		if (positions) for (let i = 1; i < positions.length; i += 2) top = Math.max(top, -positions[i]);
		node.children?.forEach(walk);
	};
	view.children?.forEach(walk);
	return top;
};

/** The product of the ancestors' own alpha, from `parent` up (what pixi multiplies into every layer). */
export const inheritedAlpha = (parent: { alpha: number; parent: unknown } | null) => {
	let alpha = 1;
	for (let node = parent; node; node = node.parent as { alpha: number; parent: unknown } | null) alpha *= node.alpha;
	return alpha;
};

/**
 * 12-26 (castSet.ts): how far a card figure `height` tall (crown to soles) reaches to the left of its feet in the big reaction, in the
 * card's units. The Spine driver swings his cap wider than the v25 clip did, so the card stands him far enough from the screen's edge.
 * 0 for a figure that still plays the v25 clip.
 */
export const cardReach = (who: CastWho, height: number) => {
	const loaded = cardCastNow(who);
	const clip = SPINE_MOVES.big.low ?? SPINE_MOVES.big.high;
	const pack = loaded?.spine ? loaded.rig.castPack : null;
	const reach = pack?.clips?.[clip];
	return reach && pack?.restTop ? (reach.toward / pack.restTop) * height : 0;
};
