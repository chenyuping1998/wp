import { BEACON_RATE, ENERGY_RATE } from './math-config.js';
import { BEACON_SYMBOL, BONUS_BEACONS, COLUMN_COUNT, ROW_COUNT, rollSymbol, shootRound } from './round.js';

const tileCount = COLUMN_COUNT * ROW_COUNT;

function beaconDistribution(rate) {
  let probability = (1 - rate) ** tileCount;
  return Array.from({ length: tileCount + 1 }, (_, count) => {
    const current = probability;
    probability *= (tileCount - count) / (count + 1) * rate / (1 - rate);
    return current;
  });
}

export function naturalTriggerRate(rate) {
  return beaconDistribution(rate).slice(BONUS_BEACONS).reduce((sum, probability) => sum + probability, 0);
}

export function makeEntrySampler(rate = BEACON_RATE.base, startingScans, energyRate = ENERGY_RATE) {
  const eligible = beaconDistribution(rate).slice(BONUS_BEACONS);
  const total = eligible.reduce((sum, probability) => sum + probability, 0);
  return (random) => {
    let threshold = random() * total;
    let count = BONUS_BEACONS;
    for (const probability of eligible) {
      threshold -= probability;
      if (threshold < 0) break;
      count++;
    }
    // Draw beacon positions uniformly, with other symbols conditioned on
    // excluding beacons from the base draw.
    const board = Array.from({ length: tileCount }, (_, index) => {
      if (random() < count / (tileCount - index)) {
        count--;
        return BEACON_SYMBOL;
      }
      const draw = random() * (1 - rate);
      return rollSymbol(() => draw < energyRate ? draw : draw + rate, rate, energyRate);
    });
    return shootRound(board, null, random, { startingScans });
  };
}
