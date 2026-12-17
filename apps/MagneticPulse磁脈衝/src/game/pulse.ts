export type Cell = { reel: number; row: number };
export type Modifier = { kind: 'add' | 'multiply'; value: number };
export type PulseHit = Cell & { before?: Modifier; after: Modifier };
export type PulseDeposit = Cell & { modifier: Modifier; before: number; after: number };
export type PunchKind = 'echo' | 'arc' | 'overload';
export const PUNCH_NAMES: Record<PunchKind, readonly [string, string]> = {
 echo: ['Echo Punch', '回震拳'],
 arc: ['Arc Punch', '電弧拳'],
 overload: ['Overload Punch', '過載拳'],
};
export type PulseData = {
 punch?: PunchKind;
 trigger: Cell;
 intersection: Cell;
 warm: PulseHit[];
 cold: PulseHit[];
 deposits: PulseDeposit[];
 before: number;
 after: number;
};

export const cellKey = ({ reel, row }: Cell) => reel * 8 + row;
const countsForPulse = (name: string) => /^L[1-4]$/.test(name);
const distance = (from: Cell, to: Cell) => Math.abs(from.reel - to.reel) + Math.abs(from.row - to.row);
const nearest = <T extends Cell>(cells: T[], from: Cell) =>
 cells.sort((a, b) => distance(a, from) - distance(b, from) || cellKey(a) - cellKey(b))[0];

export function punchTarget({punch, intersection, cold}: PulseData): Cell | undefined {
 if (punch === 'echo') return intersection;
 if (punch === 'arc') return cold.find(hit => hit.reel !== intersection.reel);
 if (punch === 'overload') return nearest(cold.filter(hit => hit.after.kind === 'multiply'), intersection);
}

// Padded rows 0 and 6 are outside the playfield. Only low symbols conduct.
export function planPulse(
 board: { name: string }[][],
 intersection: Cell,
 before: number,
 added = 2,
 multiplied = 3,
 meterCap = Infinity,
 punch?: PunchKind,
): PulseData | undefined {
 const visible = board.flatMap((column, reel) =>
  column.slice(1, 6).map((symbol, i) => ({ reel, row: i + 1, name: symbol.name })),
 );
 const trigger = visible.find(cell => cell.name === 'P');
 const low = visible.filter(cell => countsForPulse(cell.name));
 if (!trigger || !low.some(cell => cellKey(cell) === cellKey(intersection))) return;

 const column = low.filter(cell => cell.reel === intersection.reel);
 const branch = punch === 'arc' ? nearest(low.filter(cell =>
  cell.reel !== intersection.reel && cell.row !== intersection.row), intersection) : undefined;
 const boosted = punch === 'overload' ? nearest(column.filter(cell => cell.row !== intersection.row), intersection) : undefined;
 const kind = (punch === 'arc' && !branch) || (punch === 'overload' && !boosted) ? undefined : punch;

 const position = ({ reel, row }: Cell): Cell => ({ reel, row });
 const warm = low.filter(cell => cell.row === intersection.row).map((cell): PulseHit => ({
  ...position(cell), after: { kind: 'add', value: added },
 }));
 const cold = column.map((cell): PulseHit => {
  if (cell.row === intersection.row) {
   return { ...position(cell), before: { kind: 'add', value: added }, after: { kind: 'add', value: added * (kind === 'echo' ? 3 : 2) } };
  }
  return { ...position(cell), after: { kind: 'multiply', value: multiplied + Number(cell === boosted) } };
 });
 if (branch) cold.push({ ...position(branch), after: { kind: 'multiply', value: multiplied } });

 const final = new Map(warm.map(hit => [cellKey(hit), hit]));
 for (const hit of cold) final.set(cellKey(hit), hit);
 const ordered = [...final.values()].sort((a, b) => Number(a.after.kind === 'multiply') - Number(b.after.kind === 'multiply'));
 let meter = before;
 const deposits = ordered.map((hit): PulseDeposit => {
  const previous = meter;
  const { kind, value } = hit.after;
  meter = Math.min(meterCap, kind === 'add' ? meter + value : meter * value);
  return { ...position(hit), modifier: hit.after, before: previous, after: meter };
 });
 return { ...(kind ? {punch: kind} : {}), trigger: position(trigger), intersection, warm, cold, deposits, before, after: meter };
}
