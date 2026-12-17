// Longship: sail stripes, dragon prow and three shield holes, all broad at 64px.
export type BuyIconFill='ink'|'tile'|'accent';
export type BuyIconShape={d:string;fill:BuyIconFill}|{c:[number,number,number];fill:BuyIconFill}|{s:string;w:number;fill:BuyIconFill};
export const BUY_ICON:BuyIconShape[]=[
 {d:'M-45 13 L-36 28 L-20 35 L2 38 L21 34 L35 23 L45 3 L37 0 L30 13 L19 19 L7 21 L-29 20 L-36 7 Z',fill:'ink'},
 {d:'M-6 -43 L0 -43 L0 21 L-6 21 Z',fill:'ink'},
 {d:'M-29 -36 L24 -36 L18 -22 L17 -7 L23 5 L-29 5 L-23 -9 L-23 -23 Z',fill:'ink'},
 {d:'M-17 -31 L-12 -31 L-12 0 L-17 0 Z M0 -31 L5 -31 L5 0 L0 0 Z',fill:'tile'},
 {c:[-19,26,4],fill:'tile'},{c:[-5,28,4],fill:'tile'},{c:[9,27,4],fill:'tile'},
];
