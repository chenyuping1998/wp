import { BEACON_RATE, ENERGY_RATE, SYMBOL_POINTS } from './math-config.js';

export const COLUMN_COUNT = 6;
export const ROW_COUNT = 4;
export const ENERGY_SYMBOL = 5;
export const BEACON_SYMBOL = 6;
export const WILD_SYMBOL = 7;
export const BONUS_SCANS = 7;
export const BONUS_BEACONS = 4;
export const MAX_LOCKS = 3;
export const MAX_FACTOR = 16;

export const symbols = [
  { name: 'Crystal Cluster', value: SYMBOL_POINTS[0], art: 'crystal' },
  { name: 'Sonar Coil', value: SYMBOL_POINTS[1], art: 'coil' },
  { name: 'Golden Shell', value: SYMBOL_POINTS[2], art: 'shell' },
  { name: 'Sample Capsule', value: SYMBOL_POINTS[3], art: 'capsule' },
  { name: 'Glow Coral', value: SYMBOL_POINTS[4], art: 'coral' },
  { name: 'Energy Cell', value: 0, art: 'energy', effect: 'Fires the blasters' },
  { name: 'Beacon', value: 0, art: 'beacon', effect: 'Triggers Free Spins' },
  { name: 'Conductive Wild', value: 0, art: 'wild', effect: 'Substitutes for paying symbols' },
];

const lineShapes = [
  [0, 0, 1, 1, 2, 2],
  [0, 1, 2, 3, 3, 2],
  [0, 1, 0, 1, 0, 0],
  [1, 2, 2, 1, 2, 2],
  [0, 1, 2, 1, 0, 0],
  [0, 0, 1, 2, 2, 3],
  [1, 0, 0, 1, 2, 2],
  [0, 1, 1, 0, 1, 2],
];

export const paylines = [
  ...Array.from({ length: ROW_COUNT }, (_, row) => Array(COLUMN_COUNT).fill(row)),
  ...lineShapes.flatMap((rows) => {
    const mirror = rows.map((row) => ROW_COUNT - 1 - row);
    return [rows, [...rows].reverse(), mirror, [...mirror].reverse()];
  }),
];

export const restingBoard = [
  2, 4, 1, 3,
  3, 2, 0, 5,
  1, 0, 3, 2,
  4, 1, 6, 0,
  0, 3, 2, 4,
  1, 2, 6, 3,
];

// The first local round demonstrates a Wild completing a straight line and opens the free game.
const introBoard = [
  2, 0, 4, 6,
  1, 0, 5, 2,
  4, 2, 3, 6,
  3, 0, 1, 4,
  2, 0, 4, 6,
  1, 0, 3, 6,
];
const introTarget = 2 * ROW_COUNT + 1;
const payingSymbols = symbols.filter(({ value }) => value > 0);
const linePaths = paylines.map((rows) => rows.map((row, column) => column * ROW_COUNT + row));

export function rollSymbol(random = Math.random, beaconRate = BEACON_RATE.base, energyRate = ENERGY_RATE) {
  const value = random();
  const special = energyRate + beaconRate;
  if (value < energyRate) return ENERGY_SYMBOL;
  if (value < special) return BEACON_SYMBOL;
  return Math.floor((value - special) / (1 - special) * payingSymbols.length);
}

export function evaluateBoard(board, factors = board.map(() => 1)) {
  const wins = [];
  for (const [line, path] of linePaths.entries()) {
    let best;
    for (const [symbol, { value }] of payingSymbols.entries()) {
      const indices = [];
      let charge = 0;
      for (const index of path) {
        if (board[index] !== symbol && board[index] !== WILD_SYMBOL) break;
        indices.push(index);
        if (factors[index] > 1) charge += factors[index];
      }
      if (indices.length < 3) continue;
      const factor = charge || 1;
      const score = value * 2 ** (indices.length - 3) * factor;
      if (!best || score > best.score) best = { line, symbol, indices, factor, score };
    }
    if (best) wins.push(best);
  }
  return {
    wins,
    score: wins.reduce((total, win) => total + win.score, 0),
    winningCells: [...new Set(wins.flatMap((win) => win.indices))],
  };
}

export function prepareRound({
  intro = false, bonus = null, random = Math.random,
  beaconRate = bonus ? BEACON_RATE.free : BEACON_RATE.base, energyRate = ENERGY_RATE, lockShot = false,
} = {}) {
  const locks = new Set((bonus?.locks ?? []).map(({ index }) => index));
  const board = intro ? [...introBoard] : Array.from({ length: COLUMN_COUNT * ROW_COUNT }, (_, index) => (
    locks.has(index) ? WILD_SYMBOL : rollSymbol(random, beaconRate, energyRate)
  ));
  if (intro) return resolveRound(board, [introTarget, introTarget], bonus);
  return shootRound(board, bonus, random, { lockShot });
}

export function shootRound(board, bonus, random, { lockShot = false, startingScans = BONUS_SCANS } = {}) {
  const energy = board.filter((symbol) => symbol === ENERGY_SYMBOL).length;
  const targets = board.flatMap((symbol, index) => symbol === ENERGY_SYMBOL || symbol === BEACON_SYMBOL ? [] : [index]);
  const newLockTargets = lockShot ? targets.filter((index) => board[index] !== WILD_SYMBOL) : [];
  const choose = (options) => options[Math.floor(random() * options.length)];
  const indices = [];

  if ((energy > 0 || bonus) && targets.length) {
    const first = choose(newLockTargets.length ? newLockTargets : targets);
    indices.push(first, newLockTargets.length ? first : choose(targets));
    if (energy >= 2) indices.push(first);
  }
  return resolveRound(board, indices, bonus, startingScans);
}

export function resolveRound(board, indices, bonus = null, startingScans = BONUS_SCANS) {
  const locks = new Map((bonus?.locks ?? []).map(({ index, factor }) => [index, factor]));
  const settledBoard = [...board];
  const factors = board.map((_, index) => locks.get(index) ?? 1);
  const beacons = board.filter((symbol) => symbol === BEACON_SYMBOL).length;
  const hits = indices.map((index) => {
    const factor = Math.min(MAX_FACTOR, factors[index] * 2);
    const becomesWild = factor === 4 && settledBoard[index] !== WILD_SYMBOL;
    factors[index] = factor;
    if (becomesWild) settledBoard[index] = WILD_SYMBOL;
    if (bonus && (locks.has(index) || (becomesWild && locks.size < MAX_LOCKS))) {
      locks.set(index, factor);
    }
    return { index, factor, symbol: settledBoard[index], locked: locks.has(index) };
  });

  const awardedScans = !bonus && beacons >= BONUS_BEACONS ? startingScans : 0;
  const bank = bonus ? bonus.beacons + beacons : 0;
  const extraScans = Math.floor(bank / 3) * 2;
  const remaining = bonus ? bonus.remaining - 1 + extraScans : awardedScans;
  const nextBonus = remaining > 0 ? {
    remaining,
    beacons: bank % 3,
    locks: [...locks].map(([index, factor]) => ({ index, factor })),
  } : null;

  return {
    board,
    settledBoard,
    hits,
    awardedScans,
    extraScans,
    nextBonus,
    ...evaluateBoard(settledBoard, factors),
  };
}

