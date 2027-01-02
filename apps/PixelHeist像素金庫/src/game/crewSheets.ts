import type { HeroId } from './featureRules';

/**
 * Pixel Heist's drawn crew (12-26, design/cels/build_heist_game.py): one spritesheet per action
 * (sprites/pixelHeist/cast/<hk|ls|dm>_<clip>.json), cropped to the action, anchored on the feet; all at the same
 * art-pixel scale (standing height 150). Holds are 60 fps frames per drawing.
 */
export type SheetTable = { sequence: readonly number[]; holds: readonly number[] };
export type CrewClip =
	| 'idle_blink' | 'watch' | 'collect' | 'dynamite' | 'key' | 'alarm'
	| 'win_small' | 'win_big' | 'win_big_low' | 'sigh' | 'grand' | 'flourish';

/** standing height in art px, and the room the widest clip needs around the feet */
export const CREW_STAND = 150;
export const CREW_WIDTH = 150;

const CODE: Record<HeroId, string> = { hacker: 'Hk', locksmith: 'Ls', demolition: 'Dm' };
const pascal = (s: string) => s.replace(/(^|_)(\w)/g, (_, __, c: string) => c.toUpperCase());
/** asset key of one clip, e.g. phHkWinBig */
export const crewSheetKey = (hero: HeroId, clip: CrewClip) => `ph${CODE[hero]}${pascal(clip)}`;
export const crewStillKey = (hero: HeroId) => `ph${CODE[hero]}Still`;

const run = (holds: readonly number[]): SheetTable => ({ sequence: holds.map((_, i) => i), holds });

/** idle: open, half shut, shut. The breath (one art px) is CrewFigure's; about one blink every 4 s */
export const CREW_IDLE: SheetTable = { sequence: [0, 1, 2, 1, 0, 1, 2, 1], holds: [150, 3, 5, 3, 235, 3, 5, 3] };
// Do not fire tool events from these quiet inspections. Each retraces the reach to
// the original pose before another task can start.
export const REST_BREAKS = [
	{ gap: 320, inspection: 0 },
	{ gap: 455, inspection: null },
	{ gap: 370, inspection: 1 },
] as const;
type Inspection = { clip: CrewClip; table: SheetTable };
const inspect = (clip: CrewClip, sequence: number[], holds: number[]): Inspection => ({ clip, table: { sequence, holds } });
export const INSPECTIONS: Record<HeroId, Inspection[]> = {
	hacker: [
		inspect('dynamite', [0,1,2,3,4,5,4,5,4,3,2,1,0], [4,3,4,4,7,11,4,8,4,4,3,3,4]),
		inspect('watch', [0,1,2,3,4,5,6,7,8,7,6,7,6,5,4,3,2,1,0], [3,3,4,4,3,4,4,5,8,4,4,7,4,3,3,3,3,3,4]),
	],
	locksmith: [
		inspect('alarm', [0,1,2,3,4,5,4,3,2,1,0], [5,3,3,4,14,8,5,3,3,4,5]),
		inspect('flourish', [0,1,2,3,4,3,4,3,2,1,0], [3,4,3,4,12,4,10,4,3,3,4]),
	],
	demolition: [
		inspect('watch', [0,1,2,1,2,3,4,3,2,1,0], [3,4,9,3,6,4,12,4,3,3,4]),
		inspect('alarm', [0,1,2,3,4,5,6,5,4,3,2,1,0], [3,3,3,4,4,7,8,5,4,3,3,3,4]),
	],
};

// Different follow-throughs while watching: typing, listening, shifting weight.
export const WATCH_LOOPS: Record<HeroId, SheetTable> = {
	hacker: { sequence: [11,10,9,10,11,10,11,10], holds: [8,4,5,5,13,5,5,9] },
	locksmith: { sequence: [11,10,9,8,9,10,11], holds: [18,6,5,10,5,6,13] },
	demolition: { sequence: [11,10,9,8,9,10], holds: [14,6,5,12,6,8] },
};
export const CREW_WATCH = {
	enter: run([4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 8]),
	exit: { sequence: [11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0], holds: [3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 4] } as SheetTable,
};

// A watch loop can be anywhere between the upright and crouched poses.
// Return from the displayed cel, never jump to the fully extended pose first.
export const watchExit = (drawing: number): SheetTable => {
	const { sequence, holds } = CREW_WATCH.exit;
	const offset = sequence.indexOf(drawing);
	if (offset < 0) return CREW_WATCH.exit;
	return { sequence: sequence.slice(offset), holds: holds.slice(offset) };
};

/** 16 drawings: K1..K8 on 0 2 4 6 8 10 12 15; the wind-up slow, K5 (8) quick, the recovery slow */
const ACT_16 = [4, 3, 3, 3, 4, 3, 4, 2, 5, 3, 3, 3, 4, 4, 5, 6];
export const CREW_ONCE: Record<Exclude<CrewClip, 'idle_blink' | 'watch'>, SheetTable> = {
	collect: run([3, 2, 2, 2, 3, 2, 3, 2, 5, 3, 3, 2, 3, 3, 3, 4]),
	dynamite: run(ACT_16),
	key: run(ACT_16),
	alarm: run([2, 2, 2, 2, 3, 3, 3, 3, 5, 4, 4, 3, 4, 4, 5]),
	win_small: run([3, 2, 2, 2, 3, 2, 2, 3, 6, 3, 3, 3, 4, 4, 6]),
	win_big: run([4, 3, 3, 3, 4, 4, 4, 4, 10, 6, 8, 6, 10, 6, 6, 8]),
	win_big_low: run([4, 3, 3, 3, 4, 3, 4, 4, 10, 5, 6, 5, 8, 6, 8]),
	sigh: run([3, 3, 3, 3, 4, 4, 4, 6, 4, 4, 6, 5, 8, 6, 8, 10]),
	grand: run([4, 3, 4, 3, 4, 4, 5, 4, 12, 5, 8, 5, 12, 6, 8, 12]),
	flourish: run([6, 4, 5, 4, 6, 4, 5, 4, 10, 5, 6, 5, 8, 6, 8]),
};

/**
 * Release on the specific drawing where the tool is extended, the remote
 * clicks or the boot connects. Cue and projectile use the same clock.
 */
export const crewRelease = (hero: HeroId, clip: CrewClip): number | undefined => {
	if (clip === 'dynamite') return 6;
	if (clip === 'key') return hero === 'locksmith' ? 10 : 8;
	if (clip === 'grand') return 8;
	if (clip === 'collect') return hero === 'demolition' ? 8 : 6;
	return undefined;
};

// Hold the outstretched hand or boot for the first part of the flight.
// Borrow only from recovery, keeping the launch and the end beat unchanged.
export const actionTable = (hero: HeroId, clip: keyof typeof CREW_ONCE): SheetTable => {
	const base = CREW_ONCE[clip];
	const release = crewRelease(hero, clip);
	if (release === undefined || clip === 'grand') return base;
	const holds = [...base.holds];
	const sustain = clip === 'key' ? 9 : 8;
	for (let i = holds.length - 1; i > release && holds[release] < sustain; i--) {
		const take = Math.min(sustain - holds[release], Math.max(0, holds[i] - (clip === 'collect' ? 2 : 3)));
		holds[i] -= take;
		holds[release] += take;
	}
	return { sequence: base.sequence, holds };
};

// Foot-relative tool tracks. Last point = release. Earlier points belong to the
// immediately preceding cels, so the energy follows the raised tool.
type Skill = 'collect' | 'key' | 'dynamite';
export const WIND: Record<HeroId, Record<Skill, [number,number][]>> = {
	hacker: {
		collect: [[39,-106],[40,-105],[42,-103],[42,-100],[51,-103],[52,-102]],
		key: [[35,-98],[32,-98],[38,-102],[44,-109],[50,-121]],
		dynamite: [[27,-90],[30,-101],[31,-102],[43,-105]],
	},
	locksmith: {
		collect: [[24,-99],[24,-99],[30,-96],[33,-92],[39,-99],[49,-106]],
		key: [[69,-98],[46,-127],[42,-140],[44,-127],[59,-98]],
		dynamite: [[-7,-65],[1,-62],[58,-39],[67,-33]],
	},
	demolition: {
		collect: [[28,-67],[29,-65],[29,-68],[36,-71],[54,-54],[65,-79]],
		key: [[-16,-133],[-25,-128],[69,-87],[63,-84],[69,-84]],
		dynamite: [[26,-41],[22,-60],[26,-72],[24,-58],[22,-34]],
	},
};
export const toolTip = (hero: HeroId, skill: Skill) => WIND[hero][skill].at(-1)!;

export const tableFrames = (table: SheetTable) => table.holds.reduce((a, b) => a + b, 0);
/** 60 fps frames from a table's start to the start of drawing `index` */
export const framesTo = (table: SheetTable, index: number) => table.holds.slice(0, index).reduce((a, b) => a + b, 0);
/** the drawing shown `frame` frames into a table; loops when `loop`, else holds the last one */
export const drawingAt = (table: SheetTable, frame: number, loop: boolean): number => {
	const total = tableFrames(table);
	let f = loop ? ((frame % total) + total) % total : Math.min(Math.max(frame, 0), total - 1);
	for (let i = 0; i < table.holds.length; i++) {
		if (f < table.holds[i]) return table.sequence[i];
		f -= table.holds[i];
	}
	return table.sequence[table.sequence.length - 1];
};

/** what a drawing sounds like as it comes on screen (CrewFigure says it; the pack is design/audio/build_heist_audio.py) */
type Cue = { name: string; volume: number; /** each of the three has its own */ own?: boolean };
export const CREW_CUES: Partial<Record<CrewClip, Record<number, Cue>>> = {
	watch: { 4: { name: 'crew_cloth', volume: 0.3 } },
	collect: { 6: { name: 'crew_grab', volume: 0.5, own: true } },
	dynamite: { 3: { name: 'crew_cloth', volume: 0.4 }, 8: { name: 'crew_press', volume: 0.53, own: true } },
	key: { 3: { name: 'crew_cloth', volume: 0.4 }, 8: { name: 'crew_unlock', volume: 0.5, own: true } },
	alarm: { 3: { name: 'crew_startle', volume: 0.5 } },
	win_small: { 4: { name: 'crew_cloth', volume: 0.45 }, 8: { name: 'crew_snap', volume: 0.5 } },
	win_big: { 2: { name: 'crew_cloth', volume: 0.45 }, 8: { name: 'crew_cheer', volume: 0.75, own: true }, 12: { name: 'crew_snap', volume: 0.45 } },
	win_big_low: { 2: { name: 'crew_cloth', volume: 0.45 }, 8: { name: 'crew_cheer', volume: 0.75, own: true } },
	sigh: { 5: { name: 'crew_sigh', volume: 0.5 } },
	grand: { 4: { name: 'crew_cloth', volume: 0.5 }, 8: { name: 'crew_cheer', volume: 0.85, own: true } },
	flourish: { 4: { name: 'crew_cloth', volume: 0.28 }, 8: { name: 'crew_snap', volume: 0.3 } },
};
