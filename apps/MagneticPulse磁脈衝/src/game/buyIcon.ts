type Shape =
 | {d: string; fill: 'ink' | 'tile'}
 | {c: [number, number, number]; fill: 'ink' | 'tile'}
 | {s: string; w: number; fill: 'ink' | 'tile'};

// Crossed magnetic windings and their central locking plate.
export const BUY_ICON: Shape[] = [
 {s:'M-26 -28 L26 28 M-26 28 L26 -28',w:17,fill:'ink'},
 {s:'M-31 -19 L-19 -31 M-23 -11 L-11 -23 M11 23 L23 11 M19 31 L31 19 M-31 19 L-19 31 M-23 11 L-11 23 M11 -23 L23 -11 M19 -31 L31 -19',w:4,fill:'tile'},
 {c:[0,0,15],fill:'ink'},
 {c:[0,0,7],fill:'tile'},
];
