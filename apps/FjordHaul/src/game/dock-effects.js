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
