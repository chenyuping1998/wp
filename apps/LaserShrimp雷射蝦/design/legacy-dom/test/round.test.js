import assert from 'node:assert/strict';
import test from 'node:test';
import { BET_MODES, MAX_WIN_POINTS } from '../src/game/math-config.js';
import { sampleMaxWinBet, seededRandom } from '../../../../math-sdk/games/LaserShrimp雷射蝦/sample.mjs';
import { makeEntrySampler } from '../src/game/bonus-entry.js';
import { capRound, prepareBet } from '../src/game/math-round.js';
import {
  BEACON_SYMBOL, COLUMN_COUNT, ENERGY_SYMBOL, MAX_FACTOR, ROW_COUNT, WILD_SYMBOL,
  evaluateBoard, paylines, prepareRound,
} from '../src/game/round.js';

const tileCount = COLUMN_COUNT * ROW_COUNT;
const draws = [0.2, 0.4, 0.55, 0.7, 0.9, 0.02, 0.08];

function scriptRound(board, targetDraws = [], bonus = null) {
  const locked = new Set((bonus?.locks ?? []).map(({ index }) => index));
  const values = board.flatMap((symbol, index) => locked.has(index) ? [] : [draws[symbol]]);
  values.push(...targetDraws);
  let cursor = 0;
  return prepareRound({ bonus, random: () => values[cursor++] });
}

test('uses 36 distinct fixed lines, one valid position per reel', () => {
  assert.equal(paylines.length, 36);
  assert.equal(new Set(paylines.map((rows) => rows.join(','))).size, 36);
  for (const rows of paylines) {
    assert.equal(rows.length, COLUMN_COUNT);
    assert(rows.every((row) => Number.isInteger(row) && row >= 0 && row < ROW_COUNT));
  }
});

test('sums only participating multipliers on a winning prefix', () => {
  const board = Array(tileCount).fill(ENERGY_SYMBOL);
  const factors = Array(tileCount).fill(1);
  board[0] = 0;
  board[4] = WILD_SYMBOL;
  board[8] = 0;
  board[16] = WILD_SYMBOL;
  factors[0] = 2;
  factors[4] = 4;
  factors[16] = 16;
  const win = evaluateBoard(board, factors).wins.find(({ line }) => line === 0);
  assert.deepEqual(win, { line: 0, symbol: 0, indices: [0, 4, 8], factor: 6, score: 180 });
  board[0] = ENERGY_SYMBOL;
  assert(!evaluateBoard(board, factors).wins.some(({ line }) => line === 0));
});

test('intro keeps the first hit intact, then creates a winning Wild and seven free spins', () => {
  const round = prepareRound({ intro: true });
  assert.equal(evaluateBoard(round.board).score, 0);
  assert.deepEqual(round.hits, [
    { index: 9, factor: 2, symbol: 2, locked: false },
    { index: 9, factor: 4, symbol: WILD_SYMBOL, locked: false },
  ]);
  assert.equal(round.score, 960);
  assert.deepEqual(round.nextBonus, { remaining: 7, beacons: 0, locks: [] });
});

test('only energy triggers base shots, with third shot returning to the first target', () => {
  const board = Array(tileCount).fill(0);
  assert.equal(scriptRound(board).hits.length, 0);
  board[0] = ENERGY_SYMBOL;
  board[1] = ENERGY_SYMBOL;
  const round = scriptRound(board, [0, 0.5]);
  assert.deepEqual(round.hits.map(({ index }) => index), [2, 13, 2]);
  assert.deepEqual(round.hits.map(({ factor }) => factor), [2, 2, 4]);
});

test('Standard uses the lower energy threshold only for its paid spin', () => {
  function run(mode) {
    let draw = 0;
    return prepareBet({ mode, random: () => draw++ === 0 ? .05 : .28 }).rounds[0];
  }
  const standard = run(BET_MODES[0]);
  const activation = run(BET_MODES[1]);
  assert(!standard.board.includes(ENERGY_SYMBOL));
  assert.equal(standard.hits.length, 0);
  assert.equal(activation.board[0], ENERGY_SYMBOL);
  assert.equal(activation.hits.length, 2);
});

test('free spins keep locked Wilds through another turn and credit a retrigger before exit', () => {
  const board = Array(tileCount).fill(0);
  board[3] = BEACON_SYMBOL;
  const first = scriptRound(board, [0, 0], { remaining: 1, beacons: 2, locks: [] });
  assert.equal(first.extraScans, 2);
  assert.deepEqual(first.nextBonus, { remaining: 2, beacons: 0, locks: [{ index: 0, factor: 4 }] });
  const second = scriptRound(board, [0, 0], first.nextBonus);
  assert.equal(second.board[0], WILD_SYMBOL);
  assert.deepEqual(second.hits.map(({ factor }) => factor), [8, MAX_FACTOR]);
  assert.deepEqual(second.nextBonus, { remaining: 1, beacons: 1, locks: [{ index: 0, factor: MAX_FACTOR }] });
  const third = scriptRound(board, [0, 0], second.nextBonus);
  assert.deepEqual(third.hits.map(({ factor }) => factor), [MAX_FACTOR, MAX_FACTOR]);
  assert.equal(third.nextBonus, null);
});

test('a fourth newly created Wild remains on the current board only', () => {
  const round = scriptRound(Array(tileCount).fill(0), [0.14, 0.14], {
    remaining: 2,
    beacons: 0,
    locks: [0, 1, 2].map((index) => ({ index, factor: 4 })),
  });
  assert.equal(round.hits[1].symbol, WILD_SYMBOL);
  assert.equal(round.hits[1].locked, false);
  assert.equal(round.nextBonus.locks.length, 3);
});

test('a cap credits only the remaining payout and closes pending free spins', () => {
  const intro = prepareRound({ intro: true });
  const capped = capRound(intro, MAX_WIN_POINTS - 10);
  assert.equal(capped.score, 10);
  assert.equal(capped.awardedScans, 0);
  assert.equal(capped.extraScans, 0);
  assert.equal(capped.nextBonus, null);
  assert.equal(capped.maxWin, true);
  assert.equal(intro.awardedScans, 7);

  const bet = sampleMaxWinBet(seededRandom(91827), makeEntrySampler());
  const last = bet.rounds.at(-1);
  assert.equal(bet.score, 2_000_000);
  assert.equal(bet.rounds[0].awardedScans, 7);
  assert(bet.rounds.some((round) => round.extraScans > 0));
  assert.equal(bet.rounds.slice(0, -1).reduce((total, round) => total + round.score, 0) + last.score, bet.score);
  assert(last.wins.reduce((total, win) => total + win.score, 0) >= last.score);
  assert.equal(last.maxWin, true);
  assert.equal(last.nextBonus, null);
});

test('bought free games start with their own spin counts and lock three different Wilds', () => {
  for (const mode of BET_MODES.filter(({ startingScans }) => startingScans)) {
    const { rounds } = prepareBet({ mode, random: seededRandom(91827) });
    assert.equal(rounds[0].awardedScans, mode.startingScans);
    for (const [index, spin] of rounds.slice(1, 4).entries()) {
      assert.equal(spin.hits[0].index, spin.hits[1].index);
      assert.equal(spin.hits[1].factor, 4);
      assert.equal(spin.nextBonus.locks.length, index + 1);
    }
  }
});
