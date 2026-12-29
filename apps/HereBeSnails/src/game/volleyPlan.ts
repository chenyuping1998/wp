import type { Position, SymbolName } from './types';

/**
 * What each group of a clearing does to the beast it is thrown at.
 *
 * The maths gives one entry per beast (`beastDamage`), whatever number of groups of its symbol there are. The show throws
 * them one by one, so the entry is shared out: every group takes one cell of health per symbol off what the ones before it
 * have left, and the beast falls, or a boss comes past a mark, at the group that does it. The numbers drawn add up to the
 * event's.
 *
 * No runtime imports: plain node loads this file (design/check_replay_order.mjs plays it over real books).
 */
export type Blow = {
	/** what is drawn: one cell of health per symbol, also those that were gone already */
	damage: number;
	/** the health it lands on, and what it leaves */
	from: number;
	hp: number;
	/** the beast lies there already: it is knocked about, and nothing happens a second time */
	lying: boolean;
	/** a small one goes down. It waits for the last group that is thrown at it */
	falls: boolean;
	/** a boss comes past this mark */
	mark: 1 | 2 | 3 | 4 | null;
	/** no other group of this clearing is thrown at it after this one */
	last: boolean;
};
type Group = { symbol: SymbolName; clusterSize: number; positions?: readonly Position[] };
type Hit = { slot: number; symbol: string; damage: number; hp: number };
type Rules = { perCell: number; stages: readonly { stage: 1 | 2 | 3 | 4; damage: number }[] };

/** one entry per group, in the order they are thrown; null where the book says nothing: that one was down before the clearing.
 *  `before`: the six as the clearing finds them */
export const planBlows = (groups: readonly Group[], hits: readonly Hit[], before: readonly { hp: number; maxHp: number }[], { perCell, stages }: Rules): (Blow | null)[] =>
	groups.map((group, n) => {
		const hit = hits.find(({ symbol }) => symbol === group.symbol);
		if (!hit) return null;
		const mine = (other: Group) => other.symbol === group.symbol;
		const told = groups.slice(0, n).filter(mine).reduce((sum, other) => sum + other.clusterSize * perCell, 0);
		const last = !groups.slice(n + 1).some(mine);
		const { hp: start, maxHp } = before[hit.slot];
		const from = Math.max(0, start - told);
		const damage = last ? hit.damage - told : group.clusterSize * perCell;
		const hp = last ? hit.hp : Math.max(0, from - damage);
		const boss = hit.slot >= 4;
		const passed = (left: number) => stages.findLast((stage) => maxHp - left >= stage.damage)?.stage ?? null;
		return { damage, from, hp, last, lying: boss && from === 0, falls: !boss && last && hp === 0, mark: boss && passed(hp) !== passed(from) ? passed(hp) : null };
	});

/** two blows that land in the same moment (turbo) are one: one number, one act */
export const oneBlow = (first: Blow, next: Blow): Blow => ({ ...next, damage: first.damage + next.damage, from: first.from, lying: first.lying, mark: next.mark ?? first.mark });
