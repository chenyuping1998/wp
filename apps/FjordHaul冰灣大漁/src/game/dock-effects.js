const icePieces=[[-1,-.78,.66,-94],[-.46,-1,.48,-156],[.31,-.87,.70,132],[.88,-.67,.55,93],[.51,-.49,.41,172]];

export async function fallIce(slot,quick,onLand) {
  const {clientWidth:width,clientHeight:height}=slot;
  const layer=document.createElement('span');
  layer.className='ice-fall';
  layer.setAttribute('aria-hidden','true');
  const settle=quick?83:126;
  layer.style.setProperty('--ice-contact',`${settle}ms`);
  slot.append(layer);
  const duration=quick?166:232;
  const pose=(x,y,angle,scale)=>`translate(-50%,-50%) translate(${x}px,${y}px) rotate(${angle}deg) scale(${scale})`;
  try {
    const pieces=icePieces.map(([side,lift,size,angle])=>{
      const shard=document.createElement('i');
      shard.className='ice-fragment';
      layer.append(shard);
      const x=side*width*.41;
      const y=height*(.21+.055*(1-Math.abs(side)));
      const contact=pose(x,y,angle,size);
      const motion=shard.animate([
        {transform:pose(0,0,0,size*.66),opacity:.93,easing:'cubic-bezier(.16,.6,.36,1)'},
        {transform:pose(x*.68,height*.40*lift,angle*.54,size*1.24),opacity:1,offset:.37,easing:'cubic-bezier(.54,0,1,.62)'},
        {transform:contact,opacity:1},
      ],{duration,fill:'forwards'});
      return {shard,x,y,angle,size,contact,motion};
    });
    await Promise.all(pieces.map(({motion})=>motion.finished));
    if (!slot.isConnected) return;
    layer.classList.add('landed');
    onLand();
    await Promise.all(pieces.map(({shard,x,y,angle,size,contact})=>shard.animate([
      {transform:contact,opacity:1},
      {transform:pose(x*1.04,y-size*5,angle+13,size*.86),opacity:.8,offset:.34},
      {transform:pose(x*1.06,y,angle+29,size*.68),opacity:0},
    ],{duration:settle,easing:'ease-out'}).finished));
  } finally { layer.remove(); }
}

export function landCatch(target,angle,quick,paid) {
  if (!target?.isConnected) return;
  const splash=document.createElement('span');
  splash.className=paid?'catch-impact paid':'catch-impact';
  splash.setAttribute('aria-hidden','true');
  splash.style.rotate=angle+'rad';
  const ripple=document.createElement('i');
  ripple.className='catch-impact-ripple';
  splash.append(ripple);
  target.append(splash);
  const duration=quick?145:225;
  const strength=paid?1.45:1;
  const animations=[ripple.animate([
    {transform:'scale(.28)',opacity:1},
    {transform:'scale(1.30)',opacity:.65,offset:.35},
    {transform:'scale(1.88)',opacity:0},
  ],{duration,easing:'ease-out',fill:'both'})];
  for (const [x,y,width] of [[18,-12,5],[29,-5,7],[31,4,6],[18,11,5],[-7,-10,4],[-5,8,3]]) {
    const drop=document.createElement('i');
    drop.className='catch-impact-drop';
    drop.style.width=width+'px';
    drop.style.rotate=Math.atan2(y,x)+'rad';
    splash.append(drop);
    const dx=x*strength,dy=y*strength;
    animations.push(drop.animate([
      {transform:'scale(.65)',opacity:.98},
      {transform:'translate('+dx*.68+'px,'+dy+'px) scale(1)',opacity:.84,offset:.37},
      {transform:'translate('+dx+'px,'+(dy*.62+4)+'px) scale(.38)',opacity:0},
    ],{duration,easing:'ease-out',fill:'both'}));
  }
  void Promise.allSettled(animations.map(animation=>animation.finished)).then(()=>splash.remove());
}

const waterFrames=Array.from({length:12},(_,frame)=>({
  backgroundPosition:`${(frame%4)*100/3}% ${Math.floor(frame/4)*50}%`,
  offset:frame/12,easing:'steps(1,end)',
}));

export function trailCatch(flight,dx,dy,duration) {
  const aim=document.createElement('span');
  aim.className='catch-trail';
  aim.style.rotate=`${Math.atan2(dy,dx)}rad`;
  const water=document.createElement('span');
  water.className='catch-trail-water';
  aim.append(water);
  flight.prepend(aim);
  water.animate([...waterFrames,{...waterFrames.at(-1),offset:1}],{duration,fill:'both'});
  water.animate([
    {opacity:0,transform:'scale(.64,.75)'},
    {opacity:.78,transform:'scale(1.18,.78)',offset:.29},
    {opacity:.52,transform:'scale(.86,.69)',offset:.76},
    {opacity:0,transform:'scale(.52,.52)'},
  ],{duration,fill:'both'});
}
