/**
 * Hand drawn acts (house rule C1b): eight drawings of which the first and the last are the resting picture itself, so six
 * are delivered (new-games/early-bid/ASSET_SLOTS.md, "symbol acts"). They are swapped on the beat, never cross-faded; on
 * the way to a swap the drawing on show bends toward the next one (symbolWarp.ts). The resting picture fills 80 % of an
 * act's canvas, so an act is drawn 1.25 times as large and may reach past its cell.
 *
 * Played once per win, and once per idle cycle by every big symbol (IDLE_SPECS `frames`). Import-free: checked in node.
 */
const FRAME_MS = 1000 / 60;

/** frames at 60 fps: the resting picture first, then drawings 2 to 7, then the resting picture again while it settles. Every
 *  act is as long as the next; which drawing stays is the act's own: the bird out of the clock, the vase about to fall, the
 *  horn at its loudest. None stays longer than a quarter second (v3 held one for 0.4 s and it read as a still). */
export const ACT_LEAD = 4;
export const ACT_SETTLE = 4;
const HOLDS = {
	h1: [6, 7, 8, 14, 8, 5],
	h2: [6, 7, 14, 9, 7, 5],
	h3: [6, 7, 11, 11, 8, 5],
	h4: [6, 11, 12, 8, 6, 5],
	h5: [6, 7, 11, 12, 7, 5],
	wild: [6, 7, 12, 11, 7, 5],
	paddle: [6, 7, 12, 11, 7, 5],
	scatter: [6, 7, 8, 14, 8, 5],
} as const;
const SCALE = 1.25;

export type Spec = { keys: readonly string[]; holds: readonly number[]; scale: number };
const spec = (stem: keyof typeof HOLDS): Spec => ({ keys: HOLDS[stem].map((_, i) => `swAct_${stem}_f${i + 2}`), holds: HOLDS[stem], scale: SCALE });

/** by the asset key of the resting picture */
export const FRAME_ACTS: Record<string, Spec> = {
	swH1: spec('h1'),
	swH2: spec('h2'),
	swH3: spec('h3'),
	swH4: spec('h4'),
	swH5: spec('h5'),
	swW: spec('wild'),
	swP: spec('paddle'),
	swS: spec('scatter'),
};

const sum = (a: readonly number[]) => a.reduce((x, y) => x + y, 0);
const TOTAL = ACT_LEAD + sum(HOLDS.h1) + ACT_SETTLE;
/** the whole act in frames: rest, the six drawings, rest */
export const actTimeline = (s: Spec): readonly number[] => [ACT_LEAD, ...s.holds, ACT_SETTLE];

export const hasFrameAct = (assetKey: string) => assetKey in FRAME_ACTS;
export const frameActMs = (assetKey: string) => (FRAME_ACTS[assetKey] ? TOTAL * FRAME_MS : 0);

/** where an act is at `ms`, in frames, or null when it is not running (symbolWarp.ts turns it into a picture) */
export const actFrameAt = (assetKey: string, ms: number | undefined): { spec: Spec; at: number } | null => {
	const s = FRAME_ACTS[assetKey];
	if (!s || ms === undefined || !(ms >= 0)) return null;
	const at = ms / FRAME_MS;
	return at >= TOTAL ? null : { spec: s, at };
};

// A win that starts while a cell is still playing its act goes on with it instead of starting over.
const running = new Map<string, { key: string; at: number }>();
const cellId = (cell: { reel: number; row: number }) => `${cell.reel},${cell.row}`;
export const noteFrameActStart = (cell: { reel: number; row: number }, assetKey: string, at: number) =>
	running.set(cellId(cell), { key: assetKey, at });
export const clearFrameAct = (cell: { reel: number; row: number }) => running.delete(cellId(cell));
export const frameActRunningSince = (cell: { reel: number; row: number } | undefined, assetKey: string, now: number) => {
	const r = cell ? running.get(cellId(cell)) : undefined;
	return r && r.key === assetKey && now - r.at >= 0 && now - r.at < frameActMs(assetKey) ? r.at : null;
};
