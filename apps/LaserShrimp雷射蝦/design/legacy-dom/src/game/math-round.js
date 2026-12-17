import { makeEntrySampler } from './bonus-entry.js';
import { BET_MODES, MAX_WIN_POINTS } from './math-config.js';
import { prepareRound } from './round.js';

export function capRound(round, paidPoints) {
  const remaining = MAX_WIN_POINTS - paidPoints;
  if (round.score < remaining) return { ...round, maxWin: false };
  return {
    ...round,
    score: remaining,
    maxWin: true,
    awardedScans: 0,
    extraScans: 0,
    nextBonus: null,
  };
}

// A bet includes the paid spin and every free spin it awards.
export function prepareBet({ random = Math.random, intro = false, mode = BET_MODES[0] } = {}) {
  const { beaconRate, energyRate, startingScans, lockShots } = mode;
  const base = startingScans
    ? makeEntrySampler(beaconRate, startingScans, energyRate)(random)
    : prepareRound({ intro, random, beaconRate, energyRate });
  return completeBet(base, (bonus, spin) => prepareRound({ bonus, random, lockShot: spin <= lockShots }));
}

export function completeBet(baseRound, freeRound) {
  const rounds = [];
  let next = baseRound;
  let score = 0;
  do {
    const round = capRound(next, score);
    rounds.push(round);
    score += round.score;
    next = round.nextBonus ? freeRound(round.nextBonus, rounds.length) : null;
  } while (next);
  return { rounds, score };
}
