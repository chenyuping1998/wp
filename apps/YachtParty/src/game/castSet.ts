import { CAST_MEASURE } from './castMeasure';
import { CAST_SPINE_MEASURE } from './castSpineMeasure';

/**
 * 12-29 (Stone: 「幫我把甜心那款也改成 spine … 要很順很專業」): which set of drawings a side figure uses.
 *   true   one Spine 4.3 rig plays every move (static/assets/castSpine, packed and measured by design/build_cast_spine.py)
 *   false  the v23 set: the stand34 rig's idle (static/assets/castSpine43) + the hand-drawn moves (castDrawn/)
 * THE SWITCH: set a figure to false and it is v23 again; nothing of the v23 set was changed.
 * Dev build only: `?cast=v23` shows the v23 set for a side-by-side.
 */
const ON = { host: true, captain: true } as const;
export type CastWho = keyof typeof ON;
const v23 = import.meta.env.DEV && typeof window !== 'undefined' && new URLSearchParams(window.location.search).get('cast') === 'v23';
export const castSpineOn = (who: CastWho) => ON[who] && !v23;

type Scene = keyof typeof CAST_MEASURE;
export const SCENE_CAST: Record<Scene, CastWho> = { basegame: 'host', freegame: 'captain' };

type Clip = { duration: number; events: readonly { name: string; at: number }[]; minX: number; maxX: number; minY: number; maxY: number };
type Ink = { step: number; pad: number; left: readonly (number | null)[]; right: readonly (number | null)[] };
export type CastMeasure = {
	sole: number;
	height: number;
	jump: number;
	bodyLeft: number;
	bodyRight: number;
	reachLeft: number;
	reachRight: number;
	pointRight: number;
	headLeft: number;
	headRight: number;
	raiseLeft: number;
	raiseRight: number;
	fuse: { slot: string; attachment: string; u: number; v: number } | null;
	inkProfile: Ink | null;
	/** a Spine figure: where and when the thrown thing leaves the hand (rig units, x right as shown, y UP) */
	release?: { at: number; x: number; y: number; turn?: number; size?: number };
	clips: Record<string, Clip>;
};
/** the numbers of the set the scene's figure uses (skeleton units) */
export const castMeasure = (scene: Scene): CastMeasure => {
	const spine = (CAST_SPINE_MEASURE as Partial<Record<Scene, unknown>>)[scene];
	return (castSpineOn(SCENE_CAST[scene]) && spine ? spine : CAST_MEASURE[scene]) as CastMeasure;
};
