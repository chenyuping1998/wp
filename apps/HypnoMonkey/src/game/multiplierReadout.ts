import type { Graphics } from 'pixi.js';
import { gazePose } from './multiplierPerformance';

/**
 * The BASE WIN / MULTIPLIER plaque. 12-09 overhaul: the plaque itself is painted (hypnoUi/readout_plaque.png,
 * a marquee of bulbs round a cream field; design/art-1209/install/build_plates.py), drawn by MedusaThrow as a
 * sprite. This draws only the hypnosis sweep over it: a travelling violet front that lights the painted bulb
 * rows (`top` / `bottom`, relative to the plaque's centre; `half` = how far out they run) as the gaze crosses.
 */
export const READOUT_PLAQUE = { width: 438, height: 260, y: -36 } as const;
/** the painted bulb rows, measured on readout_plaque.png (0.1 / 0.9 of its height, ±0.34 of its width) */
const ROWS = { top: READOUT_PLAQUE.y - READOUT_PLAQUE.height * 0.4, bottom: READOUT_PLAQUE.y + READOUT_PLAQUE.height * 0.4, half: READOUT_PLAQUE.width * 0.4 };

export function drawMultiplierReadout(g:Graphics,alpha:number,gazeProgress=-1){
 g.clear();if(alpha<=0||gazeProgress<0)return;
 const pose=gazePose(gazeProgress),half=ROWS.half,edge=half-pose.stone*2*half,a=pose.intensity*alpha;
 for(const y of [ROWS.top,ROWS.bottom]){
  g.moveTo(half,y).lineTo(edge,y).stroke({color:0xb58cff,width:10,alpha:.18*a});
  g.moveTo(edge,y).lineTo(Math.min(half,edge+33),y).stroke({color:0xe3ccff,width:2.5,alpha:.9*a});
  for(let k=0;k<7;k++){const vx=half-16-k*half*.3;if(vx<edge)continue;
   g.circle(vx,y,3.5).fill({color:0xffe6a2,alpha:.8*a});
  }
 }
}
