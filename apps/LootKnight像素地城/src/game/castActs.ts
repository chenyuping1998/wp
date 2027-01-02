/**
 * The side figures' acting (12-25, 使用者：「人物動態更流暢自然」「音效節奏更對上節拍」).
 *
 * What made the figure look jerky was never the number of drawings:
 * - the holds ran at 0.8 of their frame counts, so a 2-frame drawing was shown for 2 or 3 frames by turns;
 * - a new cue cut from whatever was on screen to the act's first drawing;
 * - the drawings jumped 14 art px between two holds of a jump and stood still inside each;
 * - and the blow came whenever it came, the lines waited for it.
 *
 * Here an act is a list of cels held for WHOLE 60 fps frames. One cel is the KEY (the blade's cut, the landing, the
 * staff on the floor) and can be given an appointment on the music's grid (`at`): spare time goes into the wind-up's
 * holds (`+n`), a short one is taken from them, and what is left over is spent in the pose the figure is already in.
 * From any drawing there is a short way out (EXITS) or a direct way on (LINKS), so nothing is ever cut to.
 *
 * Pure: no Svelte, no Pixi, and it loads in plain node (design/check_cast_acts.mjs plays every act from every
 * drawing). PixelFigure.svelte draws it, winPhrase.ts asks it how long the wind-up takes.
 */
import { musicClock } from './musicClock.ts';

export type CastWho = 'driver' | 'rival';
export type CastSheet = 'idle' | 'small' | 'celebrate' | 'watch' | 'lose' | 'getup' | 'flourish';
/**
 * cut    a line win: the knight's stroke / the boss's staff on the floor
 * jump   the big reaction: the leap, KEY = the landing / the staff levelled at the board
 * watch  the reels run: into the ready pose and breathing on it
 * sigh   a lost tease: the shock (KEY), the knee, back up
 * show   the little turn with the sword / the orb, once in a while and as an entrance, KEY = the catch
 * 12-26 (「人物動作要加強，做得更流暢有趣吸引人」): the two sheets of the big reaction had thirty drawings each and half of
 * them were never shown. They play a part each now:
 * boast  the other big reaction: the leap, then the charge with a war cry and the salute / the staff, then the bow and
 *        the belly laugh. KEY as in `jump`, so either fits any win
 * charge the dash sets off: the knight lunges and shouts, the boss points down the board. KEY = the thrust
 * startle a duel begins: the jump backwards (KEY), then on guard for as long as it is fought
 * dread  the boss sees the knight win: the cape goes up over his nose / the knight's shock, and nothing more. KEY = hidden
 * fume   the boss pays for it: the roar (KEY), the stamping foot, a sulk / (the knight: a shock and a shrug)
 * scoff  nothing won again: a snicker behind the hand / the shoulders drop
 * busy   the other little turn: the blade held up to the light / the horns straightened and the hair combed
 * rest   whatever it was, back to standing
 */
export type CastAct =
	| 'cut' | 'jump' | 'boast' | 'charge' | 'startle' | 'dread' | 'fume' | 'scoff' | 'watch' | 'sigh' | 'show' | 'busy' | 'rest';
export type CastCueSpec = { act: CastAct; /** performance.now() of the key drawing */ at?: number; quick?: boolean };

export const FRAME_MS = 1000 / 60;

// ── cels ────────────────────────────────────────────────────────────────────
//
// 'S2:8+6' = sheet S (small), drawing 2, held 8 frames, up to 6 more when there is time to spare.
// '@-3'    = by the end of this cel the figure has moved 3 art px toward the board (only where the feet move too).
const SHEETS = { R: 'idle', S: 'small', B: 'celebrate', W: 'watch', L: 'lose', G: 'getup', F: 'flourish' } as const;
export type Cel = { sheet: CastSheet; drawing: number; frames: number; give: number; dx: number };
const cels = (text: string, frames = 3): Cel[] =>
	(text.match(/\S+/g) ?? []).map((word) => {
		const m = /^([RSBWLGF])(\d+)(?::(\d+))?(?:\+(\d+))?(?:@(-?\d+))?$/.exec(word);
		if (!m) throw new Error(`castActs: cannot read cel "${word}"`);
		return {
			sheet: SHEETS[m[1] as keyof typeof SHEETS],
			drawing: Number(m[2]),
			frames: m[3] ? Number(m[3]) : frames,
			give: Number(m[4] ?? 0),
			dx: Number(m[5] ?? 0),
		};
	});

type Reading = {
	/** the wind-up from rest, up to the key */
	lead: string;
	/** the same out of the ready pose */
	ready?: string;
	/** the key drawing and everything after it, down to rest */
	tail: string;
};
type ActTable = Reading & { quick: Reading };

const SIGH_LEAD = 'L1:2 L2:7 L3:3';
const SIGH_TAIL = 'L4:12 L5:4 L6:6 L7:4 L8:6 L9:4 L10:9 L11:4 L12:15 L13:4 L14:20 G1:4 G2:10 G3:4 G4:6 G5:4 G6:8 G7:4 G8:13 G10:6';
const SIGH_QUICK: Reading = {
	lead: 'L1:2 L2:4 L3:2',
	tail: 'L4:8 L5:3 L6:4 L7:3 L8:4 L9:3 L10:7 L11:3 L12:9 L14:9 G2:6 G4:4 G5:3 G6:5 G7:3 G8:8 G10:4',
};
const SHOW_LEAD = 'F1:5 F2:9 F3:3 F4:4 F5:5 F6:12 F7:5 F8:4 F9:3';
const SHOW_TAIL = 'F10:16 F11:4 F12:8 F13:4 F14:9';
// the shock as the duel's horn goes, then into the guard he keeps (after = 'ready')
const STARTLE: ActTable = {
	lead: 'L1:2 L2:6+6 L3:3',
	tail: 'L4:20 L5:7 W2:4 W3:3 W4:6 W5:3 W6:6 W7:4',
	quick: { lead: 'L1:2 L2:4+3 L3:2', tail: 'L4:10 L5:4 W3:3 W4:4 W6:4 W7:3' },
};
const WATCH: ActTable = {
	lead: 'W1:3 W2:6 W3:3',
	tail: 'W4:5 W5:3 W6:6 W7:4',
	quick: { lead: 'W1:2 W2:4 W3:2', tail: 'W4:4 W5:2 W6:4 W7:3' },
};

const ACTS: Record<CastWho, Record<Exclude<CastAct, 'rest'>, ActTable>> = {
	driver: {
		// crouch with the sword behind him (2), draw it across (3-4), up over the helmet (6), the cut (8) stepping in,
		// then planted, laughing (10-12)
		cut: {
			lead: 'S1:4 S2:9+6 S3:3 S4:4 S5:3 S6:8+8 S7:2@-2',
			ready: 'W3:3 W2:4 S2:9+6 S3:3 S4:4 S5:3 S6:8+8 S7:2@-2',
			tail: 'S8:8@-3 S9:6 S10:22 S11:8 S12:22 S13:7 S14:8',
			quick: {
				lead: 'S1:2 S2:4+3 S3:2 S4:2 S5:2 S6:4+4 S7:2@-2',
				ready: 'W2:3 S2:4+3 S3:2 S4:2 S5:2 S6:4+4 S7:2@-2',
				tail: 'S8:5@-3 S9:4 S10:12 S12:8 S13:4 S14:5',
			},
		},
		// down (2), off the ground (4), the top (6), the LANDING (8), sword and shield up (10), the wide swing (12),
		// sword to the shoulder (15) and down (3, 1)
		jump: {
			lead: 'B1:4 B2:10+9 B3:3 B4:3 B5:7 B6:18 B7:7',
			ready: 'W3:3 W2:3 B2:10+9 B3:3 B4:3 B5:7 B6:18 B7:7',
			tail: 'B8:8 B9:5 B10:24 B11:4 B12:16 B13:6 B14:6 B15:10 B3:4 B1:5',
			quick: {
				lead: 'B1:2 B2:5+4 B3:2 B4:2 B5:4 B6:9 B7:4',
				ready: 'W2:2 B2:5+4 B3:2 B4:2 B5:4 B6:9 B7:4',
				tail: 'B8:5 B9:3 B10:12 B11:3 B12:9 B13:4 B14:4 B15:5 B3:3 B1:3',
			},
		},
		// the same leap; out of the landing the sword goes back (17), the charge (20-21) with a war cry, the salute (25)
		boast: {
			lead: 'B1:4 B2:10+9 B3:3 B4:3 B5:7 B6:18 B7:7',
			ready: 'W3:3 W2:3 B2:10+9 B3:3 B4:3 B5:7 B6:18 B7:7',
			tail: 'B8:8 B9:12 B16:4 B17:11 B18:2@-1 B19:2@-3 B20:4@-4 B21:26@-4 B22:5@-2 B23:8@-1 B24:4 B25:24 B24:4 B27:5 B28:4 B29:5',
			quick: {
				lead: 'B1:2 B2:5+4 B3:2 B4:2 B5:4 B6:9 B7:4',
				ready: 'W2:2 B2:5+4 B3:2 B4:2 B5:4 B6:9 B7:4',
				tail: 'B8:5 B9:5 B17:6 B18:2@-1 B19:2@-3 B20:2@-4 B21:13@-4 B22:3@-2 B23:4 B25:10 B27:3 B28:3 B29:3',
			},
		},
		charge: {
			lead: 'B1:3 B16:5 B17:10+12 B18:2@-1 B19:2@-3',
			ready: 'W3:3 B17:10+12 B18:2@-1 B19:2@-3',
			tail: 'B20:4@-4 B21:30@-4 B22:5@-2 B23:7@-1 B24:5 B27:5 B28:4 B29:5',
			quick: {
				lead: 'B16:3 B17:5+5 B18:2@-1 B19:2@-3',
				ready: 'W3:2 B17:5+5 B18:2@-1 B19:2@-3',
				tail: 'B20:2@-4 B21:15@-4 B22:3@-2 B23:4 B27:3 B28:3 B29:3',
			},
		},
		startle: STARTLE,
		dread: {
			lead: 'L1:2 L2:6+6 L3:3',
			tail: 'L4:16 L5:12 L6:5 L7:14 L6:5 G10:5',
			quick: { lead: 'L1:2 L2:3+3 L3:2', tail: 'L4:9 L5:6 L6:3 L7:6 G10:3' },
		},
		fume: {
			lead: 'L1:2 L2:6+6 L3:3',
			tail: 'L4:16 L5:12 L6:5 L7:14 L6:5 G10:5',
			quick: { lead: 'L1:2 L2:3+3 L3:2', tail: 'L4:9 L5:6 L6:3 L7:6 G10:3' },
		},
		scoff: {
			lead: 'L6:6',
			tail: 'L7:34 L6:6 G10:7',
			quick: { lead: 'L6:3', tail: 'L7:14 L6:3 G10:3' },
		},
		busy: {
			lead: 'B29:5 B28:5 B27:6 B24:6',
			tail: 'B23:44 B24:6 B25:22 B24:5 B27:6 B28:5 B29:6',
			quick: { lead: 'B29:5 B28:5 B27:6 B24:6', tail: 'B23:44 B24:6 B25:22 B24:5 B27:6 B28:5 B29:6' },
		},
		watch: WATCH,
		sigh: { lead: SIGH_LEAD, tail: SIGH_TAIL, quick: SIGH_QUICK },
		show: { lead: SHOW_LEAD, tail: SHOW_TAIL, quick: { lead: SHOW_LEAD, tail: SHOW_TAIL } },
	},
	rival: {
		// the staff goes up (2), comes down (4) and the cape flares over the crouch (6), a snicker (8), the laugh (10-12)
		cut: {
			lead: 'S1:5 S2:13+14 S3:3',
			ready: 'W5:3 W3:4 S1:4 S2:12+14 S3:3',
			tail: 'S4:5 S5:5 S6:12 S7:6 S8:20 S9:4 S10:22 S11:6 S12:12 S13:6 S14:8',
			quick: {
				lead: 'S1:3 S2:7+8 S3:2',
				ready: 'W5:2 W3:2 S1:2 S2:7+8 S3:2',
				tail: 'S4:4 S5:3 S6:7 S7:4 S8:10 S9:3 S10:10 S13:4 S14:5',
			},
		},
		// hugs the staff (2), rises with it (3-6, up on the toes), swings it round (8-9) and LEVELS it at the board (10),
		// turns in the cape (12)
		jump: {
			lead: 'B1:4 B2:11+9 B3:3 B4:3 B5:4 B6:16 B7:6 B8:4 B9:3',
			ready: 'W5:3 W3:4 B2:11+9 B3:3 B4:3 B5:4 B6:16 B7:6 B8:4 B9:3',
			tail: 'B10:26 B11:8 B14:7 B15:10',
			quick: {
				lead: 'B1:2 B2:5+4 B3:2 B4:2 B5:3 B6:8 B7:3 B8:3 B9:2',
				ready: 'W5:2 W3:2 B2:5+4 B3:2 B4:2 B5:3 B6:8 B7:3 B8:3 B9:2',
				tail: 'B10:14 B11:5 B14:5 B15:5',
			},
		},
		// the staff at the board (10), then the bow nobody believes (21) and the laugh he cannot hold (25-26, twice)
		boast: {
			lead: 'B1:4 B2:11+9 B3:3 B4:3 B5:4 B6:16 B7:6 B8:4 B9:3',
			ready: 'W5:3 W3:4 B2:11+9 B3:3 B4:3 B5:4 B6:16 B7:6 B8:4 B9:3',
			tail: 'B10:16 B11:5 B20:7 B21:24 B22:6 B23:6 B24:6 B25:14 B26:7 B25:12 B26:7 B23:6 B27:8 B28:5 B29:5',
			quick: {
				lead: 'B1:2 B2:5+4 B3:2 B4:2 B5:3 B6:8 B7:3 B8:3 B9:2',
				ready: 'W5:2 W3:2 B2:5+4 B3:2 B4:2 B5:3 B6:8 B7:3 B8:3 B9:2',
				tail: 'B10:9 B11:3 B20:4 B21:11 B22:4 B24:4 B25:9 B26:5 B23:3 B27:4 B28:3 B29:3',
			},
		},
		charge: {
			lead: 'B1:3 B2:9+10 B8:3 B9:3',
			ready: 'W5:3 W3:3 B2:9+10 B8:3 B9:3',
			tail: 'B10:32 B11:6 B15:7',
			quick: { lead: 'B1:2 B2:4+5 B8:2 B9:2', ready: 'W5:2 B2:4+5 B8:2 B9:2', tail: 'B10:16 B11:4 B15:4' },
		},
		startle: STARTLE,
		// wraps himself in (17), up goes the cape (18), only the eyes over it (19), and a look round it (18) before it falls
		dread: {
			lead: 'B16:4 B17:8+10 B18:4',
			tail: 'B19:34 B18:10 B19:16 B18:5 B17:7 B16:5',
			quick: { lead: 'B16:2 B17:4+5 B18:2', tail: 'B19:18 B18:5 B17:4 B16:3' },
		},
		// the shock with his hair on end (4), stamps twice (6-7), then hangs his head (9)
		fume: {
			lead: 'L1:3 L2:8+10 L3:3',
			tail: 'L4:24 L5:9 L6:7 L7:5 L6:6 L7:6 L5:5 L8:6 L9:26 L8:6 G10:6',
			quick: { lead: 'L1:2 L2:4+5 L3:2', tail: 'L4:13 L5:5 L6:4 L7:4 L8:4 L9:10 L8:3 G10:3' },
		},
		scoff: {
			lead: 'S7:6',
			tail: 'S8:28 S7:5 S8:10 S7:5 S14:7',
			quick: { lead: 'S7:3', tail: 'S8:14 S7:3 S14:3' },
		},
		busy: {
			lead: 'G10:5 G5:6',
			tail: 'G6:22 G7:7 G8:13 G7:6 G8:16 G9:6 G10:6',
			quick: { lead: 'G10:5 G5:6', tail: 'G6:22 G7:7 G8:13 G7:6 G8:16 G9:6 G10:6' },
		},
		watch: WATCH,
		sigh: { lead: SIGH_LEAD, tail: SIGH_TAIL, quick: SIGH_QUICK },
		show: { lead: SHOW_LEAD, tail: SHOW_TAIL, quick: { lead: SHOW_LEAD, tail: SHOW_TAIL } },
	},
};

/** breathing on the ready pose while the reels run */
// (2027-01-01: one drawing, and 40 made from it, design/build_cast_flow.py: the breath and two gusts over two seconds)
const READY_LOOP = cels('W8:120');
/**
 * standing (design/build_cast_idle.py): drawing 0 the figure at rest, 1-24 one gust through the cape, the plume and the
 * hair with one breath under it, 25-26 the blink, drawn on 18 and 19. Two gusts, the second with the blink.
 */
const IDLE_SWAY = Array.from({ length: 24 }, (_, i) => `R${i + 1}:5`);
export const IDLE_CELS = [...IDLE_SWAY, ...IDLE_SWAY.map((cel, i) => (i === 18 ? 'R25:5' : i === 19 ? 'R26:6' : cel))];
const IDLE_LOOP = cels(IDLE_CELS.join(' '));
/** a little turn plays once every so many idle cycles, the two of them in turn */
const SHOW_EVERY = 2;
const TURNS: Exclude<CastAct, 'rest'>[] = ['show', 'busy'];

// ── ways out: from a drawing back to standing, without the drawings already passed ──
const WATCH_OUT = { 1: '', 2: 'W1:4', 3: 'W2:4 W1:4', 4: 'W3:3 W2:4 W1:4', 5: 'W3:3 W2:4 W1:4', 6: 'W5:3 W3:3 W2:4 W1:4', 7: 'W5:3 W3:3 W2:4 W1:4', 8: 'W5:3 W3:3 W2:4 W1:4', 9: 'W5:3 W3:3 W2:4 W1:4', 10: 'W5:3 W3:3 W2:4 W1:4', 11: 'W5:3 W3:3 W2:4 W1:4' };
const LOSE_OUT = { 1: '', 2: 'L1', 3: 'L2 L1', 4: 'L3 L1', 5: 'L6', 6: '', 7: 'L6', 8: 'L7 L6', 9: 'L8 L7 L6', 10: 'G2:4 G4 G5 G10', 11: 'G2:4 G4 G5 G10', 12: 'G2:4 G4 G5 G10', 13: 'G2:4 G4 G5 G10', 14: 'G2:4 G4 G5 G10' };
const GETUP_OUT = { 1: 'G2 G4 G5 G10', 2: 'G4 G5 G10', 3: 'G4 G5 G10', 4: 'G5 G10', 5: 'G10', 6: 'G7 G10', 7: 'G10', 8: 'G10', 9: 'G10', 10: '', 11: '' };
const EXITS: Record<CastWho, Partial<Record<CastSheet, Record<number, string>>>> = {
	driver: {
		small: { 1: '', 2: 'S1', 3: 'S1', 4: 'S3 S1', 5: 'S3 S1', 6: 'S5 S3 S1', 7: 'S8:4 S9 S14', 8: 'S9 S14', 9: 'S14', 10: 'S13 S14', 11: 'S13 S14', 12: 'S13 S14', 13: 'S14', 14: '' },
		celebrate: { 1: '', 2: 'B1', 3: 'B1', 4: 'B7:3 B8:5 B3 B1', 5: 'B7:4 B8:5 B3 B1', 6: 'B7:5 B8:5 B3 B1', 7: 'B8:5 B3 B1', 8: 'B3 B1', 9: 'B3 B1', 10: 'B15 B3 B1', 11: 'B14 B3 B1', 12: 'B13 B14 B3 B1', 13: 'B14 B3 B1', 14: 'B3 B1', 15: 'B3 B1', 16: 'B28 B29', 17: 'B16 B28 B29', 18: 'B17 B16 B29', 19: 'B18 B16 B29', 20: 'B22 B23 B27 B29', 21: 'B22 B23 B27 B29', 22: 'B23 B27 B29', 23: 'B24 B27 B29', 24: 'B27 B29', 25: 'B24 B27 B29', 26: 'B27 B29', 27: 'B28 B29', 28: 'B29', 29: '' },
		watch: WATCH_OUT,
		lose: LOSE_OUT,
		getup: GETUP_OUT,
		// the sword is in the air from 3 to 9: he has to catch it first
		flourish: { 1: '', 2: 'F1', 3: 'F9 F10:4 F12 F14', 4: 'F9 F10:4 F12 F14', 5: 'F8 F9 F10:4 F12 F14', 6: 'F7 F8 F9 F10:4 F12 F14', 7: 'F8 F9 F10:4 F12 F14', 8: 'F9 F10:4 F12 F14', 9: 'F10:4 F12 F14', 10: 'F11 F12 F14', 11: 'F12 F14', 12: 'F13 F14', 13: 'F14', 14: '' },
	},
	rival: {
		small: { 1: '', 2: 'S1', 3: 'S4 S5 S14', 4: 'S5 S14', 5: 'S14', 6: 'S5 S14', 7: 'S14', 8: 'S7 S14', 9: 'S14', 10: 'S9 S14', 11: 'S13 S14', 12: 'S13 S14', 13: 'S14', 14: '' },
		celebrate: { 1: '', 2: 'B1', 3: 'B1', 4: 'B3 B1', 5: 'B4 B3 B1', 6: 'B5 B3 B1', 7: 'B5 B3 B1', 8: 'B9 B10 B15', 9: 'B10 B15', 10: 'B11 B15', 11: 'B15', 12: 'B14 B15', 13: 'B14 B15', 14: 'B15', 15: '', 16: '', 17: 'B16', 18: 'B17 B16', 19: 'B18 B17 B16', 20: 'B27 B29', 21: 'B22 B27 B29', 22: 'B27 B29', 23: 'B27 B29', 24: 'B23 B27 B29', 25: 'B26 B23 B27 B29', 26: 'B23 B27 B29', 27: 'B28 B29', 28: 'B29', 29: '' },
		watch: WATCH_OUT,
		// (6 and 7: the foot is off the floor)
		lose: { ...LOSE_OUT, 5: 'G10', 6: 'L7 L8 G10', 7: 'L8 G10', 8: 'G10', 9: 'L8 G10' },
		getup: GETUP_OUT,
		// the orb is in the air from 3 to 7
		flourish: { 1: '', 2: 'F12 F14', 3: 'F8 F10 F12 F14', 4: 'F7 F8 F10 F12 F14', 5: 'F7 F8 F10 F12 F14', 6: 'F7 F8 F10 F12 F14', 7: 'F8 F10 F12 F14', 8: 'F10 F12 F14', 9: 'F10 F12 F14', 10: 'F12 F14', 11: 'F12 F14', 12: 'F13 F14', 13: 'F14', 14: '' },
	},
};

// ── ways on: from a drawing straight into the next act. [cels on the way, how many cels of the lead they replace] ──
type Link = readonly [way: string, skip: number];
const LINKS: Record<CastWho, Partial<Record<CastAct, Partial<Record<CastSheet, Record<number, Link>>>>>> = {
	driver: {
		// out of the stroke into the leap; out of one leap into the next
		jump: {
			small: { 7: ['S8:4 S9:4', 0], 8: ['S9:4', 0], 9: ['', 0], 10: ['S13:4', 0], 11: ['S13:4', 0], 12: ['S13:4', 0] },
			celebrate: { 8: ['B9:4', 1], 9: ['', 1], 10: ['B9:4', 1], 11: ['B14:3', 1], 12: ['B13:4', 1], 13: ['', 1], 14: ['', 1], 15: ['', 1], 19: ['B22:3 B23:2', 1], 20: ['B22:3 B23:2', 1], 21: ['B22:3 B23:2', 1], 22: ['B23:3', 1] },
		},
		cut: { small: { 8: ['S9:4', 0], 9: ['', 0], 10: ['S13:4', 0], 11: ['S13:4', 0], 12: ['S13:4', 0] } },
	},
	rival: {
		// the crouch after the slam is already the crouch of the big one
		jump: {
			small: { 3: ['S4:4 S5:4 S6:6', 1], 4: ['S5:4 S6:6', 1], 5: ['S6:6', 1], 6: ['', 1] },
			// (17 he is in a crouch already, the staff to his chest)
			celebrate: { 10: ['B11:4 B15:4', 0], 11: ['B15:4', 0], 17: ['', 1], 18: ['B17:3', 1], 19: ['B18:2 B17:2', 1] },
		},
	},
};

// the other big reaction begins like the first
for (const who of ['driver', 'rival'] as const) LINKS[who].boast = LINKS[who].jump;

// ── the drawn height of the feet, art px, and how high the leap carries them ──
const FEET: Record<CastWho, Record<number, number>> = {
	driver: { 4: 0, 5: 14, 6: 28, 7: 14 },
	rival: { 5: 0, 6: 4, 7: 0 },
};
const LEAP: Record<CastWho, { from: number; to: number; height: number }> = {
	driver: { from: 4, to: 7, height: 31 },
	rival: { from: 5, to: 7, height: 5 },
};

// ── what a drawn moment does ────────────────────────────────────────────────
export type CastSound = {
	name:
		| 'cast_swing' | 'cast_jump' | 'cast_cheer' | 'cast_land' | 'cast_clang' | 'cast_pump' | 'cast_ready' | 'cast_nod'
		| 'cast_kneel' | 'cast_toss' | 'cast_catch' | 'cast_staff' | 'cast_magic'
		| 'sword_cut' | 'sword_draw' | 'duel_fall' | 'duel_flash';
	volume: number;
	/** seconds the sample needs before its own blow: it starts this much ahead of the drawing */
	lead?: number;
	/** seconds after the drawing */
	delay?: number;
	rate?: number;
};
/** x, y in art px from the foot anchor, the figure facing left as drawn */
export type CastFx = { kind: 'sparks' | 'guard' | 'contact'; x: number; y: number };
export type CastMoment = { sounds?: CastSound[]; fx?: CastFx[]; /** the body comes down: squash, dust, 0..1 */ land?: number };

/** the heave in cast_swing.wav before the blade passes (loot_knight_rhythm.py SLASH_AT) */
const HEAVE_S = 0.13;

const MOMENTS: Record<CastWho, Partial<Record<CastAct, Partial<Record<CastSheet, Record<number, CastMoment>>>>>> = {
	driver: {
		watch: {
			watch: {
				2: { sounds: [{ name: 'cast_ready', volume: 0.5 }] },
				4: { sounds: [{ name: 'cast_nod', volume: 0.38 }], land: 0.35, fx: [{ kind: 'guard', x: 21, y: -73 }] },
			},
		},
		cut: {
			small: {
				// (12-19: no slash fx here: the crescent that leaves the blade is WinLines')
				8: { sounds: [{ name: 'cast_swing', volume: 0.62, lead: HEAVE_S }, { name: 'sword_cut', volume: 0.36 }] },
				10: {
					sounds: [{ name: 'cast_pump', volume: 0.66 }, { name: 'sword_cut', volume: 0.14, delay: 0.02, rate: 1.5 }],
					land: 0.5,
					fx: [{ kind: 'sparks', x: 20, y: -70 }],
				},
			},
		},
		jump: {
			celebrate: {
				4: { sounds: [{ name: 'cast_jump', volume: 0.7 }, { name: 'sword_draw', volume: 0.22 }] },
				6: { sounds: [{ name: 'cast_cheer', volume: 0.72 }] },
				8: {
					sounds: [
						{ name: 'cast_land', volume: 1 },
						{ name: 'duel_fall', volume: 0.55 },
						{ name: 'duel_flash', volume: 0.3, delay: 0.02 },
					],
					land: 1,
				},
				10: {
					sounds: [{ name: 'cast_pump', volume: 0.72 }],
					fx: [{ kind: 'sparks', x: 22, y: -82 }, { kind: 'contact', x: 22, y: -82 }],
				},
				12: {
					sounds: [{ name: 'cast_swing', volume: 0.5, lead: HEAVE_S }, { name: 'sword_cut', volume: 0.28 }],
				},
			},
		},
		charge: {
			celebrate: {
				17: { sounds: [{ name: 'sword_draw', volume: 0.3 }] },
				20: {
					sounds: [{ name: 'cast_cheer', volume: 0.6 }, { name: 'cast_swing', volume: 0.5, lead: HEAVE_S }, { name: 'sword_cut', volume: 0.3 }],
					land: 0.5,
				},
			},
		},
		startle: {
			lose: { 4: { sounds: [{ name: 'cast_nod', volume: 0.6 }, { name: 'duel_flash', volume: 0.18 }], land: 0.35 } },
			watch: { 4: { sounds: [{ name: 'cast_ready', volume: 0.5 }], fx: [{ kind: 'guard', x: 21, y: -73 }] } },
		},
		dread: { lose: { 4: { sounds: [{ name: 'cast_nod', volume: 0.55 }], land: 0.3 } } },
		fume: { lose: { 4: { sounds: [{ name: 'cast_nod', volume: 0.55 }], land: 0.3 } } },
		scoff: { lose: { 7: { sounds: [{ name: 'cast_nod', volume: 0.26 }] } } },
		busy: { celebrate: { 23: { sounds: [{ name: 'sword_draw', volume: 0.2 }] }, 25: { sounds: [{ name: 'cast_ready', volume: 0.26 }] } } },
		sigh: {
			lose: {
				4: { sounds: [{ name: 'cast_nod', volume: 0.5 }] },
				10: { sounds: [{ name: 'cast_kneel', volume: 0.86 }, { name: 'duel_fall', volume: 0.3 }], land: 0.7 },
			},
			getup: {
				4: { sounds: [{ name: 'cast_nod', volume: 0.38 }] },
				6: { sounds: [{ name: 'cast_ready', volume: 0.55 }] },
				8: {
					sounds: [{ name: 'cast_clang', volume: 0.55 }, { name: 'sword_cut', volume: 0.2, rate: 1.35 }],
					fx: [{ kind: 'sparks', x: 18, y: -62 }],
				},
			},
		},
		show: {
			flourish: { 3: { sounds: [{ name: 'cast_toss', volume: 0.4 }] }, 10: { sounds: [{ name: 'cast_catch', volume: 0.52 }] } },
		},
	},
	rival: {
		watch: {
			watch: {
				2: { sounds: [{ name: 'cast_nod', volume: 0.34 }] },
				5: { sounds: [{ name: 'cast_staff', volume: 0.46 }], land: 0.3 },
			},
		},
		cut: {
			small: {
				2: { sounds: [{ name: 'cast_toss', volume: 0.42 }] },
				4: {
					sounds: [
						{ name: 'cast_staff', volume: 0.95 },
						{ name: 'duel_fall', volume: 0.36 },
						{ name: 'cast_magic', volume: 0.5, delay: 0.03 },
					],
					land: 0.75,
				},
				10: { sounds: [{ name: 'cast_nod', volume: 0.36 }] },
			},
		},
		jump: {
			celebrate: {
				3: { sounds: [{ name: 'cast_toss', volume: 0.5 }] },
				6: { sounds: [{ name: 'cast_magic', volume: 0.62 }] },
				8: { sounds: [{ name: 'cast_jump', volume: 0.42 }], land: 0.35 },
				10: { sounds: [{ name: 'cast_staff', volume: 0.7 }, { name: 'cast_magic', volume: 0.72 }, { name: 'duel_flash', volume: 0.3 }] },
			},
		},
		charge: {
			celebrate: {
				2: { sounds: [{ name: 'cast_toss', volume: 0.36 }] },
				10: { sounds: [{ name: 'cast_staff', volume: 0.6 }, { name: 'cast_magic', volume: 0.5 }], land: 0.35 },
			},
		},
		startle: {
			lose: { 4: { sounds: [{ name: 'cast_nod', volume: 0.6 }], land: 0.35 } },
			watch: { 5: { sounds: [{ name: 'cast_staff', volume: 0.42 }], land: 0.3 } },
		},
		dread: { celebrate: { 17: { sounds: [{ name: 'cast_nod', volume: 0.4 }] }, 19: { sounds: [{ name: 'cast_toss', volume: 0.5 }] } } },
		fume: {
			lose: {
				4: { sounds: [{ name: 'cast_magic', volume: 0.5 }, { name: 'duel_fall', volume: 0.3 }], land: 0.5 },
				7: { sounds: [{ name: 'cast_land', volume: 0.55 }], land: 0.55 },
				9: { sounds: [{ name: 'cast_nod', volume: 0.3 }] },
			},
		},
		scoff: { small: { 8: { sounds: [{ name: 'cast_nod', volume: 0.3 }] } } },
		busy: { getup: { 6: { sounds: [{ name: 'cast_catch', volume: 0.24 }] }, 8: { sounds: [{ name: 'cast_toss', volume: 0.18 }] } } },
		sigh: {
			lose: {
				4: { sounds: [{ name: 'cast_nod', volume: 0.5 }] },
				10: { sounds: [{ name: 'cast_kneel', volume: 0.8 }, { name: 'duel_fall', volume: 0.4 }], land: 0.85 },
			},
			getup: { 4: { sounds: [{ name: 'cast_staff', volume: 0.4 }] }, 8: { sounds: [{ name: 'cast_toss', volume: 0.36 }] } },
		},
		show: {
			flourish: {
				3: { sounds: [{ name: 'cast_toss', volume: 0.4 }] },
				8: { sounds: [{ name: 'cast_catch', volume: 0.42 }] },
				12: { sounds: [{ name: 'cast_magic', volume: 0.3 }] },
			},
		},
	},
};
// the second big reaction: the first one's leap / staff, and what it adds
MOMENTS.driver.boast = {
	celebrate: {
		...Object.fromEntries([4, 6, 8].map((drawing) => [drawing, MOMENTS.driver.jump!.celebrate![drawing]])),
		...MOMENTS.driver.charge!.celebrate,
		25: { sounds: [{ name: 'cast_ready', volume: 0.5 }, { name: 'sword_cut', volume: 0.14, rate: 1.5 }] },
	},
};
MOMENTS.rival.boast = {
	celebrate: {
		...Object.fromEntries([3, 6, 8, 10].map((drawing) => [drawing, MOMENTS.rival.jump!.celebrate![drawing]])),
		21: { sounds: [{ name: 'cast_toss', volume: 0.4 }] },
		25: { sounds: [{ name: 'cast_nod', volume: 0.4 }] },
	},
};
/** on the way out only a landing still happens */
const EXIT_MOMENTS: Partial<Record<CastWho, Partial<Record<CastSheet, Record<number, CastMoment>>>>> = {
	driver: { celebrate: { 8: { sounds: [{ name: 'cast_land', volume: 0.6 }], land: 0.6 } } },
};

/** where the win lines' crescent leaves the figure on the cut's key drawing, art px from the foot anchor, facing left */
export const CAST_HAND: Record<CastWho, { x: number; y: number }> = { driver: { x: -43, y: -46 }, rival: { x: -24, y: -108 } };

// ── the player ──────────────────────────────────────────────────────────────
type Played = Cel & { start: number; own: boolean; act: CastAct };
export type CastView = { sheet: CastSheet; drawing: number; dx: number; dy: number; /** feet above the ground, art px */ height: number; /** ms the drawing has been up (ready loop: ms into the loop) */ held: number };
type Pose = { sheet: CastSheet; drawing: number };

const STANDING: Pose = { sheet: 'idle', drawing: 0 };
const total = (list: readonly { frames: number }[]) => list.reduce((sum, cel) => sum + cel.frames, 0);
const smooth = (p: number) => p * p * (3 - 2 * p);

const exitOf = (who: CastWho, pose: Pose, frames: number) => cels(EXITS[who][pose.sheet]?.[pose.drawing] ?? '', frames);

/** the cels from `pose` to the act's key (exclusive) */
export const approach = (who: CastWho, act: Exclude<CastAct, 'rest'>, pose: Pose, quick: boolean): { cels: Cel[]; exit: number } => {
	const table = ACTS[who][act];
	const reading = quick ? table.quick : table;
	const lead = cels(reading.lead);
	if (pose.sheet === 'idle') return { cels: lead, exit: 0 };
	const link = LINKS[who][act]?.[pose.sheet]?.[pose.drawing];
	if (link) {
		const way = cels(link[0]);
		return { cels: [...way, ...lead.slice(link[1])], exit: way.length };
	}
	if (pose.sheet === 'watch' && pose.drawing >= 2) {
		// already going the same way (or turning round on the way out): carry on from here
		if (act === 'watch') {
			const whole = [...lead, ...cels(reading.tail)];
			const here = whole.findIndex((cel) => cel.sheet === 'watch' && cel.drawing === pose.drawing);
			if (here >= 0 && here < lead.length) return { cels: lead.slice(here + 1), exit: 0 };
		}
		if (reading.ready) {
			const ready = cels(reading.ready);
			const passed = ready.findIndex((cel) => cel.sheet === pose.sheet && cel.drawing === pose.drawing);
			return { cels: ready.slice(passed + 1), exit: 0 };
		}
		// the shock of a lost tease starts from the ready stance as it is
		if (act === 'sigh' || act === 'startle' || act === 'dread' || act === 'fume') {
			if (lead[0].sheet === 'lose') return { cels: lead, exit: 0 };
		}
	}
	const way = exitOf(who, pose, quick ? 2 : 3);
	return { cels: [...way, ...lead], exit: way.length };
};

export type CastPlayer = ReturnType<typeof createCastPlayer>;

export const createCastPlayer = (who: CastWho, now: number, options: { again?: () => number | undefined; show?: boolean } = {}) => {
	let run: Played[] = [];
	let runEnd = now;
	/** the run was cut short for the act that follows: until it begins, the last cel stands */
	let handover = false;
	/** what the figure does when nothing is playing: stands, or breathes on the ready pose */
	let after: 'rest' | 'ready' = 'rest';
	let queue: CastCueSpec[] = [];
	let lastAct: CastCueSpec | undefined;
	let lastTick = now;
	/** the sideways offset the run started from */
	let dx0 = 0;
	/** time off the ground: a whole leap (a parabola), or the fall that is left of one that was cut into (`falling`) */
	let leaps: { from: number; to: number; height: number; falling: boolean }[] = [];
	/** cels whose moment has been handed out: sounds go ahead of time (scheduled), the rest on the drawing */
	let heard = 0;
	let seen = 0;
	let keyAt: number | undefined;
	let keyIndex = 0;
	/** when the key was laid out to begin: it may have been cut off the run since (handOver) */
	let keyStart = 0;
	/** which of the two little turns comes next */
	let turn = 0;
	/** counts the acts begun */
	let serial = 0;

	const loopPose = (loop: readonly Cel[], since: number): Pose => {
		let left = (since / FRAME_MS) % total(loop);
		for (const cel of loop) {
			if (left < cel.frames) return cel;
			left -= cel.frames;
		}
		return loop[0];
	};
	const indexAt = (at: number) => {
		if (!run.length) return -1;
		if (at >= runEnd) return handover ? run.length - 1 : -1;
		let i = run.length - 1;
		while (i > 0 && run[i].start > at) i--;
		return i;
	};
	const poseAt = (at: number): Pose => {
		const i = indexAt(at);
		if (i >= 0) return run[i];
		return loopPose(after === 'ready' ? READY_LOOP : IDLE_LOOP, Math.max(0, at - runEnd));
	};
	const leapAt = (at: number) => leaps.find((leap) => at >= leap.from && at < leap.to);
	const heightAt = (at: number): number => {
		const leap = leapAt(at);
		if (!leap) return 0;
		const p = (at - leap.from) / (leap.to - leap.from);
		return leap.falling ? leap.height * (1 - p * p) : 4 * leap.height * p * (1 - p);
	};
	const dxAt = (at: number): number => {
		const i = indexAt(at);
		if (i < 0) return 0;
		const from = i > 0 ? run[i - 1].dx : dx0;
		const p = Math.min(1, Math.max(0, (at - run[i].start) / (run[i].frames * FRAME_MS)));
		return from + (run[i].dx - from) * smooth(p);
	};

	/** spare frames go to the holds that can take them, the longest first; missing ones come out of the longest holds */
	const fit = (lead: Cel[], frames: number) => {
		let spare = Math.floor(frames) - total(lead);
		while (spare > 0) {
			const room = lead.filter((cel) => cel.give > 0).sort((a, b) => b.give - a.give)[0];
			if (!room) break;
			room.frames += 1;
			room.give -= 1;
			spare -= 1;
		}
		// (off the ground a cel keeps four frames: a body cannot fall faster because the next act is waiting)
		const floor = (cel: Cel) => (cel.sheet === 'celebrate' && cel.drawing > LEAP[who].from && cel.drawing <= LEAP[who].to ? 4 : 2);
		while (spare < 0) {
			const longest = lead.filter((cel) => cel.frames > floor(cel)).sort((a, b) => b.frames - a.frames)[0];
			if (!longest) break;
			longest.frames -= 1;
			spare += 1;
		}
		return lead;
	};

	const slackOf = (list: readonly Cel[]) => list.reduce((sum, cel) => sum + cel.give, 0);
	/** frames the act needs from `pose`, and how many more its holds could take */
	const needFrom = (cue: CastCueSpec, pose: Pose) => {
		if (cue.act === 'rest') return { lead: 0, slack: 0 };
		const plan = approach(who, cue.act, pose, !!cue.quick).cels;
		return { lead: total(plan), slack: slackOf(plan) };
	};

	/**
	 * Two acts in a row (the stroke, then the leap that lands on the amount) are laid out together: the first one is
	 * left at the last cel, from cel `first` on, from which the second still gets its full wind-up, and that cel takes
	 * the frames left over.
	 */
	const handOver = (next: CastCueSpec, first: number, now?: number) => {
		if (next.at === undefined) return;
		for (let i = run.length - 1; i >= first; i--) {
			const end = run[i].start + run[i].frames * FRAME_MS;
			const { lead, slack } = needFrom(next, run[i]);
			const spare = (next.at - end) / FRAME_MS - lead;
			if (spare < 0 && i > first) continue;
			// too late even so: the long hold that is on screen gives way
			if (spare < 0 && now !== undefined) {
				const shown = Math.ceil((now - run[i].start) / FRAME_MS) + 1;
				run = run.slice(0, i + 1);
				run[i] = { ...run[i], frames: Math.max(2, Math.min(run[i].frames, shown), run[i].frames + Math.floor(spare)) };
				runEnd = run[i].start + run[i].frames * FRAME_MS;
				handover = true;
				return;
			}
			// it plays out by itself, and the next act waits for its moment standing
			if (i === run.length - 1 && spare >= 0) return;
			run = run.slice(0, i + 1);
			run[i] = { ...run[i], frames: run[i].frames + Math.max(0, Math.floor(spare - slack)) };
			runEnd = run[i].start + run[i].frames * FRAME_MS;
			handover = true;
			return;
		}
	};

	const begin = (cue: CastCueSpec, at: number) => {
		const pose = poseAt(at);
		const height = heightAt(at);
		const dx = dxAt(at);
		const quick = !!cue.quick;
		const need = cue.at === undefined ? undefined : (cue.at - at) / FRAME_MS;
		let way: Cel[];
		let exit: number;
		let tail: Cel[] = [];
		if (cue.act === 'rest') {
			way = exitOf(who, pose, quick ? 2 : 4);
			exit = way.length;
		} else {
			let plan = approach(who, cue.act, pose, quick);
			// no time for the full wind-up: the quick one, then whatever its holds can spare
			if (need !== undefined && !quick && total(plan.cels) > need + 1) plan = approach(who, cue.act, pose, true);
			way = need === undefined ? plan.cels : fit(plan.cels, need);
			exit = plan.exit;
			const table = ACTS[who][cue.act];
			tail = cels((quick ? table.quick : table).tail);
		}
		// The key lands on its appointment and everything else is whole frames before and after it. The run is moved by
		// at most half a frame, so that no cel ends right on a display frame (there a hold would come out one frame long
		// or short by turns).
		const ideal = need === undefined ? at : cue.at! - total(way) * FRAME_MS - FRAME_MS / 2;
		const start = Math.max(at - FRAME_MS, ideal);
		const phase = (((start - lastTick) % FRAME_MS) + FRAME_MS) % FRAME_MS;
		let clock = start - phase + FRAME_MS / 2;
		if (clock > at && need === undefined) clock -= FRAME_MS;
		run = [...way, ...tail].map((cel, i) => {
			const played = { ...cel, start: clock, own: i >= exit && cue.act !== 'rest', act: cue.act };
			clock += cel.frames * FRAME_MS;
			return played;
		});
		runEnd = clock;
		serial += 1;
		handover = false;
		keyIndex = Math.min(way.length, Math.max(0, run.length - 1));
		keyStart = run[keyIndex]?.start ?? at;
		keyAt = cue.at !== undefined && run[keyIndex] && Math.abs(run[keyIndex].start - cue.at) < 2 * FRAME_MS ? cue.at : undefined;
		after = cue.act === 'watch' || cue.act === 'startle' ? 'ready' : 'rest';
		dx0 = dx;
		heard = 0;
		seen = 0;
		leaps = [];
		const { from, to, height: top } = LEAP[who];
		const endOf = (i: number) => run[i].start + run[i].frames * FRAME_MS;
		if (height > 0) {
			const land = run.findIndex((cel) => !cel.own && cel.sheet === 'celebrate' && cel.drawing === to);
			leaps.push({ from: at, to: land >= 0 ? endOf(land) : at + 4 * FRAME_MS, height, falling: true });
		}
		const up = run.findIndex((cel) => cel.own && cel.sheet === 'celebrate' && cel.drawing === from);
		const down = run.findIndex((cel, i) => i >= up && cel.own && cel.sheet === 'celebrate' && cel.drawing === to);
		if (up >= 0 && down >= up) leaps.push({ from: run[up].start, to: endOf(down), height: quick ? top * 0.86 : top, falling: false });
		if (cue.act !== 'rest' && cue.act !== 'watch' && !TURNS.includes(cue.act)) lastAct = cue;
		if (queue[0]) handOver(queue[0], keyIndex);
	};

	const pump = (at: number) => {
		while (queue.length) {
			const [cue] = queue;
			if (cue.at !== undefined) {
				// what is playing has been laid out with this act in mind (handOver)
				if (at < runEnd) return;
				const { lead, slack } = needFrom(cue, poseAt(at));
				if (!handover && at < cue.at - (lead + slack) * FRAME_MS) return;
			}
			queue = queue.slice(1);
			begin(cue, at);
		}
	};

	return {
		who,
		/** the acts to play from now on, in order; each after the first needs an `at` */
		cue(specs: CastCueSpec[], at = performance.now()) {
			const [first] = specs;
			if (!first) return;
			// already standing by: a second `watch` (the tease) changes nothing
			if (first.act === 'watch' && after === 'ready') return void (queue = specs.slice(1));
			// `rest` ends the watching; an act that is on its way down anyway is left to finish
			if (first.act === 'rest' && after === 'rest') return void (queue = specs.slice(1));
			queue = specs;
			handover = false;
			const playing = indexAt(at);
			if (playing >= 0) handOver(first, playing, at);
			pump(at);
		},
		/** ms from now to the act's key if it were cued now */
		leadMs: (act: Exclude<CastAct, 'rest'>, at = performance.now(), quick = false) => needFrom({ act, quick }, poseAt(at)).lead * FRAME_MS,
		/** the picture at `at`, with what sounds and what happens on it since the last tick */
		tick(at: number): CastView & { sounds: (CastSound & { at: number })[]; moments: (CastMoment & { key: boolean })[]; act: CastAct | null } {
			pump(at);
			// once in a while, the little show
			if (options.show && !queue.length && after === 'rest' && at >= runEnd + total(IDLE_LOOP) * SHOW_EVERY * FRAME_MS) begin({ act: TURNS[turn++ % TURNS.length] }, at);
			// a card's figure repeats its act, its key on a beat again
			const again = options.again?.();
			if (again !== undefined && lastAct && !queue.length && after === 'rest' && at >= runEnd + again * 1000) {
				const lead = needFrom({ ...lastAct, at: undefined }, poseAt(at)).lead * FRAME_MS;
				begin({ ...lastAct, at: musicClock.next(lead + 2) }, at);
			}
			lastTick = at;
			const sounds: (CastSound & { at: number })[] = [];
			const moments: (CastMoment & { key: boolean })[] = [];
			const momentOf = (cel: Played) => {
				const table = cel.own ? MOMENTS[who][cel.act] : EXIT_MOMENTS[who];
				return table?.[cel.sheet]?.[cel.drawing];
			};
			// the ear's clock: the key exactly on its beat, the others where the eye will see them
			const beatOf = (i: number) => (keyAt !== undefined ? keyAt + run[i].start - keyStart : run[i].start + FRAME_MS / 2);
			while (heard < run.length) {
				const list = momentOf(run[heard])?.sounds ?? [];
				const first = Math.max(0, ...list.map((sound) => sound.lead ?? 0)) * 1000;
				const when = beatOf(heard);
				if (at < when - first - 34) break;
				// a tab that was hidden comes back far into the run: what is long over stays silent
				if (at < when + 120) for (const sound of list) sounds.push({ ...sound, at: when + ((sound.delay ?? 0) - (sound.lead ?? 0)) * 1000 });
				heard += 1;
			}
			while (seen < run.length && at >= run[seen].start) {
				const moment = momentOf(run[seen]);
				if (moment && (moment.land || moment.fx) && at < run[seen].start + 120) moments.push({ ...moment, key: seen === keyIndex });
				seen += 1;
			}
			const pose = poseAt(at);
			const height = heightAt(at);
			const drawn = pose.sheet === 'celebrate' ? (FEET[who][pose.drawing] ?? 0) : 0;
			const i = indexAt(at);
			return {
				sheet: pose.sheet,
				drawing: pose.drawing,
				dx: dxAt(at),
				dy: leapAt(at) ? drawn - height : 0,
				height,
				held: i >= 0 ? at - run[i].start : Math.max(0, at - runEnd),
				sounds,
				moments,
				act: i >= 0 ? run[i].act : null,
			};
		},
		/** the run as it was laid out (design/check_cast_acts.mjs) */
		inspect: () => ({ run, runEnd, keyIndex, keyAt, after, queue, handover, serial }),
	};
};

/** every act a figure can be asked for, for the gate */
export const CAST_ACTS = ACTS;
export const CAST_EXITS = EXITS;

/** ms the big reaction needs from standing to its key: a card that times its number's hit to it (FreeSpinIntro) */
export const jumpLeadMs = (who: CastWho, quick = false) => {
	const { jump } = ACTS[who];
	return total(cels((quick ? jump.quick : jump).lead)) * FRAME_MS;
};
