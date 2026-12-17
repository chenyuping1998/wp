export type BuyIconFill='ink'|'tile'|'accent';
export type BuyIconShape={d:string;fill:BuyIconFill}|{c:[number,number,number];fill:BuyIconFill}|{s:string;w:number;fill:BuyIconFill};
// Spray can: cap, nozzle, body and negative-space paint stripe.
export const BUY_ICON:BuyIconShape[]=[
{d:'M-24 -24 L22 -24 L27 34 L20 43 L-22 43 L-29 34 Z',fill:'ink'},
{d:'M-18 -34 L17 -34 L17 -22 L-18 -22 Z M-8 -44 L12 -44 L12 -33 L-8 -33 Z',fill:'ink'},
{d:'M-18 -5 L14 -5 L16 20 L-20 20 Z',fill:'tile'},
{d:'M-12 2 L7 2 L-7 13 L12 13 L-3 20 L-15 20 Z',fill:'ink'},
{d:'M19 -41 L40 -47 L42 -41 L21 -35 Z M23 -29 L45 -26 L44 -20 L22 -23 Z',fill:'ink'},
{d:'M-15 30 L14 30 L14 35 L-15 35 Z',fill:'tile'}];
