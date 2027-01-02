/**
 * What the two figures say, and when (2027-01-01, 使用者：「將人物接入語音 搭配不同事件有不同的台詞」).
 *
 * The game asks for a cue (`say`), not for a line. This decides whether anybody speaks: a line never talks over a more
 * important one, small remarks keep their distance, the same words do not come twice in a row, and turbo leaves only
 * the moments that matter. Sound.svelte plays the line, PixelFigure.svelte moves the mouth to it.
 *
 * The words are design/voice_lines.json. castVoices.ts holds the lines that are recorded (design/install_cast_voices.py
 * writes it): a cue without one is silence, never a missing file.
 *
 * Pure: loads in plain node (design/check_cast_voice.mjs plays it).
 */
import recorded from './castVoices.ts';
import type { CastWho } from './castActs.ts';

export type VoiceCue =
	| 'enter' | 'back' | 'cut' | 'leap' | 'haul' | 'dash' | 'duel' | 'duelWon' | 'duelLost' | 'tease' | 'teaseLost' | 'nothing'
	| 'gate' | 'gateLair' | 'door' | 'big' | 'super' | 'mega' | 'max' | 'idle'
	| 'greetDeep' | 'greetLair' | 'more' | 'slash' | 'leave';

/** who, cue, seconds, gain, and the mouth: 0 shut, 1 half open, 2 open, one figure for every MOUTH_MS */
export type VoiceLine = { who: CastWho; cue: VoiceCue; s: number; gain: number; mouth: string };
export const VOICE_LINES = recorded as unknown as Record<string, VoiceLine>;
export const MOUTH_MS = 50;

/**
 * rank    1 a remark, 2 what is going on, 3 a result, 4 a scene, 5 the end of everything. From 3 up a line may cut off
 *         one of its own rank or below; under that it waits for silence, and is dropped rather than late
 * rest    ms before the same cue is spoken again by the same figure
 * chance  how often it is taken up at all
 */
export const VOICE_CUES: Record<VoiceCue, { rank: 1 | 2 | 3 | 4 | 5; rest: number; chance: number }> = {
	enter: { rank: 3, rest: 0, chance: 1 },
	back: { rank: 3, rest: 0, chance: 1 },
	door: { rank: 3, rest: 0, chance: 1 },
	idle: { rank: 1, rest: 20000, chance: 1 },
	// the board
	cut: { rank: 1, rest: 9000, chance: 0.6 },
	leap: { rank: 2, rest: 8000, chance: 0.9 },
	haul: { rank: 3, rest: 0, chance: 1 },
	nothing: { rank: 1, rest: 50000, chance: 0.6 },
	tease: { rank: 2, rest: 20000, chance: 0.85 },
	teaseLost: { rank: 1, rest: 30000, chance: 0.7 },
	// the features
	dash: { rank: 2, rest: 12000, chance: 1 },
	duel: { rank: 2, rest: 5000, chance: 1 },
	duelWon: { rank: 3, rest: 0, chance: 1 },
	duelLost: { rank: 3, rest: 0, chance: 1 },
	gate: { rank: 4, rest: 0, chance: 1 },
	gateLair: { rank: 4, rest: 0, chance: 1 },
	greetDeep: { rank: 4, rest: 0, chance: 1 },
	greetLair: { rank: 4, rest: 0, chance: 1 },
	more: { rank: 3, rest: 0, chance: 1 },
	slash: { rank: 3, rest: 0, chance: 1 },
	leave: { rank: 4, rest: 0, chance: 1 },
	// the big win's levels
	big: { rank: 4, rest: 0, chance: 1 },
	super: { rank: 4, rest: 0, chance: 1 },
	mega: { rank: 4, rest: 0, chance: 1 },
	max: { rank: 5, rest: 0, chance: 1 },
};
/** silence before a line of rank 1 / 2; in turbo rank 1 is not spoken and rank 2 keeps the second distance */
const QUIET = { 1: 4500, 2: 700 } as const;
const QUIET_TURBO = 9000;

export type Spoken = { id: string; line: VoiceLine; at: number; end: number };

export const createVoiceDirector = (lines: Record<string, VoiceLine> = VOICE_LINES, random: () => number = Math.random) => {
	const pools = new Map<string, string[]>();
	for (const [id, line] of Object.entries(lines)) {
		const key = `${line.who}:${line.cue}`;
		pools.set(key, [...(pools.get(key) ?? []), id]);
	}
	/** what is left of each pool before it is mixed again */
	const bags = new Map<string, string[]>();
	const lastLine = new Map<string, string>();
	const lastTime = new Map<string, number>();
	let current: (Spoken & { rank: number }) | null = null;

	const draw = (key: string) => {
		let bag = bags.get(key) ?? [];
		if (!bag.length) {
			bag = [...pools.get(key)!];
			for (let i = bag.length - 1; i > 0; i--) {
				const j = Math.floor(random() * (i + 1));
				[bag[i], bag[j]] = [bag[j], bag[i]];
			}
			// (not the one that ended the last round)
			if (bag.length > 1 && bag[bag.length - 1] === lastLine.get(key)) bag.unshift(bag.pop()!);
		}
		const id = bag.pop()!;
		bags.set(key, bag);
		lastLine.set(key, id);
		return id;
	};

	return {
		/** the line to speak for this cue from `at` on, or null: nobody says anything */
		ask(cue: VoiceCue, who: CastWho, at: number, quick = false): Spoken | null {
			const key = `${who}:${cue}`;
			if (!pools.has(key)) return null;
			const { rank, rest, chance } = VOICE_CUES[cue];
			if (quick && rank < 2) return null;
			if (current && at < current.end && (rank < 3 || rank < current.rank)) return null;
			if (rank < 3 && current && at - current.end < (quick ? QUIET_TURBO : QUIET[rank as 1 | 2])) return null;
			if (at - (lastTime.get(key) ?? -Infinity) < rest) return null;
			if (chance < 1 && random() >= chance) return null;
			const id = draw(key);
			const line = lines[id];
			lastTime.set(key, at);
			current = { id, line, at, end: at + line.s * 1000, rank };
			return current;
		},
		/** the line was not played after all, or was cut off */
		drop: () => void (current = null),
	};
};

// ── the mouth ───────────────────────────────────────────────────────────────
let speaking: { who: CastWho; from: number; mouth: string } | null = null;
/** from `from` (performance.now()) this line is heard */
export const voiceOn = (who: CastWho, from: number, mouth: string) => void (speaking = { who, from, mouth });
export const voiceOff = () => void (speaking = null);
/** 0 shut, 1 half open, 2 open */
export const mouthOf = (who: CastWho, now: number): 0 | 1 | 2 => {
	if (!speaking || speaking.who !== who || now < speaking.from) return 0;
	return (Number(speaking.mouth[Math.floor((now - speaking.from) / MOUTH_MS)] ?? 0) || 0) as 0 | 1 | 2;
};
