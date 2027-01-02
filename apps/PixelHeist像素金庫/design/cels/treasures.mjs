// Pixel Heist: original procedural cels. Run through build_heist_game.symbols().
// Authored on a 42-dot grid. Moving parts are drawn back to front, never resampled.
import {readFileSync} from 'node:fs';
const pal = JSON.parse(readFileSync(new URL('../palette_heist.json',import.meta.url)));
const rgb = Object.fromEntries(Object.entries(pal).map(([k,v])=>[k,Buffer.from(v.slice(1)+'ff','hex')]));
const ink='ink0',dark='ink1',iron='steel0',slate='steel1',silver='steel2',light='steel3',snow='white',
  plum='purple0',violet='purple1',pink='purple2',blue='blue',aqua='cyan2',sea='cyan1',
  wine='red0',ruby='red1',red='red2',bronze='orange0',copper='orange1',amber='orange2',
  gold='gold0',lemon='gold1',ivory='cream';
const round=Math.round, tau=Math.PI*2;
const frames={};
// Sample the mechanism between keyed poses. A turn has zero velocity at reversal.
// Only mechanical coordinates are interpolated, every facet is rasterised afresh.
function sample(i,values,angle=false){
 const j=Math.floor(i),a=values[j],b=values[j+1]??a,t=i-j;
 const slope=(p,q)=>p*q<=0?0:2*p*q/(p+q);
 const m=slope(a-(values[j-1]??a),b-a),n=slope(b-a,(values[j+2]??b)-b);
 const v=a+(b-a)*t*t*(3-2*t)+t*(1-t)*((1-t)*m-t*n);
 return angle?v:round(v);
}
let ox,oy,w,h,data;
function begin(width,height,dx=0,dy=0){
 w=width; h=height; ox=dx;oy=dy;data=Buffer.alloc(w*h*4);
}
function dot(x,y,c){
 x=round(x)+ox;y=round(y)+oy;
 if(x<0||x>=w||y<0||y>=h)throw Error('cel overflow '+[x,y,w,h]);
 rgb[c].copy(data,(y*w+x)*4);
}
function box(x,y,a,b,c){for(let i=0;i<a;i++)for(let j=0;j<b;j++)dot(x+i,y+j,c)}
function line(x,y,X,Y,c){
 const n=Math.max(1,Math.ceil(Math.max(Math.abs(x-X),Math.abs(y-Y))));
 for(let i=0;i<=n;i++)dot(x+(X-x)*i/n,y+(Y-y)*i/n,c);
}
function poly(c,...pts){
 const ys=pts.filter((_,i)=>i%2);
 for(let y=Math.min(...ys);y<=Math.max(...ys);y++){
  const hits=[];
  for(let i=0;i<pts.length;i+=2){
   const j=(i+2)%pts.length,[x1,y1,x2,y2]=[pts[i],pts[i+1],pts[j],pts[j+1]];
   if(y>=Math.min(y1,y2)&&y<Math.max(y1,y2))hits.push(x1+(x2-x1)*(y-y1)/(y2-y1));
  }
  hits.sort((a,b)=>a-b);
  for(let i=0;i<hits.length;i+=2)for(let x=Math.ceil(hits[i]);x<=hits[i+1];x++)dot(x,y,c);
 }
 for(let i=0;i<pts.length;i+=2)line(pts[i],pts[i+1],pts[(i+2)%pts.length],pts[(i+3)%pts.length],c);
}
function cut(x,y,a,b,r,c){
 for(let i=0;i<b;i++){const d=Math.max(0,r-Math.min(i,b-1-i));box(x+d,y+i,a-d*2,1,c)}
}
function oval(x,y,a,b,c){
 for(let j=-b;j<=b;j++){
  const dx=Math.floor((a+.35)*Math.sqrt(1-(j/(b+.3))**2));box(x-dx,y+j,2*dx+1,1,c)
 }
}
function bolt(x,y,c){box(x-1,y-1,3,3,dark);box(x-1,y-1,2,2,c);dot(x-1,y-1,snow)}
function flare(x,y,r,c=ivory){
 if(r<1)return;
 box(x-r,y,r*2+1,1,c);box(x,y-r,1,r*2+1,c);
 if(r>2)cut(x-1,y-1,3,3,0,snow);
 dot(x,y,snow);
}
function shine(t,peak=7){return Math.max(0,4-Math.abs(t-peak)*2)}
function save(key){frames[key]=[w,h,data.toString('base64')]}
function card(n){
 begin(60,44);
 const [shade,base,mid,trim,spec]=[
  [dark,iron,slate,slate,silver],
  [wine,plum,violet,amber,ivory],
  ['night0','night1',slate,blue,aqua],
  ['cyan0','cyan0',sea,gold,ivory],
  ['night0',plum,violet,pink,'marble1']
 ][n];
 cut(0,0,60,44,3,ink);cut(1,1,58,42,3,shade);cut(2,2,56,40,3,base);
 // Recessed safe panel, concentric glow and machined corners.
 if(n){
  for(let y=3;y<40;y++)for(let x=4;x<56;x++){
   const r=(x-29.5)**2+1.23*(y-21)**2;
   if(r<362||r<435&&(x+y)%2===0)dot(x,y,mid);
   if(r>658&&n!==3)dot(x,y,shade);
  }
 }else{
  for(let x=4;x<57;x+=4)box(x,4,1,36,dark);
  oval(30,21,22,19,iron);
 }
 box(6,1,48,1,n?trim:silver);box(7,2,15,1,n?mid:slate);
 box(6,42,48,1,shade);box(1,7,1,30,n?mid:slate);
 for(const sx of [-1,1])for(const sy of [-1,1]){
  const X=a=>sx<0?a:59-a,Y=a=>sy<0?a:43-a;
  line(X(1),Y(7),X(7),Y(1),trim);
  line(X(2),Y(8),X(8),Y(2),shade);
  if(n){
   line(X(3),Y(10),X(3),Y(15),trim);
   line(X(10),Y(3),X(15),Y(3),trim);
   line(X(3),Y(10),X(10),Y(3),trim);
   box(X(5)-1,Y(5)-1,3,3,trim);dot(X(5),Y(5),spec);
   dot(X(3),Y(17),trim);dot(X(17),Y(3),trim);
  }else bolt(X(5),Y(5),slate);
 }
 if(n)box(9,1,9,1,spec);
 save('card'+n);
}
function ingot(x,y,flash){
 const p=(c,...a)=>poly(c,...a.map((v,i)=>v+(i%2?y:x)));
 p(ink,-10,6,-9,0,-5,-6,7,-6,10,1,10,4,6,7,-10,7);
 p(bronze,-9,5,-8,0,-5,-5,6,-5,9,1,9,4,6,6,-9,6);
 p(copper,5,0,6,-5,9,1,9,3,6,5);
 p(gold,-9,5,-7,-1,5,-1,6,5);
 p(lemon,-7,-1,-4,-5,6,-5,4,-1);
 p(ivory,-6,-2,-4,-5,2,-5,-2,-2);
 box(x-7,y-1,13,1,ivory);box(x-8,y+4,14,1,amber);
 line(x+5,y-1,x+6,y+4,lemon);line(x-7,y,x-9,y+5,lemon);
 // Stamped inset, bright bevel and an off-centre specular streak.
 box(x-3,y+1,5,2,copper);box(x-2,y+1,3,1,lemon);box(x-3,y+3,5,1,lemon);
 line(x+6,y-4,x+7,y,amber);box(x-5,y-4,4,1,snow);
 flare(x-4,y-3,flash);
}
function bars(i,win){
 const rise=win?sample(i,[0,-1,-2,0,4,9,12,10,7,3,0,-2,1,1,0]):sample(i,[0,-1,0,2,3,3,2,1,0,-1,0,0]);
 const push=win?sample(i,[0,0,0,1,2,3,4,4,3,2,1,0,0,0,0]):0;
 ingot(10-push,29,shine(i,4));ingot(30+push,29,shine(i,9));
 ingot(20,16-rise,shine(i,6));
}
function diamond(i,win,only){
 const width=only??(win?sample(i,[19,19,18,15,10,5,8,16,21,20,18,17,18,19,19]):sample(i,[19,18,16,14,12,14,16,18,19,20,19,19]));
 const y=win&&!only?sample(i,[0,1,2,1,0,-1,-2,-3,-3,-2,-1,1,2,1,0]):0;
 const x=v=>20+round(v*width/19);
 const p=(c,...a)=>poly(c,...a.map((v,j)=>j%2?v+y:x(v)));
 p(ink,-20,15,-12,4,12,4,20,15,0,38);
 p(blue,-18,15,-11,5,11,5,18,15,0,36);
 p(aqua,-18,14,-11,5,11,5,18,14);
 p('marble0',2,32,10,15,17,15);
 p('night1',9,23,13,15,17,15);
 p(aqua,-17,15,-9,15,-4,29);
 p(sea,-17,15,-12,15,-9,23);
 p(snow,-17,14,-11,6,-9,14);
 p(blue,-11,6,-4,6,-9,13);
 p(blue,4,6,11,6,9,14);
 p(light,11,6,16,13,10,12);
 p(snow,-8,14,-3,6,3,6,8,14);
 p(aqua,-8,15,8,15,0,35);
 p(blue,-7,16,0,22,0,34);
 p(snow,-7,16,-1,18,0,22);
 p(light,7,16,1,18,0,22);
 line(x(-17),14+y,x(17),14+y,snow);
 line(x(8),16+y,x(1),32+y,snow);
 line(x(-10),6+y,x(1),6+y,snow);
 if(!only)flare(x(i<7?-11:10),y+9,shine(i,win?8:5),aqua);
}
function watch(i,win,only,turn){
 const bend=win?sample(i,[0,0,1,2,3,4,5,5,5,4,2,0,-1,0,0]):0;
 const spin=turn??(win?sample(i,[0,0,-.04,-.07,.03,.17,.34,.63,.84,.92,1,1.04,1.02,1,1],true):sample(i,[0,0,.01,.02,.06,.12,.22,.4,.68,.91,1,1],true));
 if(!only||only==='top'||only==='bottom')for(const side of [-1,1])for(let k=0;k<3;k++){
  if(only&&(side<0)!==(only==='top'))continue;
  const x=20+(2-k)*bend*side,y=side>0?39-k*4:2+k*4;
  cut(x-8,y-2,17,5,2,ink);box(x-6,y-1,13,3,bronze);box(x-6,y-1,11,2,gold);
  box(x-3,y-1,7,3,copper);box(x-2,y-1,5,2,lemon);box(x-5,y-1,2,2,ivory);box(x-1,y-1,2,1,snow);
 }
 if(only&&only!=='case'&&only!=='back')return;
 cut(32,17,6,9,2,ink);box(34,18,3,6,copper);box(35,18,2,2,lemon);
 oval(20,21,15,15,ink);oval(20,21,14,14,bronze);oval(20,20,14,14,gold);
 oval(19,19,13,13,lemon);oval(20,20,12,12,copper);oval(20,20,11,11,dark);
 if(only==='back'){ // the movement, seen when the dial is out
  for(const [x,y,r,c] of [[16,17,5,bronze],[25,18,4,copper],[19,26,4,copper],[26,26,3,bronze]]){
   for(let j=0;j<8;j++)box(x+Math.cos(j*tau/8)*(r+1),y+Math.sin(j*tau/8)*(r+1),1,1,c);
   oval(x,y,r,r,c);oval(x,y,r-1,r-1,c===bronze?copper:amber);box(x-1,y-1,2,2,ink);
  }
  line(7,17,13,9,snow);return;
 }
 oval(20,20,10,10,ivory);oval(20,20,7,7,snow);
 for(let j=0;j<12;j++){
  const a=j*tau/12,dx=Math.sin(a),dy=-Math.cos(a);
  line(20+dx*9,20+dy*9,20+dx*(j%3?9:7),20+dy*(j%3?9:7),bronze);
 }
 for(const [a,l] of [[-.15+spin,6],[.14+spin*2,8]]){
  const x=round(20+l*Math.sin(a*tau)),y=round(20-l*Math.cos(a*tau));
  line(20,20,x,y,ink);line(20,21,x,y+1,ink)
 }
 box(19,19,3,3,ruby);dot(20,20,lemon);
 line(7,17,13,9,snow);box(15,7,6,1,snow);box(29,28,2,2,ivory);
 if(!only)flare(11,11,shine(i,win?8:6));
}
function pearl(x,y){
 cut(x-3,y-3,7,7,2,ink);cut(x-2,y-2,5,5,1,silver);
 cut(x-2,y-2,5,4,1,light);box(x-1,y-2,2,3,snow);dot(x-2,y,snow);
}
function necklace(i,win,only,shut){
 const rise=win?sample(i,[0,0,-1,-2,-1,3,8,14,19,15,10,5,0,-1,0]):sample(i,[0,0,-1,0,2,4,5,4,2,1,0,0]);
 const lid=shut??(win?sample(i,[0,2,7,12,9,5,2,0,0,0,0,1,1,0,0]):sample(i,[0,1,3,6,3,1,0,0,0,0,0,0]));
 if(only!=='pendant'){
 cut(2,21,38,19,5,ink);cut(3,22,36,17,5,wine);cut(3,25,36,11,3,ruby);
 cut(3,23,36,10,3,red);cut(4,22,34,9,3,gold);cut(5,22,32,8,3,wine);
 box(7,32,28,1,amber);box(6,33,7,1,ivory);
 cut(17,31,8,7,1,bronze);box(18,31,6,5,gold);box(18,31,6,1,ivory);box(20,33,2,2,ink);
 cut(3,2+lid,36,22-lid,5,ink);cut(4,3+lid,34,20-lid,4,ruby);
 cut(5,3+lid,31,11,4,red);box(9,4+lid,13,1,'skin1');line(6,9+lid,10,5+lid,ivory);
 cut(4,10+lid,34,14,3,gold);cut(5,11+lid,32,12,3,wine);
 box(8,10+lid,16,1,ivory);box(9,13+lid,24,2,ruby);
 }
 if(only==='box')return;
 if(!only)for(const s of [-1,1])for(let k=0;k<4;k++){
  const x=21+s*[13,12,9,5][k],y=[16,21,25,27][k]-round(rise*(k+1)/4);
  pearl(x,y);
 }
 const y=28-rise;
 poly(ink,14,y-2,17,y-6,25,y-6,28,y-2,27,y+3,21,y+8,15,y+3);
 poly(gold,15,y-2,18,y-5,24,y-5,27,y-2,26,y+3,21,y+7,16,y+3);
 poly(plum,16,y-2,18,y-4,24,y-4,26,y-2,25,y+2,21,y+6,17,y+2);
 poly(pink,16,y-1,18,y-4,24,y-4,22,y+2,19,y+3);
 poly(violet,24,y-3,25,y+1,21,y+5);
 box(18,y-3,4,2,snow);dot(17,y-1,ivory);dot(23,y+2,'marble1');
 if(!only)flare(18,y-3,shine(i,win?8:6),'marble1');
}
// Each low-value dial retains its distinct outer shape. Rotation is in the indices,
// with a second track for the stone clearing or sinking back into the setting.
function dial(n,i,win,only,turn){
 const spin=turn??(win?sample(i,[0,-.015,-.03,0,.066,.15,.22,.31,.42,.46,.51,.54,.52,.5,.5],true):
  sample(i,[0,.005,.018,.034,.056,.09,.105,.12,.135,.129,.125,.125],true));
 const hop=win?sample(i,[0,-1,-2,-1,0,3,6,8,10,7,3,0,-1,0,0]):sample(i,[0,0,-1,0,1,2,1,0,-1,0,0,0]);
 const y=21-hop;
 const twist=win?Math.sin(i*Math.PI/7)*Math.sin(i*Math.PI/14):0;
 const stone=[null,red,aqua,'green2',gold][n];
 function rim(r,c,dy=0){
  if(n===1)oval(20,21+dy,r-1,r,c);
  if(n===2)cut(20-r,21-r+dy,2*r+1,2*r+1,Math.floor(r*.42),c);
  if(n===3)poly(c,18,20-r+dy,22,20-r+dy,20+r,16+r+dy,18+r,20+r+dy,22-r,20+r+dy,20-r,16+r+dy);
  if(n===4){
   const pts=[];
   for(let j=0;j<12;j++){
    const a=j*tau/12,d=r*(j%2?.88:1);
    pts.push(round(20+Math.sin(a)*d),round(21+dy-Math.cos(a)*d));
   }poly(c,...pts)
  }
 }
 if(only!=='gem'){
 rim(18,ink,1);rim(18,ink);rim(17,slate);rim(16,silver,-1);rim(14,dark);
 rim(13,iron);rim(11,ink);rim(10,dark);
 if(n!==3)for(let j=0;j<16;j++){
  const a=tau*(j/16+spin),x=Math.sin(a),Y=-Math.cos(a),r=n===4?12:13;
  line(20+r*x,21+r*Y,20+(r-(j%2?1:2))*x,21+(r-(j%2?1:2))*Y,j%2?slate:light);
 }
 if(n===3)for(const s of [-1,1])for(let j=0;j<4;j++)box(20+s*(7+j*2)-1,16+j*4,2,2,light);
 if(n===3){box(19,5,3,1,light);line(5,31,8,25,light)}
 else {line(7,12,12,7,light);box(15,5,6,1,light)}
 }
 if(only==='rim')return;
 if(n===1){
  const dx=round(twist*6);ox+=dx;oval(20,y,10,12,ink);oval(20,y,9,11,wine);oval(20,y-1,8,10,ruby);
  poly(red,12,y-2,16,y-9,22,y-10,26,y-6,21,y-4,15,y+3);
  poly(red,20,y+8,26,y+1,27,y+5,24,y+8);line(14,y-4,18,y-8,'skin1');box(16,y-7,4,2,snow);ox-=dx;
 }else if(n===2){
  const shift=win?sample(i,[0,0,0,0,0,3,6,7,4,1,0,-2,-1,0,0]):0;ox+=shift;
  for(let k=-6;k<=6;k+=4)for(const s of [-1,1]){
   box(20+k,y+s*10-1,2,3,light);box(20+s*10-1,y+k,3,2,light)
  }
  cut(10,y-10,21,21,2,ink);cut(11,y-9,19,19,2,sea);cut(11,y-9,18,17,1,aqua);
  cut(14,y-6,13,13,1,sea);box(15,y-5,11,11,blue);poly(aqua,15,y-5,25,y-5,15,y+5);
  box(12,y-8,9,1,snow);box(13,y-7,1,4,snow);dot(24,y+4,aqua);ox-=shift;
 }else if(n===3){
  poly(ink,20,y-12,32,y+11,8,y+11);poly('green0',20,y-10,30,y+10,10,y+10);
  poly('green2',20,y-9,20,y+3,11,y+8);poly('green',20,y-6,26,y+7,15,y+7);
  line(14,y+7,25,y+7,'green2');line(16,y,19,y-6,snow);
 }else{
  const pts=[];
  for(let j=0;j<10;j++){
   const a=j*tau/10+(win?spin*2*tau:0),r=j%2?6:12;
   pts.push([round(20+r*Math.sin(a)),round(y-r*Math.cos(a))])
  }
  for(let j=0;j<10;j++)poly(j%2?copper:gold,20,y,...pts[j],...pts[(j+1)%10]);
  for(let j=0;j<10;j++)line(...pts[j],...pts[(j+1)%10],j<2||j>=7?lemon:bronze);
  cut(17,y-3,7,7,2,amber);box(18,y-2,4,2,lemon);dot(19,y-2,snow);
 }
 if(!only)flare(n===2?13:17,y-(n===3?2:6),Math.max(0,shine(i,win?8:5)-1),stone);
}
function wild(i,win,only,eyes=0){
 // Masked lookout behind an alarm shutter. The brass lettering stays on the sill.
 const jump=win?sample(i,[0,-2,-5,-8,-3,1,4,3,2,1,0,-2,-1,0,0]):sample(i,[0,-1,-2,-3,-2,0,1,1,0,0,0,0]);
 const glance=only?(eyes==='l'?-3:eyes==='r'?3:0):win?0:sample(i,[0,-1,-2,-2,-1,0,1,2,2,1,0,0]);
 if(!only||only==='back'){
 cut(0,0,60,44,3,ink);cut(1,1,58,42,3,pink);cut(2,2,56,40,2,plum);
 for(let a=0;a<6;a++)box(3,4+a*4,54,2,violet);
 for(const x of [3,54]){box(x,3,3,27,light);box(x+1,4,1,26,silver)}
 }
 const Y=19-(only?0:jump);
 if(!only||only==='head'){
 oval(29,Y+3,20,20,ink);oval(29,Y+3,19,19,iron);oval(29,Y+3,17,18,dark);
 for(let k=-2;k<=2;k++)line(29+k*4,Y-14,29+k*7,Y-6,iron);
 cut(10,Y-9,40,10,3,ink);cut(11,Y-8,38,8,2,slate);
 box(14,Y-8,30,1,silver);
 for(let j=0;j<8;j++)box(14+4*j,Y-7,2,5,iron);
 for(const s of [-1,1]){
  const x=29+s*9;
  oval(x,Y+2,10,10,ink);oval(x,Y+2,9,9,silver);oval(x,Y+3,9,8,iron);oval(x,Y+2,8,8,ink);
  oval(x,Y+2,7,7,amber);oval(x,Y+1,6,6,lemon);
  if(eyes==='s'){cut(x-7,Y-6,15,16,4,iron);box(x-7,Y+2,15,2,ink);box(x-6,Y-5,10,1,silver)}
  else if(only?eyes!=='f':!win||i<5||i>9)cut(x-2+glance,Y-2,5,8,2,wine);
  else {oval(x,Y+1,5,5,ivory);oval(x,Y+1,4,4,snow)}
  if(eyes!=='s'){box(x-4,Y-3,4,2,snow);box(x-5,Y-1,2,2,ivory)}
 }
 }
 if(only&&only!=='sill')return;
 cut(1,29,58,14,2,ink);box(3,31,54,10,'night0');box(4,41,52,1,violet);
 const letters=['1000110001101011010101010','111010010010111','100100100100111','110101101101110'];
 let x=13;
 for(const b of letters){
  const a=b.length/5;
  for(let j=0;j<b.length;j++)if(b[j]==='1'){
   const y=31+Math.floor(j/a)*2;
   box(x+(j%a)*2,y,2,2,y===31?snow:y<36?lemon:gold);
  }
  x+=a*2+2;
 }
 for(const base of [3,47])for(let j=0;j<3;j++){
  const x=base+j*3,y=26+(j===1?0:1);
  cut(x,y,4,6,1,ink);box(x+1,y+1,2,3,slate);dot(x+1,y+1,light)
 }
}
for(let n=0;n<5;n++)card(n);
const actions={H1:bars,H2:diamond,H3:watch,H4:necklace,W:wild};
for(let j=1;j<=4;j++)actions['L'+j]=(i,win)=>dial(j,i,win);
for(const [name,act] of Object.entries(actions)){
 const tile=name==='W',W=tile?60:42,H=tile?44:42;
 begin(W,H);act(0,false);save(name);
 const still=data;
 for(const win of [true,false]){
  const count=win?29:12, size=win?56:58;
  const dx=tile?8:(size-W)/2,dy=tile?8:(size-H)/2;
  for(let j=0;j<count;j++){
   begin(W+2*dx,H+2*dy,dx,dy);
   act(win?j/2:j,win);
   if(!j||j===count-1)for(let y=0;y<H;y++){
    const a=((dy+y)*w+dx)*4;
    if(!data.subarray(a,a+W*4).equals(still.subarray(y*W*4,(y+1)*W*4)))throw Error('seam '+name+' '+j+' '+y);
   }
   save(name+(win?'a':'i')+(j+1));
  }
 }
}
// The pieces heist_capers.py takes the loot apart with: each on its own, at its place in the resting picture.
const piece=(key,draw,W=42,H=42)=>{begin(W+16,H+16,8,8);draw();save('p_'+key)};
piece('H1_bar',()=>ingot(20,16,0));
for(let v=2;v<=21;v++)piece('H2_w'+v,()=>diamond(0,true,v));
for(const k of ['top','bottom','back'])piece('H3_'+k,()=>watch(0,true,k,0));
for(let k=0;k<24;k++)piece('H3_case'+k,()=>watch(0,true,'case',k/24));
for(let k=0;k<=12;k++)piece('H4_box'+k,()=>necklace(0,true,'box',k));
piece('H4_shut',()=>{ // the lid right down
 necklace(0,true,'box',12);
 cut(2,13,38,16,5,ink);cut(3,14,36,14,4,ruby);cut(4,14,34,10,4,red);
 box(9,15,15,1,'skin1');line(5,20,9,16,ivory);box(3,25,36,2,gold);box(5,25,20,1,ivory);box(3,27,36,1,bronze);
 cut(17,25,8,9,1,bronze);box(18,26,6,6,gold);box(18,26,6,1,ivory);box(20,28,2,3,ink);
});
piece('H4_pearl',()=>pearl(21,21));
piece('H4_gem',()=>necklace(0,true,'pendant',0));
for(let n=1;n<=4;n++){
 for(let k=0;k<6;k++)piece('L'+n+'_rim'+k,()=>dial(n,0,true,'rim',k/48));
 piece('L'+n+'_gem',()=>dial(n,0,true,'gem',0));
}
piece('W_back',()=>wild(0,true,'back'),60,44);
piece('W_sill',()=>wild(0,true,'sill'),60,44);
for(const e of ['c','l','r','f','s'])piece('W_head_'+e,()=>wild(0,true,'head',e),60,44);
process.stdout.write(JSON.stringify(frames));
