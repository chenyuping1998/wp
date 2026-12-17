export type Rect={x:number;y:number;width:number;height:number};
export type Ink={left:number;top:number;right:number;bottom:number};
export type BrandBox=Rect&{ink:Rect;side:'left'|'right';backgroundOverlap:number};
const area=(a:Rect,b:Rect)=>Math.max(0,Math.min(a.x+a.width,b.x+b.width)-Math.max(a.x,b.x))*Math.max(0,Math.min(a.y+a.height,b.y+b.height)-Math.max(a.y,b.y));
export function projectSceneObjects(canvas:{width:number;height:number},objects:Rect[]):Rect[]{
 const s=Math.max(canvas.width/1920,canvas.height/1080)*1.03,slackX=1920*s-canvas.width,slackY=1080*s-canvas.height;
 const dx=Math.min(slackX*.35,1920*s*.03*.35),dy=Math.min(slackY*.35,1080*s*.03*.35);
 return objects.map(r=>({x:r.x*s-slackX/2-dx-4,y:r.y*s-slackY/2-dy-4,width:r.width*s+2*dx+8,height:r.height*s+2*dy+8}));
}
/** Search fixed corner slots against full-loop prop unions. No per-frame jitter. */
export function pickCornerBrand(canvas:{width:number;height:number},ink:Ink,hard:Rect[],background:Rect[],preferred:'left'|'right'):BrandBox|null{
 const margin=canvas.width<600?12:18,maxWidth=Math.min(240,canvas.width<600?canvas.width*.48:canvas.width*.21);
 const widths=[maxWidth,maxWidth*.88,maxWidth*.76,maxWidth*.65,112,104,96].filter((w,i,a)=>w>=96&&w<=maxWidth&&a.indexOf(w)===i);
 let fallback:BrandBox|null=null,best=Infinity;
 for(const visibleWidth of widths){
  const width=visibleWidth/(ink.right-ink.left),height=width*706/1853,inkH=height*(ink.bottom-ink.top);
  for(const side of [preferred,preferred==='left'?'right':'left'] as const){
   const left=side==='left'?margin:canvas.width-margin-visibleWidth;
   // The inner-left header slot can clear a clock without stealing HUD space.
   for(const ix of side==='left'?[left,112,hard[0].x-visibleWidth-12]:[left,canvas.width*.5,hard[0].x+hard[0].width+12])for(const top of [8,36,64,92,120,148,176,184,204]){
    if(top+inkH>canvas.height*.32||ix<margin||ix+visibleWidth>canvas.width-margin)continue;
    const box={x:ix,y:top,width:visibleWidth,height:inkH};
    if(hard.some(r=>area(box,{x:r.x-5,y:r.y-5,width:r.width+10,height:r.height+10})>0))continue;
    const overlap=background.reduce((sum,r)=>sum+area(box,r),0)/(visibleWidth*inkH);
    const candidate:BrandBox={x:ix-width*ink.left,y:top-height*ink.top,width,height,ink:box,side,backgroundOverlap:overlap};
    if(overlap===0)return candidate;
    const cost=overlap*100+top/canvas.height+(side===preferred?0:.3)+(maxWidth-visibleWidth)/maxWidth;
    if(cost<best){best=cost;fallback=candidate;}
   }
  }
 }
 return fallback&&fallback.backgroundOverlap<.08?fallback:null;
}
