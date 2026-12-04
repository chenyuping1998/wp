import { FillGradient } from 'pixi.js';

/** Pixi 8 treats an array as a single colour. Use a real local-space ramp. */
export const metalFill = (colours: readonly number[]) => new FillGradient({
 type: 'linear', start: {x:0,y:0}, end: {x:0,y:1}, textureSpace: 'local',
 colorStops: colours.map((color,i)=>({offset:i/Math.max(1,colours.length-1),color})),
});
export const GOLD_METAL = metalFill([0xe8d48b,0xc9a227,0x8a6d1f]);
export const STEEL_METAL = metalFill([0xd6d8d8,0xb8ad95,0x76513b]);
export const METAL_SHEEN = metalFill([0xffffff,0xfff3bd,0xfff3bd]);
