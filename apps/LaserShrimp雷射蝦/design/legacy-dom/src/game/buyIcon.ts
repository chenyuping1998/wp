type BuyIconShape =
  | { d: string; fill: 'ink' | 'tile' }
  | { c: [number, number, number]; fill: 'ink' | 'tile' }
  | { s: string; w: number; fill: 'ink' | 'tile' };

// The brass dive beacon used on the reels.
export const BUY_ICON: BuyIconShape[] = [
  { d: 'M-10 -29 L10 -29 L10 -17 L19 -14 L25 18 L33 24 L33 35 Q33 40 27 40 L-27 40 Q-33 40 -33 35 L-33 24 L-25 18 L-19 -14 L-10 -17 Z', fill: 'ink' },
  { c: [0, -33, 10], fill: 'ink' },
  { c: [0, -33, 4], fill: 'tile' },
  { d: 'M-12 -10 L12 -10 L16 14 L-16 14 Z', fill: 'tile' },
  { d: 'M-24 25 L24 25 L24 30 L-24 30 Z', fill: 'tile' },
  { s: 'M0 -6 L0 10', w: 5, fill: 'ink' },
];
