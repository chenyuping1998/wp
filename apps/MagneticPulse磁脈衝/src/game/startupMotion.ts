import { clamp01 } from './symbolMotion.ts';

export const STARTUP_ENTRY_MS = 730;
export const STARTUP_COVER_MS = 220;
export const STARTUP_RELEASE_MS = 289;
export const MAGNETIC_TITLE = 'MAGNETIC PULSE';
export const TITLE_LETTER_SPACING = 3;

export function magneticTitleAnchor(width:number,board:{y:number;height:number;scale:number},portrait:boolean){
 return {x:width*.5,y:portrait?77:board.y-board.height*board.scale*.5-56,fontSize:portrait?48:51};
}

export function startupEntryPose(elapsed:number){
 const ramp=(start:number,end:number)=>clamp01((elapsed-start)/(end-start));
 const ease=(t:number)=>t*t*(3-2*t);
 const pulse=(start:number,peak:number,end:number)=>ease(ramp(start,peak))*(1-ease(ramp(peak,end)));
 return {
  door:ease(ramp(46,STARTUP_COVER_MS))*(1-ease(ramp(STARTUP_RELEASE_MS,682))),
  sceneOpen:elapsed>=STARTUP_COVER_MS,
  flight:ease(ramp(36,541)),
  board:ease(ramp(STARTUP_RELEASE_MS,614)),
  title:ease(ramp(526,623)),
  hud:ease(ramp(395,695)),
  seam:Math.max(pulse(174,STARTUP_COVER_MS,275)*.65,pulse(266,328,502)),
  sparks:ramp(STARTUP_RELEASE_MS+14,STARTUP_RELEASE_MS+188),
  titleFlash:pulse(476,548,619),
 };
}
