// Local coordinates for the painted foam line, followed by its opacity and hold in 60 Hz frames.
const shoreCels = [
  [[0,10, 14,9, 30,11, 48,10], .26, 9],
  [[0,10, 16,6, 36,13, 62,9], .34, 6],
  [[0,10, 22,3, 43,11, 74,8], .52, 5],
  [[2,10, 25,-2, 51,9, 83,6], .67, 5],
  [[7,10, 32,2, 54,10, 91,9], .58, 6],
  [[14,11, 33,5, 60,13, 91,11], .40, 7],
  [[22,12, 41,9, 60,14, 82,12], .25, 8],
  [[30,13, 42,11, 58,14, 70,13], .12, 9],
];
const shoreCycle=shoreCels.reduce((total,cel)=>total+cel[2],0);

export function shoreCel(now,offset) {
  let tick=(now*.060+offset)%shoreCycle;
  return shoreCels.find((cel)=>{
    if (tick<cel[2]) return true;
    tick-=cel[2];
    return false;
  }) ?? shoreCels[0];
}

// These held poses cover only the heavy fish's aerial twist, strike and recovery.
// The bobber, line endpoints, spool and contact detection keep their original clock.
const fightCels=[1000,1045,1095,1140,1187,1230,1268,1320,1370,1420];

export function fightCel(time,speed) {
  if (time<fightCels[0] || time>=1460) return time;
  // Fewer drawings at quick speed, including the actual water-contact silhouette.
  const frames=speed>1?[1000,1095,1187,1230,1320,1420]:fightCels;
  return frames.findLast(frame=>frame<=time);
}
