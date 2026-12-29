import { HP_ART } from './artMetrics';
import { CAST_BEASTS, CAST_RIGS } from './castRigs';
import config from './config';
import { crownOf, healthLine, TALLY_SLIP, type Body, type PageLayout, type Rect } from './marginLayout';

/** What stands where in one beast's place (marginLayout's box), canvas px. Everything that aims at a beast asks here. */
export type BeastPlace = {
	/** the figure on its floor, `size` px high, `k` px to a unit of its rig */
	body: Body & { size: number };
	/** its middle: what is thrown at it goes there */
	heart: { x: number; y: number };
	/** what it is afraid of, at the left of the bar */
	badge: { x: number; y: number; size: number };
	bar: Rect;
	/** the part of the bar that the health fills */
	track: Rect;
	/** a boss's four marks on its upper edge: their size and middles, the first stage first. They leave the health under them free */
	pip: number;
	marks: { x: number; y: number }[];
	/** the health it has just lost: over its face, going up by `rise` while it is read, no wider than its place. When it falls
	 *  what it owes comes up under the number: that goes up by `over`, or away where there is no room for both (0) */
	lost: { x: number; y: number; size: number; rise: number; over: number; width: number };
	/** a boss: what its next mark pays, on a slip of its own over its crown; `size` of the letters, `least` where that is long.
	 *  null: too small to read */
	prize: { x: number; y: number; size: number; least: number; width: number } | null;
	/** the others: the strip with the health that is left, when that is little: at the end of the bar, over the health, and no
	 *  wider than the bar at the top of its swell. null: too small to read */
	flag: { x: number; y: number; size: number } | null;
	/** over it once it has fallen */
	token: { x: number; y: number; size: number };
	/** the top of its head: what it thinks grows out of it */
	head: { x: number; y: number };
};
/** the tops of their heads, by slot, units */
const HEADS = [[-150, 870], [-60, 760], [-200, 850], [-370, 700], [-120, 860], [-60, 900]] as const;

/** the tops of their faces, by slot, units */
const BROWS = [850, 760, 800, 780, 800, 850] as const;
/** where a boss's marks are on its health, of the whole of it */
const STAGES = config.feature.bossStages.map(({ damage }) => 1 - damage / Math.max(...config.feature.bossStages.map((stage) => stage.damage)));
/** marks: px they would have at the least; between them and the health under them */
const PIP = 9;
const CLEAR = 0.3;
/** digits: from their middle to their edge of parchment, of their size */
const INKED = 0.52;
/** a figure beside a beast is no smaller than this, px: 13, upright 12 */
const LEGIBLE = 13;
/** the slip of a boss's prize: as high as this times its letters */
export const SLIP = 1.15;
/** ... and it may hide the points of the crown: px */
const ON_CROWN = 2;
/** hp/low.webp: what the torn strip takes of its picture, the letters on it, and how far it swells */
const STRIP = { w: 0.975, h: 0.43 };
export const FLAG = { text: 0.36, swell: 0.06 };

/** `slot`'s place on this page. */
export const placeOn = (page: PageLayout, slot: number): BeastPlace => {
	const { tally } = page;
	const box = page.beasts[slot];
	const beside = !tally || tally.x > box.x + box.width || tally.x + tally.width < box.x || tally.y + tally.height < box.y;
	const under = beside ? box.y : tally.y + (tally.height * (1 + TALLY_SLIP)) / 2 + 1;
	// both bosses say what they pay, in the same letters, or neither does: the taller one has the less room
	const least = Math.min(...[4, 5].map((boss) => crownOf(page.bodies[boss], boss)));
	return beastPlace(box, page.bodies[slot], slot, { legible: page.kind === 'spread' ? LEGIBLE : LEGIBLE - 1, room: least - under });
};
/** Plain node loads this file (design/check_margin_layout.mjs) */
export const beastPlace = (box: Rect, body: Body, slot: number, { legible = LEGIBLE, room = 0 } = {}): BeastPlace => {
	const boss = slot >= 4;
	const art = boss ? HP_ART.boss : HP_ART.beast;
	const badge = healthLine(box);
	const barW = box.width * 0.96 - badge * 0.82;
	const barH = (barW * art.h) / art.w;
	/** from the top of the bar to the health in it */
	const into = (art.y0 * barH) / art.h;
	// as large as they may be: four of them side by side on the bar, the last one at its end, and between its health and the top of
	// its line
	const pip = boss ? Math.min(Math.max(PIP, barH * 0.62), barW / 4, (barW * art.x0 * 2) / art.w + 2, badge - barH + into - CLEAR) : 0;
	/** how far over the bar they go: half of them, if there is room for that */
	const over = Math.max(Math.min(pip / 2, badge - barH), pip + CLEAR - into);
	// in the middle of its line, or as much lower as the marks need to stay off the boss's feet
	const bar = { x: box.x + box.width * 0.02 + badge * 0.82, y: box.y + box.height - Math.max(barH, Math.min(badge / 2 + barH / 2, badge - over)), width: barW, height: barH };
	const { x, foot } = body;
	const size = 960 * body.k;
	const k = barW / art.w;
	const lying = -(CAST_RIGS[CAST_BEASTS[slot]].down?.[1] ?? 0);
	const token = size * 0.66;
	const track = { x: bar.x + art.x0 * k, y: bar.y + art.y0 * k, width: (art.x1 - art.x0) * k, height: (art.y1 - art.y0) * k };
	// from the empty end on, each where its stage is, or beside the one before it
	let taken = -Infinity;
	const marks = (boss ? [...STAGES].reverse() : []).map((share) => {
		taken = Math.max(track.x + track.width * share, taken + pip);
		return { x: taken, y: bar.y - over + pip / 2 };
	}).reverse();
	const digits = Math.max(15, size * 0.24);
	const lostY = foot - Math.max(size * 0.98, BROWS[slot] * body.k + digits * INKED);
	const rise = Math.max(0, Math.min(size * 0.1, lostY - digits * INKED - box.y));
	// not over the health in the row above
	const owes = { x, y: Math.max(foot - lying * body.k - token * 0.35, box.y + token * 0.55), size: token };
	/** the middle of the number when it has made room for that */
	const cleared = owes.y - token * 0.55 - digits * INKED;
	const crown = crownOf(body, slot) + ON_CROWN;
	const slip = Math.min(room + ON_CROWN, Math.max(legible, size * 0.17) * SLIP);
	const widest = 1 + FLAG.swell;
	const strip = Math.min(Math.max(badge * 1.1, legible / FLAG.text), bar.width / (STRIP.w * widest));
	return {
		body: { ...body, size },
		heart: { x, y: foot - size * 0.45 },
		badge: { x: box.x + box.width * 0.02 + badge / 2, y: box.y + box.height - badge / 2, size: badge },
		bar,
		track,
		pip,
		marks,
		lost: { x, y: lostY, size: digits, rise, over: cleared - digits * INKED >= box.y ? Math.max(rise, lostY - cleared) : 0, width: box.width * 1.02 },
		prize: boss && slip >= legible * SLIP ? { x, y: crown - slip / 2, size: slip / SLIP, least: legible, width: box.width } : null,
		flag: !boss && strip >= legible / FLAG.text ? { x: bar.x + bar.width - (strip * STRIP.w * widest) / 2, y: track.y - (strip * STRIP.h * widest) / 2, size: strip } : null,
		token: owes,
		head: { x: x + HEADS[slot][0] * body.k, y: foot - HEADS[slot][1] * body.k },
	};
};
