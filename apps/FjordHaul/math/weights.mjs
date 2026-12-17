import assert from 'node:assert/strict';
import { CAP, MAX_WIN_ODDS } from '../src/game/round.js';

function transfer(weights, sources, sinks, units) {
  if (!units) return;
  for (const [rows, sign] of [[sources, -1n], [sinks, 1n]]) {
    const step = units / BigInt(rows.length);
    const extra = Number(units % BigInt(rows.length));
    for (const [position, row] of rows.entries()) {
      const adjusted = weights[row] + sign * (step + BigInt(position < extra));
      assert(adjusted > 0n, 'Rounding repair would remove a book');
      weights[row] = adjusted;
    }
  }
}

function repairRounding(delta, weights, bins) {
  assert.equal(delta % 10n, 0n);
  if (!delta) return;
  const values = [...bins.keys()].sort((a, b) => a - b);
  let remaining = delta < 0n ? -delta : delta;
  function move(low, high) {
    const gap = BigInt(high - low);
    const [source, sink] = delta > 0n ? [low, high] : [high, low];
    transfer(weights, bins.get(source), bins.get(sink), remaining / gap);
    remaining %= gap;
  }
  const adjacent = values.filter((payout) => bins.has(payout + 10));
  assert(adjacent.length, 'Need adjacent 0.10× payouts to balance integer weights');
  const low = adjacent.reduce((best, value) =>
    Math.min(bins.get(best).length, bins.get(best + 10).length) >=
      Math.min(bins.get(value).length, bins.get(value + 10).length) ? best : value);
  // First transfer across the widest payout interval when a large correction
  // is needed, then absorb the remainder in the most populated adjacent pair.
  if (remaining > BigInt(bins.get(low).length * 100)) move(values[0], values.at(-1));
  move(low, low + 10);
  assert.equal(remaining, 0n);
}

export function makeWeights(payouts, groups, { cost, rtpBp }) {
  const rowsByGroup = [[], [], []];
  const pay = [0n, 0n];
  const bins = new Map();
  for (const [index, payout] of payouts.entries()) {
    const group = groups[index];
    rowsByGroup[group].push(index);
    if (group < 2) pay[group] += BigInt(payout);
    if (group === 0) {
      if (!bins.has(payout)) bins.set(payout, []);
      bins.get(payout).push(index);
    }
  }
  const [lowN, highN, capN] = rowsByGroup.map((rows) => BigInt(rows.length));
  const totalWeight = capN * BigInt(MAX_WIN_ODDS) * 1000n;
  const capWeight = capN * BigInt(cost) * 1000n;
  const ordinaryWeight = totalWeight - capWeight;
  const targetPay = totalWeight * BigInt(rtpBp * cost) / 100n;
  const ordinaryPay = targetPay - capWeight * BigInt(CAP);
  const meanDifference = pay[1] * lowN - pay[0] * highN;
  assert(meanDifference > 0n);
  const highWeight = (ordinaryPay * lowN - pay[0] * ordinaryWeight) * highN / meanDifference;
  assert(highWeight > 0n && highWeight < ordinaryWeight, 'Groups do not bracket the remaining RTP target');
  const budgets = [ordinaryWeight - highWeight, highWeight, capWeight];
  const weights = new BigUint64Array(payouts.length);
  let paid = 0n;
  for (const [group, rows] of rowsByGroup.entries()) {
    const weight = budgets[group] / BigInt(rows.length);
    const remainder = Number(budgets[group] % BigInt(rows.length));
    assert(weight > 0n, 'Group budget cannot give each book positive weight');
    for (const [position, index] of rows.entries()) {
      weights[index] = weight + BigInt(position < remainder);
      paid += weights[index] * BigInt(payouts[index]);
    }
  }
  repairRounding(targetPay - paid, weights, bins);
  return { weights, budgets, counts: rowsByGroup.map(({ length }) => length) };
}
