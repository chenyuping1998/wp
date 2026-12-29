import type { CastCue, CastWho } from './castActs';
import { debugging } from './debug';

/** for design/qa_tools, ?lakedebug=1: every cue the leads were given, when, and what they were doing as it came. A figure without a rig has
 *  heard it all the same */
type Row = { at: number; who: CastWho; cue: CastCue; during: string };
const rows: Row[] = [];
export const noteCue = (who: CastWho, cue: CastCue, during: string) => {
	if (!debugging) return;
	rows.push({ at: Math.round(performance.now()), who, cue, during });
	if (rows.length > 400) rows.shift();
};
if (debugging) (window as unknown as Record<string, unknown>).__LAKE_CAST__ = () => ({ now: rows.at(-1)?.during ?? null, rows: [...rows], log: rows.map(({ who, cue, during }) => `${who}: ${cue} during ${during}`) });
