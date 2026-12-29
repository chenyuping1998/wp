import type { Signals } from './sceneLayout';
import { lakeShow } from './lakeShow.svelte';

/**
 * What the things behind the board take notice of (components/SceneLife.svelte): the lamp swings when something has hit the wall or has gone
 * up on it, the picture is put straight for every spin. Nobody waits for them. Seconds of the show's clock (showTime.svelte.ts).
 */
let spunAt = -Infinity;
let hit = { at: -Infinity, hard: 0 };
export const noteSpin = (at: number) => (spunAt = at);
/** `hard`: 0 to 1. A soft one is not heard while the last hard one still swings */
export const noteHit = (at: number, hard: number) => {
	if (hard >= hit.hard * Math.max(0, 1 - (at - hit.at) / 2)) hit = { at, hard: Math.min(1, hard) };
};
/** for design/qa_tools, ?lakedebug=1: the tree's shadow (components/TreeShade.svelte) is over the whole wall, and out of the way when one thing is looked at */
export const shade = { off: false };
/** for design/qa_tools, ?lakedebug=1: every layer of them tells what moves in it now, and where */
export const layers = new Map<string, () => unknown>();
export const sceneThings = () => Object.fromEntries([...layers].map(([layer, tell]) => [layer, tell()]));
export const signalsAt = (t: number): Signals => {
	const up = Math.max(...lakeShow.seats.map(({ upAt, pulse }) => Math.max(upAt ?? -Infinity, pulse?.at ?? -Infinity)).filter((at) => at <= t), -Infinity);
	const last = up > hit.at ? { at: up, hard: 0.7 } : hit;
	return { knock: t - last.at, hard: last.hard, spun: t - spunAt };
};
