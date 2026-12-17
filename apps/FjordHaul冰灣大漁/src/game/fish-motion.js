import celData from './fish-cels.generated.json';

const celImages = {};
const celGestures = { PIKE:'win', CHAR:'break' };
const holds = [2,3,4,2,5,3,3,2];
const totalHolds=holds.reduce((total,hold)=>total+hold,0);
const boundaries=holds.map((_,index)=>holds.slice(0,index).reduce((total,hold)=>total+hold,0)/totalHolds);

export function loadFishCels(art) {
  for (const species of Object.keys(celData)) {
    const image=new Image();
    image.src=art+'/'+species.toLowerCase()+'-cels.webp';
    celImages[species]=image;
  }
}

const fishMotion = {
  WHITE: { strength: .70, beats: 1.1, bend: 2.5, pitch: .55, coil: .64, lead: 0, follow: .064, tip:[.92,.58] },
  PIKE: { strength: 1.25, beats: 1.66, bend: 3.9, pitch: .26, coil: 1, lead: .025, follow: .13, tip:[.95,.49] },
  PERCH: { strength: .99, beats: 2.35, bend: 2.0, pitch: .50, coil: .78, lead: -.025, follow: .052, tip:[.94,.63] },
  BURBOT: { strength: 1.30, beats: .91, bend: 3.0, pitch: .98, coil: 1.25, lead: .045, follow: .104, tip:[.73,.84] },
  CHAR: { strength: 1.17, beats: 1.46, bend: 2.7, pitch: .76, coil: .93, lead: .01, follow: .085, tip:[.94,.55] },
};

const gestures = {
  land: { duration: 204, minimum: 72, tail: 2.8, lift: 2.7, squash: .078, dip: 2.6, recoil: .30, shorten: .032 },
  win: { duration: 382, minimum: 128, tail: 10.5, lift: 7.2, squash: .12, dip: 2.4, recoil: .87, shorten: .103 },
  break: { duration: 410, minimum: 162, tail: 12.5, lift: 8.8, squash: .14, dip: 1.8, recoil: 1.03, shorten: .122 },
  catch: { duration: 265, minimum: 116, tail: 8.0, lift: 5.8, squash: .09, dip: .6, recoil: .54, shorten: .072 },
};
const playing = new WeakMap();
const bump = (p, a, b) => p > a && p < b ? Math.sin(Math.PI*(p-a)/(b-a)) : 0;
const clamp = (value, min, max) => Math.min(max,Math.max(min,value));
const ease = p => p*p*(3-2*p);

const sprays = {
  land: { at: .17, end: .75, drops: 2, span: 8, height: 5 },
  win: { at: .34, echo: .65, end: .99, drops: 10, span: 33, height: 23 },
  break: { at: .30, echo: .63, end: .99, drops: 12, span: 36, height: 27 },
  catch: { at: .25, echo: .58, end: .96, drops: 7, span: 24, height: 16 },
};
const dropAngles = [-1,.82,-.56,.36,1,-.82,.58,-.28,.13,.72,-.68,.26];

function drawSplash(ctx, gesture, progress, scale, releases) {
  const spray = sprays[gesture];
  for (const release of releases) {
    if (progress<release.at || progress>=spray.end) continue;
    const t=(progress-release.at)/(spray.end-release.at);
    drawWaterBurst(ctx,spray,t,release,scale);
  }
}

function drawWaterBurst(ctx,spray,t,release,scale) {
  const {x:originX,y:originY,power,vx,vy,main}=release;
  scale*=power;
  ctx.save();
  ctx.globalAlpha=(1-t)**1.3*.86;
  ctx.strokeStyle='#a7dce4';
  ctx.lineWidth=1.45*scale;
  ctx.beginPath();
  ctx.ellipse(originX+vx*t*.18*scale,originY+4*scale,(4+spray.span*t)*scale,(1+3*t)*scale,0,0,2*Math.PI);
  ctx.stroke();
  if (main && spray.echo && t<.56) {
    const rise=Math.sin(Math.PI*t/.56)*spray.height*.8*scale;
    const lean=(4+vx*.34)*(1+t)*scale;
    ctx.beginPath();
    ctx.moveTo(originX-6*scale,originY+2*scale);
    ctx.quadraticCurveTo(originX-lean*.55,originY-rise*.65,originX+lean*.43,originY-rise);
    ctx.quadraticCurveTo(originX+lean*1.3,originY-rise*.87,originX+lean*1.48,originY-rise*.41);
    ctx.quadraticCurveTo(originX+lean*.79,originY-rise*.63,originX+7*scale,originY+2*scale);
    ctx.closePath();
    ctx.fillStyle='#8ad2dd';
    ctx.fill();
    ctx.strokeStyle='#e8fcf9';
    ctx.lineWidth=.92*scale;
    ctx.stroke();
  }
  const drops=main?spray.drops:Math.ceil(spray.drops*.48);
  for (let i=0;i<drops;i++) {
    const spread=dropAngles[i];
    const horizontal=vx+spread*spray.span*(.53+i%4*.12);
    const lift=Math.max(13,spray.height*(1.87+i%4*.27)-vy);
    const fall=lift/(spray.height*3.1+19);
    if (t>=fall) {
      const ripple=(t-fall)*4.6;
      if (ripple<1 && i%3===0) {
        ctx.strokeStyle='#a7dce4';
        ctx.globalAlpha=(1-ripple)*.45;
        ctx.lineWidth=.9*scale;
        ctx.beginPath();
        ctx.ellipse(originX+horizontal*fall*scale,originY+3*scale,(1+6*ripple)*scale,(.65+ripple)*scale,0,0,2*Math.PI);
        ctx.stroke();
      }
      continue;
    }
    const dx=horizontal*t*scale;
    const dy=(-lift*t*(1-t/fall)-1.5)*scale;
    const s=(1.5+i%3*.61)*scale*(1-t*.46);
    const rotation=Math.atan2(-horizontal,-lift+2*lift*t/fall);
    ctx.globalAlpha=(1-t)**1.3*.9;
    ctx.beginPath();
    ctx.ellipse(originX+dx,originY+dy,s*.68,s*1.4,rotation,0,2*Math.PI);
    ctx.fillStyle=i%3===0?'#e1f4ee':'#8ad2dd';
    ctx.fill();
  }
  ctx.restore();
}

export function wagFish(image, gesture, speed = 1, delay = 0) {
  if (!image?.naturalWidth || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const species = fishMotion[image.dataset.fish];
  if (!species) return;
  const { duration, minimum, tail, lift, squash, dip, recoil, shorten } = gestures[gesture];
  const kind=image.dataset.fish;
  const atlas=gesture===celGestures[kind]?celImages[kind]:null;
  const cel=atlas?.naturalWidth?celData[kind]:null;
  const elapsedDuration=Math.max(duration/speed,cel?195:minimum);
  const source=image.getAttribute('src');

  const canvas = document.createElement('canvas');
  canvas.className = 'fish-motion';
  canvas.dataset.gesture = gesture;
  canvas.setAttribute('aria-hidden', 'true');
  const padding = cel?27:15;
  const width = image.offsetWidth;
  const height = image.offsetHeight;
  if (!width || !height) return;
  Object.assign(canvas.style, {
    left: `${image.offsetLeft-padding}px`,
    top: `${image.offsetTop-padding}px`,
    width: `${width+2*padding}px`,
    height: `${height+2*padding}px`,
  });
  const dpr = Math.min(devicePixelRatio, 2);
  canvas.width = Math.round((width+2*padding)*dpr);
  canvas.height = Math.round((height+2*padding)*dpr);
  const context = canvas.getContext('2d');
  const sprite = document.createElement('canvas');
  const fit = Math.min(width/image.naturalWidth, (height-(image.closest('.ice-slot')?9:0))/image.naturalHeight);
  sprite.width = Math.round(image.naturalWidth*fit*dpr);
  sprite.height = Math.round(image.naturalHeight*fit*dpr);
  if (!context || !sprite.width || !sprite.height) return;
  sprite.getContext('2d').drawImage(image,0,0,sprite.width,sprite.height);
  const x = Math.round((canvas.width-sprite.width)/2);
  const y = Math.round((canvas.height-sprite.height)/2 - (image.closest('.ice-slot')?4.5*dpr:0));
  const widthPx = sprite.width;
  const heightPx = sprite.height;
  const previous=playing.get(image);
  const sameImage=previous?.source===source && previous?.width===width && previous?.height===height && previous?.dpr===dpr;
  const carried=sameImage?previous.snapshot():null;
  previous?.stop();
  const blendUntil=Math.min(.29,52/elapsedDuration);
  const size = Math.min(1,widthPx/(dpr*110));
  const phaseShift = gesture==='land'?0:species.lead;
  const pivot = .27;
  const horizontalAt = (u, pose) => x+widthPx*(pivot+(u-pivot)*pose.length)+u**3*pose.sweep;
  function poseAt(p) {
    const tuck = bump(p,0,.27+phaseShift);
    const snap = bump(p,.14+phaseShift,.70+phaseShift);
    const echo = bump(p,.59+phaseShift*.5,1);
    const hang=gesture==='win' || gesture==='break'
      ? ease(clamp((p-.25-phaseShift)/.18,0,1))*(1-ease(clamp((p-.54-phaseShift)/.20,0,1)))
      : snap;
    const body = (dip*tuck-lift*(snap*.60+hang*.40)+1.4*echo)*size*dpr;
    const length = 1-shorten*species.coil*tuck+shorten*.33*snap;
    const proportion = (1-squash*tuck+squash*.25*snap)*(1+.055*species.coil*tuck);
    const sweep=Math.sin((p-phaseShift)*2*Math.PI*species.beats-species.bend*.57)
      *(snap+.55*echo)*tail*.52*species.strength*size*dpr;
    return {p,tuck,snap,echo,body,length,proportion,sweep};
  }
  function section(u,pose) {
    const follow=species.follow*u*(gesture==='land'?.43:1)*(1-ease(clamp((pose.p-.74)/.26,0,1)));
    const phase=pose.p-phaseShift-follow;
    const tailSnap=bump(phase,.14,.70);
    const tailEcho=bump(phase,.61,1-phaseShift);
    const wave = Math.sin(phase*2*Math.PI*species.beats-u*species.bend);
    const curvature = u*u*tail*species.strength*(wave*(tailSnap+tailEcho*.52)-pose.tuck*.38);
    const pitch = (u-pivot)*species.pitch*recoil*(-5*pose.snap+3.7*pose.echo);
    const h=heightPx*pose.proportion*(1-.095*u*u*pose.tuck+.039*u*pose.snap);
    return {
      x:horizontalAt(u,pose),
      y:y+pose.body+(curvature+pitch)*size*dpr+(heightPx-h)*.7,
      h,
    };
  }

  function sample(u,pose) {
    const next=section(u,pose);
    if (!carried || pose.p>=blendUntil) return next;
    const index=u*widthPx;
    const from=carried[Math.floor(index)], to=carried[Math.ceil(index)];
    const fraction=index%1;
    const weight=1-ease(pose.p/blendUntil);
    return {
      x:next.x+(from.x+(to.x-from.x)*fraction-next.x)*weight,
      y:next.y+(from.y+(to.y-from.y)*fraction-next.y)*weight,
      h:next.h+(from.h+(to.h-from.h)*fraction-next.h)*weight,
    };
  }
  const spray=sprays[gesture];
  const releases=cel?[4,5].map((index)=>{
    const scale=widthPx/cel.source[0];
    const [tx,ty]=cel.tails[index];
    const [px,py]=cel.tails[index-1];
    return {at:boundaries[index],x:x+(tx-cel.origin[0])*scale,y:y+(ty-cel.origin[1])*scale,
      main:index===4,power:index===4?1.10:.68,vx:clamp((tx-px)*.85,-24,24),vy:clamp((ty-py)*.38,-21,19)};
  }):[spray.at,...(spray.echo?[spray.echo]:[])].map((time,index)=>{
    const main=index===0;
    const axis=gesture==='land'?.63:species.tip[0]-(main?0:.035);
    const tailAt=(p)=>{
      const part=sample(axis,poseAt(p));
      return [part.x,part.y+part.h*(gesture==='land'?.84:species.tip[1])];
    };
    let at=time+phaseShift, dx=0, dy=0, force=0;
    for (const shift of [-.06,-.04,-.02,0,.02,.04,.06]) {
      const sample=time+phaseShift+shift;
      const before=tailAt(sample-.016);
      const after=tailAt(sample+.016);
      const vx=(after[0]-before[0])/(dpr*Math.max(.40,size));
      const vy=(after[1]-before[1])/(dpr*Math.max(.40,size));
      const speed=Math.hypot(vx,vy);
      if (speed>force) { at=sample; dx=vx; dy=vy; force=speed; }
    }
    const [tailX,tailY]=tailAt(at);
    return {
      at,x:tailX,y:tailY,main,
      power:clamp(.75+force*.095,.75,1.18)*(main?1:.62),
      vx:clamp(dx*12,-31,31),vy:clamp(dy*8,-21,19),
    };
  });
  image.after(canvas);
  image.classList.add('fish-moving');

  let frame, lastPose=poseAt(0);
  let sendRelease;
  let completeCel;
  const celDone=cel?new Promise(resolve=>{completeCel=resolve;}):undefined;
  const releasePoint=gesture==='catch'?new Promise(resolve=>{sendRelease=resolve;}):undefined;
  const stop = () => {
    cancelAnimationFrame(frame);
    sendRelease?.();
    completeCel?.();
    canvas.remove();
    image.classList.remove('fish-moving');
    playing.delete(image);
  };
  playing.set(image,{source,width,height,dpr,stop,
    snapshot:()=>cel?null:Array.from({length:widthPx+1},(_,i)=>sample(i/widthPx,lastPose))});
  const start = performance.now()+delay;
  let celElapsed=0,lastTick=start;
  function draw(now) {
    if (cel && now>start) {
      const nextBoundary=boundaries.find(at=>at*elapsedDuration>celElapsed+.02) ?? 1;
      celElapsed=Math.min(nextBoundary*elapsedDuration,celElapsed+Math.min(26,now-lastTick));
      lastTick=now;
    }
    const p=clamp((cel?celElapsed:now-start)/elapsedDuration,0,1);
    if (p===1 || !image.isConnected || image.getAttribute('src')!==source) { stop(); return; }
    const pose=lastPose=poseAt(p);
    context.clearRect(0,0,canvas.width,canvas.height);
    if (cel) {
      const frameIndex=boundaries.findLastIndex(at=>p+1e-6>=at);
      const [w,h]=cel.cell;
      const scale=widthPx/cel.source[0];
      canvas.dataset.cel=String(frameIndex);
      context.drawImage(atlas,frameIndex%4*w,Math.floor(frameIndex/4)*h,w,h,
        x-cel.origin[0]*scale,y-cel.origin[1]*scale,w*scale,h*scale);
    } else {
      let local=sample(0,pose);
      for (let column=0;column<widthPx;column+=2) {
        const strip = Math.min(2,widthPx-column);
        const next=sample((column+strip)/widthPx,pose);
        // Share rounded destination boundaries so compressed strips meet at whole pixels.
        const left=Math.round(local.x);
        const right=Math.round(next.x);
        if (right>left) context.drawImage(sprite,column,0,strip,heightPx,left,local.y,right-left,local.h);
        local=next;
      }
    }
    drawSplash(context,gesture,p,Math.max(.54,size)*dpr,releases);
    if (sendRelease && p>=releases[0].at) {
      const bounds=canvas.getBoundingClientRect();
      const {x,y}=releases[0];
      sendRelease({x:bounds.left+x*bounds.width/canvas.width,y:bounds.top+y*bounds.height/canvas.height});
      sendRelease=undefined;
    }
    frame = requestAnimationFrame(draw);
  }
  draw(start-delay);
  return releasePoint ?? celDone;
}
