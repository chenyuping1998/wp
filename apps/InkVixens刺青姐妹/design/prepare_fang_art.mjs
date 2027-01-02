// Mechanical atlas extraction and placement; original generated artwork is preserved.
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const source=path.join(root,'design/source/fang_delivery'),runtime=path.join(root,'static/assets/sprites');
const require=createRequire('E:/stake/tools/gen/package.json'),{PNG}=require('pngjs'),{Resvg}=require('@resvg/resvg-js');
const blank=(w,h)=>new PNG({width:w,height:h});
const read=p=>PNG.sync.read(fs.readFileSync(p));
const save=(p,img)=>{fs.mkdirSync(path.dirname(p),{recursive:true});fs.writeFileSync(p,PNG.sync.write(img));};
function crop(p,x,y,w,h){const q=blank(w,h);for(let row=0;row<h;row++)p.data.copy(q.data,row*w*4,((y+row)*p.width+x)*4,((y+row)*p.width+x+w)*4);return q;}
function trim(p){let x0=p.width,y0=p.height,x1=0,y1=0;for(let y=0;y<p.height;y++)for(let x=0;x<p.width;x++)if(p.data[(y*p.width+x)*4+3]>60){x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);}x0=Math.max(0,x0-2);y0=Math.max(0,y0-2);x1=Math.min(p.width-1,x1+2);y1=Math.min(p.height-1,y1+2);return crop(p,x0,y0,x1-x0+1,y1-y0+1);}
function draw(dst,src,dx,dy,dw,dh){
 for(let y=Math.max(0,Math.floor(dy));y<Math.min(dst.height,Math.ceil(dy+dh));y++)for(let x=Math.max(0,Math.floor(dx));x<Math.min(dst.width,Math.ceil(dx+dw));x++){
  const sx=Math.max(0,Math.min(src.width-1,(x-dx+.5)*src.width/dw-.5)),sy=Math.max(0,Math.min(src.height-1,(y-dy+.5)*src.height/dh-.5));
  const x0=Math.floor(sx),y0=Math.floor(sy),fx=sx-x0,fy=sy-y0;let a=0,r=0,g=0,b=0;
  for(const [xx,yy,k]of [[x0,y0,(1-fx)*(1-fy)],[Math.min(x0+1,src.width-1),y0,fx*(1-fy)],[x0,Math.min(y0+1,src.height-1),(1-fx)*fy],[Math.min(x0+1,src.width-1),Math.min(y0+1,src.height-1),fx*fy]]){const i=(yy*src.width+xx)*4,aa=src.data[i+3]/255*k;a+=aa;r+=src.data[i]*aa;g+=src.data[i+1]*aa;b+=src.data[i+2]*aa;}
  if(a<.005)continue;const i=(y*dst.width+x)*4,da=dst.data[i+3]/255,oa=a+da*(1-a);
  dst.data[i]=(r+dst.data[i]*da*(1-a))/oa;dst.data[i+1]=(g+dst.data[i+1]*da*(1-a))/oa;dst.data[i+2]=(b+dst.data[i+2]*da*(1-a))/oa;dst.data[i+3]=oa*255;
 }
}
function fitted(p,size=256,margin=12){const q=blank(size,size),t=trim(p),k=Math.min((size-margin*2)/t.width,(size-margin*2)/t.height);draw(q,t,(size-t.width*k)/2,(size-t.height*k)/2,t.width*k,t.height*k);return q;}
function svg(body,w=256,h=256){const s=`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">${body}</svg>`;return{source:s,image:PNG.sync.read(new Resvg(s,{font:{fontFiles:[path.join(root,'static/fonts/Nunito.ttf'),path.join(root,'static/fonts/LilitaOne.ttf')],loadSystemFonts:false}}).render().asPng())};}
const symbolDir=path.join(runtime,'fangSymbols');
for(const n of ['h2','h3','h4']){const version=fs.existsSync(path.join(source,'symbols',n+'_v2.png'))?'v2':'v1';save(path.join(symbolDir,n+'.png'),fitted(read(path.join(source,'symbols',n+'_'+version+'.png'))));}
const coffin=read(path.join(source,'symbols/h1_parts_v2.png')),half=Math.floor(coffin.width/2);
const coffinPart=p=>{const q=blank(256,256);draw(q,trim(p),46,12,164,232);return q;};
const body=coffinPart(crop(coffin,0,0,half,coffin.height)),lid=coffinPart(crop(coffin,half,0,coffin.width-half,coffin.height));
save(path.join(symbolDir,'coffin_body.png'),body);save(path.join(symbolDir,'coffin_lid.png'),lid);
const h1=blank(256,256);draw(h1,body,0,0,256,256);draw(h1,lid,0,0,256,256);save(path.join(symbolDir,'h1.png'),h1);
// Moon parts use the exact same art as the introduction; the game animates them separately.
const moon=read(path.join(source,'intro/moon_body_v1.png')),wing=read(path.join(source,'intro/wing_left_v1.png'));
save(path.join(symbolDir,'moon.png'),fitted(moon));
const s=blank(256,256);draw(s,wing,1,48,128,128);
const mirror=blank(wing.width,wing.height);for(let y=0;y<wing.height;y++)for(let x=0;x<wing.width;x++)wing.data.copy(mirror.data,(y*wing.width+x)*4,(y*wing.width+wing.width-1-x)*4,(y*wing.width+wing.width-x)*4);
draw(s,mirror,127,48,128,128);draw(s,moon,47,28,162,190);save(path.join(symbolDir,'s.png'),s);
// Editable, deterministic lettering extends the game's native UI graphic system.
const stone=`<defs><linearGradient id="stone" x2=".3" y2="1"><stop stop-color="#786b86"/><stop offset=".35" stop-color="#54495f"/><stop offset="1" stop-color="#3f354d"/></linearGradient></defs><rect x="17" y="17" width="222" height="222" rx="27" fill="#4b4560"/><rect x="22" y="19" width="212" height="211" rx="24" fill="url(#stone)" stroke="#b2a6c2" stroke-width="3"/><path d="M34 42q7-10 17 0q9-13 17-2l-4 12-13-6-12 7z" fill="#83253e"/>`;
save(path.join(symbolDir,'letter_plate.png'),svg(stone).image);
for(const [i,letter]of ['A','K','Q','J','10'].entries()){
 const text=`<text x="128" y="183" text-anchor="middle" font-family="Lilita One" font-weight="400" font-size="${letter==='10'?143:170}" fill="#231a3a" stroke="#51415f" stroke-width="2">${letter}</text>`;
 const a=svg(stone+text),part=svg(text);save(path.join(symbolDir,`l${i+1}.png`),a.image);save(path.join(symbolDir,`l${i+1}_letter.png`),part.image);
 save(path.join(symbolDir,`l${i+1}_plate.png`),svg(stone+`<g opacity=".23">${text}</g>`).image);
 fs.mkdirSync(path.join(source,'symbols/native'),{recursive:true});fs.writeFileSync(path.join(source,'symbols/native',`l${i+1}.svg`),a.source);
}
const coin=svg(`<defs><radialGradient id="s"><stop stop-color="#e9edf4"/><stop offset=".7" stop-color="#959db3"/><stop offset="1" stop-color="#53576d"/></radialGradient></defs><circle cx="128" cy="128" r="110" fill="url(#s)" stroke="#cfe3e8" stroke-width="6"/><circle cx="128" cy="128" r="91" fill="#5c1d35" stroke="#e6dce9" stroke-width="4"/><circle cx="128" cy="128" r="73" fill="#bac0cf" stroke="#6c657c" stroke-width="5"/>`);
save(path.join(symbolDir,'p.png'),coin.image);save(path.join(symbolDir,'x.png'),svg(`<rect x="15" y="15" width="226" height="226" rx="22" fill="#231a3a" stroke="#4b4560" stroke-width="5"/><path d="M25 43L43 25M25 59L59 25" stroke="#655771" opacity=".4"/>`).image);
// Body pieces are positioned on the template's common 1024×1536 canvas.
const atlas=read(path.join(source,'mascot/count_parts_atlas_v1.png')),cw=Math.floor(atlas.width/4);
const layers=path.join(source,'mascot/layers');fs.mkdirSync(layers,{recursive:true});
const raw=[];
for(let row=0;row<3;row++)for(let col=0;col<4;col++){
 const y=[0,350,770][row],bottom=[350,770,atlas.height][row];
 let x=col*cw,right=col===3?atlas.width:(col+1)*cw;if(row===2&&col===0)right=345;if(row===2&&col===1)x=345;
 raw.push(crop(atlas,x,y,right-x,bottom-y));
}
// Keep the atlas' open trouser sockets behind the continuous leg tops.
const pants=trim(raw[5]);raw[5]=crop(pants,0,0,pants.width,Math.round(pants.height*.76));
const pieces=[['head',0,[365,198,294,330]],['head_blink',1,[365,198,294,330]],['head_laugh',2,[365,198,294,330]],['head_scared',3,[365,198,294,330]],['torso',4,[362,510,300,445]],['pelvis',5,[400,880,224,150]],['arm_l',6,[225,573,174,492]],['arm_r',7,[625,573,174,492]],['cape_back',8,[160,390,704,1060]],['leg_l',9,[335,930,164,520]],['leg_r',10,[525,930,164,520]],['neck',11,[478,478,68,145]]];
const made={};
for(const [name,index,rect]of pieces){const q=blank(1024,1536);draw(q,index<4?raw[index]:trim(raw[index]),...rect);save(path.join(layers,name+'.png'),q);made[name]=q;}
const order=['cape_back','leg_l','leg_r','pelvis','neck','torso','arm_l','arm_r','head'];
const assembled=blank(1024,1536);for(const name of order)draw(assembled,made[name],0,0,1024,1536);save(path.join(source,'mascot/assembled_v1.png'),assembled);
const joints={ground:[512,1450],hip:[512,940],belly:[512,835],chest:[512,700],neckBase:[512,550],headBase:[512,513],headTop:[512,213],shoulderL:[370,590],shoulderR:[654,590],elbowL:[310,808],elbowR:[714,808],wristL:[280,980],wristR:[744,980],handTipL:[268,1053],handTipR:[756,1053],hipL:[450,965],hipR:[574,965],kneeL:[400,1138],kneeR:[624,1138],ankleL:[440,1384],ankleR:[584,1384],toeL:[355,1432],toeR:[669,1432],capeTop:[512,540],capeHem:[[175,1440],[512,1450],[849,1440]]};
fs.writeFileSync(path.join(source,'mascot/joints.json'),JSON.stringify(joints,null,2));
fs.writeFileSync(path.join(source,'mascot/layers.json'),JSON.stringify({order:order.filter(n=>n!=='cape_back')}));
fs.writeFileSync(path.join(source,'mascot/mascot.json'),JSON.stringify({name:'fangCount',spine:'4.2',scale:.5,reels:'left',grid:26}));
// Matching Wild bust assembled from the same head, cravat and collar, not a different Count.
const bust=(face)=>{const q=blank(256,256),cape=trim(raw[8]);draw(q,crop(cape,0,0,cape.width,Math.round(cape.height*.33)),8,82,240,132);draw(q,trim(raw[4]),63,144,130,186);draw(q,raw[face],54,0,148,177);return q;};
for(const [name,index]of [['w',0],['w_blink',1],['w_laugh',2],['w_scared',3]])save(path.join(symbolDir,name+'.png'),bust(index));
save(path.join(runtime,'fangFrame/frame_edge.png'),read(path.join(source,'frame/frame_edge_v1.png')));
save(path.join(runtime,'fangFrame/frame_bg.png'),svg(`<rect width="1280" height="1280" rx="28" fill="#170f26" fill-opacity=".84"/>`,1280,1280).image);
console.log('Prepared Fang symbols, matching Wild expressions, common-canvas mascot layers and frame.');
