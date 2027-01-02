import type { Graphics } from 'pixi.js';
import { BOARD_ART_DOT as U, VALUE_PLATE } from './constants';

// Book cents per stake, shared with the rising collection sound. Currency and
// bet changes shouldn't shift the grade of an otherwise identical vault.
const levels = [500, 1500, 5000, 10000];
const inks = [0xfdfdfd, 0x78dc90, 0x49e7fb, 0xf3a1ff, 0xfedd23];
export const cashLevel = (amount: number) => levels.filter(min => amount >= min).length;
export const cashInk = (amount: number) => inks[cashLevel(amount)];
export const cashFit = (width: number, height: number) =>
 Math.min(1, VALUE_PLATE.width / Math.max(1,width), VALUE_PLATE.height / Math.max(1,height));

export function cashPanel(g: Graphics, value: number) {
 g.clear();
 if (value <= 0) return;
 const tier=cashLevel(value);
 const color=inks[tier];
 // A stable inset covers the moving door's paper slot, including key turns.
 g.rect(-26*U,-7*U,52*U,14*U).fill(0x0f0212);
 g.rect(-24*U,6*U,48*U,U).fill({color, alpha:0.55});
 for(const side of [-1,1]){
  const x=(side===1?24:-25)*U;
  for(let i=0;i<=tier;i++)g.rect(x,(2*i-tier-0.5)*U,U,U).fill(color);
 }
}
