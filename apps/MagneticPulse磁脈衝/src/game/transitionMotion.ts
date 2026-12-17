import { clamp01 } from './symbolMotion.ts';

export function transitionTiming(entering:boolean,turbo:boolean,reduced:boolean){
 if(reduced)return {close:95,hold:40,open:135};
 if(entering)return turbo?{close:139,hold:49,open:202}:{close:249,hold:69,open:362};
 return turbo?{close:123,hold:41,open:191}:{close:220,hold:58,open:342};
}

const smooth=(t:number)=>t*t*(3-2*t);

// Adapted from Ink Studio's diamond-iris (MIT). See design/CREDITS_INK_STUDIO.md.
export function diamondIrisEdge(halfWidth:number,halfHeight:number,aperture:number){
 const radius=(halfWidth+halfHeight)*clamp01(aperture);
 return {
  innerX:Math.max(0,radius-halfHeight),
  innerY:Math.max(0,radius-halfWidth),
  outerX:Math.min(halfWidth,radius),
  outerY:Math.min(halfHeight,radius),
 };
}

export function transitionPose(elapsed:number,timing:ReturnType<typeof transitionTiming>){
 const closing=clamp01(elapsed/timing.close);
 const opening=clamp01((elapsed-timing.close-timing.hold)/timing.open);
 const aperture=elapsed<timing.close?1-smooth(closing):smooth(opening);
 const seat=smooth(clamp01((closing-.48)/.52));
 const unlock=smooth(clamp01(opening/.54));
 const lock=seat*(1-unlock);
 const edgeLight=elapsed<timing.close?.28+.65*closing:.94-.59*opening;
 return {aperture,lock,seat,unlock,edgeLight};
}
