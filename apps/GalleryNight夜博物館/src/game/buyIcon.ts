export type BuyIconFill='ink'|'tile'|'accent';
export type BuyIconShape={d:string;fill:BuyIconFill}|{c:[number,number,number];fill:BuyIconFill}|{s:string;w:number;fill:BuyIconFill};
// Museum key: broad bow, central hole, shaft and two teeth, readable at 64px.
export const BUY_ICON:BuyIconShape[]=[
{c:[-18,-19,24],fill:'ink'},{c:[-18,-19,13],fill:'tile'},
{d:'M-9 -6 L1 -16 L41 24 L31 34 Z',fill:'ink'},
{d:'M18 12 L28 2 L36 10 L26 20 Z M30 24 L40 14 L48 22 L38 32 Z',fill:'ink'},
{c:[-18,-19,4],fill:'ink'}];
