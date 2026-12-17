export const POINTS_PER_BET = 100;
export const MAX_WIN_MULTIPLIER = 20_000;
export const MAX_WIN_POINTS = POINTS_PER_BET * MAX_WIN_MULTIPLIER;
export const TARGET_RTP = 0.96;
// Same 0.50 RTP percentage-point allocation as the Mummy base mode.
export const MAX_WIN_ODDS = 4_000_000;

// Entries use the same order as the five paying symbols in round.js.
export const SYMBOL_POINTS = [30, 20, 20, 10, 10];
export const ENERGY_RATE = 0.068;
export const BEACON_RATE = { base: 0.03165, free: 0.022 };

export const BET_MODES = [
  { name: 'base', label: 'Standard', cost: 1, beaconRate: BEACON_RATE.base, energyRate: 0.0285 },
  { name: 'activate5', label: 'Signal Boost', cost: 5, beaconRate: 0.07115 },
  { name: 'activate10', label: 'Signal Surge', cost: 10, beaconRate: 0.0944 },
  { name: 'bonus200', label: 'Deep Salvage', cost: 200, beaconRate: BEACON_RATE.base, startingScans: 12, lockShots: 3 },
  { name: 'bonus300', label: 'Overdrive', cost: 300, beaconRate: BEACON_RATE.base, startingScans: 16, lockShots: 3 },
];
