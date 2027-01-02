/**
 * What the crew say, and when (lines: design/crew_lines.json, recordings: design/build_crew_voices.py).
 *
 * The game names a moment; this decides whether anybody speaks and which of the lines it is. Each moment goes through all
 * its lines before one comes back and never says the same one twice running. Small remarks keep their distance, so a long
 * run of spins is not a stream of chatter. Pure: design/check_crew_voices.mjs plays it in plain node.
 */
import { CREW_LINES } from './crewLines';
import type { HeroId } from './featureRules';

export type VoiceMoment = 'pick' | 'hit' | 'open' | 'cheer' | 'tease' | 'sigh' | 'big';

/**
 * rank   a line may cut off one of a lower rank, never an equal; rank 1 and 2 otherwise wait for silence or are dropped
 * rest   ms before the same moment is spoken again (turbo: the second figure)
 * lead   s the line waits, so that the sting or the breath it follows is heard first
 */
const MOMENTS: Record<VoiceMoment, { rank: 1 | 2 | 3 | 4; rest: [number, number]; lead: number }> = {
	hit: { rank: 1, rest: [7000, 14000], lead: 0 },
	sigh: { rank: 1, rest: [18000, 40000], lead: 0.35 },
	tease: { rank: 2, rest: [12000, 30000], lead: 0.2 },
	cheer: { rank: 3, rest: [2500, 6000], lead: 0 },
	big: { rank: 4, rest: [0, 0], lead: 0.5 },
	open: { rank: 4, rest: [0, 0], lead: 0 },
	pick: { rank: 4, rest: [0, 0], lead: 0 },
};
/** ms of silence a remark (rank 1, 2) leaves after the last line */
const BREATH = 900;

export type Spoken = { id: string; /** s from now */ lead: number; /** s */ length: number };

export const linesOf = (hero: HeroId, moment?: VoiceMoment) =>
	Object.keys(CREW_LINES).filter((id) => id.startsWith(moment ? `${hero}_${moment}_` : `${hero}_`));

export const createCrewVoice = (random: () => number = Math.random) => {
	const bags = new Map<string, string[]>();
	const last = new Map<string, string>();
	const spokenAt = new Map<VoiceMoment, number>();
	let until = -Infinity, rank = 0;

	const draw = (hero: HeroId, moment: VoiceMoment) => {
		const key = `${hero}_${moment}`;
		let bag = bags.get(key) ?? [];
		if (!bag.length) {
			bag = linesOf(hero, moment);
			for (let i = bag.length - 1; i > 0; i--) {
				const j = Math.floor(random() * (i + 1));
				[bag[i], bag[j]] = [bag[j], bag[i]];
			}
			if (bag.length > 1 && bag[bag.length - 1] === last.get(key)) bag.unshift(bag.pop()!);
		}
		const id = bag.pop();
		bags.set(key, bag);
		if (id) last.set(key, id);
		return id;
	};

	return (hero: HeroId, moment: VoiceMoment, now: number, turbo = false): Spoken | undefined => {
		const m = MOMENTS[moment];
		if (now < until ? m.rank <= rank || m.rank < 3 : m.rank < 3 && now < until + BREATH) return;
		if (now - (spokenAt.get(moment) ?? -Infinity) < m.rest[turbo ? 1 : 0]) return;
		const id = draw(hero, moment);
		if (!id) return;
		spokenAt.set(moment, now);
		rank = m.rank;
		until = now + (m.lead + CREW_LINES[id]) * 1000;
		return { id, lead: m.lead, length: CREW_LINES[id] };
	};
};
