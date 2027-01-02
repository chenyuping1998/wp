// Native UI textures: retain the established wheel geometry and editable vectors.
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';import {createRequire} from 'node:module';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),out=path.join(root,'static/assets/sprites/fangUi'),source=path.join(root,'design/source/fang_delivery/ui_native');
fs.mkdirSync(out,{recursive:true});fs.mkdirSync(source,{recursive:true});
const req=createRequire('E:/stake/tools/gen/package.json'),{Resvg}=req('@resvg/resvg-js');
const embed=file=>'data:image/png;base64,'+fs.readFileSync(file).toString('base64');
const wing=embed(path.join(root,'static/assets/sprites/fangIntro/wing_left_v1.png'));
const P=['#9bcbd7','#ac7bd3','#e67391','#ffd34e'];
const defs=`<defs><linearGradient id="stone" x2=".2" y2="1"><stop stop-color="#766d89"/><stop offset=".3" stop-color="#4b4560"/><stop offset=".75" stop-color="#2a2538"/><stop offset="1" stop-color="#5c526f"/></linearGradient><linearGradient id="silver" x2=".7" y2="1"><stop stop-color="#e0e5f1"/><stop offset=".35" stop-color="#9fa6bd"/><stop offset=".7" stop-color="#5a526e"/><stop offset="1" stop-color="#cfe3e8"/></linearGradient><radialGradient id="ruby" cx=".35" cy=".25"><stop stop-color="#f38ca5"/><stop offset=".4" stop-color="#b3203a"/><stop offset="1" stop-color="#4b1229"/></radialGradient><radialGradient id="haze"><stop stop-color="#a557a1" stop-opacity=".6"/><stop offset=".45" stop-color="#5a2a82" stop-opacity=".22"/><stop offset="1" stop-color="#231a3a" stop-opacity="0"/></radialGradient></defs>`;
function write(name,w,h,body){const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${defs}${body}</svg>`;fs.writeFileSync(path.join(source,name+'.svg'),svg);fs.writeFileSync(path.join(out,name+'.png'),new Resvg(svg,{font:{fontFiles:[path.join(root,'static/fonts/LilitaOne.ttf'),path.join(root,'static/fonts/Nunito.ttf')],loadSystemFonts:false}}).render().asPng());return name+'.png';}
const text=(s,x,y,size,fill='#cfe3e8')=>`<text x="${x}" y="${y}" text-anchor="middle" font-family="Lilita One" font-size="${size}" fill="${fill}" stroke="#231a3a" stroke-width="${size*.055}" paint-order="stroke">${s}</text>`;
function pane(w,h,caption=''){return`<path d="M${w*.07} ${h*.08}H${w*.93}L${w*.98} ${h*.25}V${h*.75}L${w*.93} ${h*.94}H${w*.07}L${w*.02} ${h*.75}V${h*.25}Z" fill="url(#stone)" stroke="url(#silver)" stroke-width="${h*.025}"/><path d="M${w*.1} ${h*.18}H${w*.9}M${w*.1} ${h*.85}H${w*.9}" stroke="#b3203a" stroke-width="${h*.03}"/>${caption?text(caption,w/2,h*.48,h*.27):''}`;}
const map={};
map.mummyArch=write('bat_arch',1600,860,`<path d="M60 820Q120 430 430 275Q650 100 800 55Q950 100 1170 275Q1480 430 1540 820L1410 690Q1300 650 1180 760L1095 560Q970 600 800 820Q630 600 505 560L420 760Q300 650 190 690Z" fill="url(#stone)" stroke="url(#silver)" stroke-width="18"/><path d="M60 820A740 740 0 0 1 1540 820" fill="none" stroke="url(#silver)" stroke-width="25"/><path d="M210 820A590 590 0 0 1 1390 820" fill="none" stroke="#b3203a" stroke-width="17"/>`);
map.mummyPlate=write('bat_crest',640,640,`<circle cx="320" cy="320" r="294" fill="url(#silver)"/><circle cx="320" cy="320" r="265" fill="#b3203a"/><circle cx="320" cy="320" r="240" fill="#231a3a" stroke="#716382" stroke-width="8"/><path d="M175 125L225 145L320 85L415 145L465 125L443 175L320 130L197 175Z" fill="#a4a7bc"/>`);
map.mummyPointer=write('bat_fang_pointer',180,240,`<path d="M24 15Q90 0 156 15L124 90L90 235L56 90Z" fill="url(#silver)" stroke="#3b2349" stroke-width="8"/><path d="M53 28L90 42L127 28L107 82H73Z" fill="#b3203a"/>`);
for(const [key,name,lit]of [['mummyButton','bat_button',false],['mummyButtonLit','bat_button_lit',true]])map[key]=write(name,420,420,`<path d="M25 250Q10 80 135 115L210 185L285 115Q410 80 395 250L330 220L300 300L210 270L120 300L90 220Z" fill="url(#silver)"/><circle cx="210" cy="210" r="148" fill="url(#silver)"/><circle cx="210" cy="210" r="128" fill="url(#ruby)" stroke="${lit?'#f7bfd2':'#721d35'}" stroke-width="9"/><path d="M135 130Q175 85 243 109" stroke="#ffc8d4" stroke-opacity=".6" stroke-width="16" fill="none" stroke-linecap="round"/>`);
for(const [key,n,c]of [['mummyTile','tile_normal','#39274b'],['mummyTileHot','tile_hot','#8f2948'],['mummyTileTop','tile_top','#672e89']])map[key]=write(n,360,300,`<path d="M20 20Q180-20 340 20L248 283Q180 270 112 283Z" fill="${c}" stroke="#a79bb5" stroke-width="9"/>`);
for(let level=1;level<=4;level++){
 let body='';const r=500,cx=512,cy=512,step=Math.PI/6;
 for(let i=0;i<12;i++){const a=-Math.PI/2+(i-.5)*step,b=a+step;body+=`<path d="M${cx} ${cy}L${cx+Math.cos(a)*r} ${cy+Math.sin(a)*r}A${r} ${r} 0 0 1 ${cx+Math.cos(b)*r} ${cy+Math.sin(b)*r}Z" fill="${i===0&&level<4?P[level-1]:i%2?'#2a1c38':'#3d2947'}" stroke="${P[level-1]}" stroke-width="5"/>`;}
 body+=`<circle cx="512" cy="512" r="118" fill="#231a3a" stroke="${P[level-1]}" stroke-width="12"/>`;
 if(level===1)body+=`<circle cx="512" cy="512" r="78" fill="#2a2538" stroke="#9bcbd7" stroke-width="9"/>`;
 else if(level===2)body+=`<path d="M512 434A78 78 0 0 1 512 590Z" fill="${P[1]}"/>`;
 else body+=`<circle cx="512" cy="512" r="78" fill="${P[level-1]}"/>${level===3?'<ellipse cx="480" cy="512" rx="25" ry="78" fill="#231a3a"/>':''}`;
 map['mummySunDisc'+level]=write('moon_disc_'+level,1024,1024,body);
}
let ring='<circle cx="600" cy="600" r="540" fill="none" stroke="url(#silver)" stroke-width="36"/><circle cx="600" cy="600" r="508" fill="none" stroke="#b3203a" stroke-width="12"/>';
for(let i=0;i<24;i++){const a=i*Math.PI/12;ring+=`<path d="M${600+Math.sin(a-.045)*545} ${600-Math.cos(a-.045)*545}L${600+Math.sin(a)*582} ${600-Math.cos(a)*582}L${600+Math.sin(a+.045)*545} ${600-Math.cos(a+.045)*545}" stroke="#beb8d2" stroke-width="9" fill="none"/>`;}
map.mummySunRing=write('moon_ring',1200,1200,ring);
map.mummySunNeedle=write('moon_needle',280,760,`<path d="M140 8L252 270L175 235L165 620L215 715L140 750L65 715L115 620L105 235L28 270Z" fill="url(#silver)" stroke="#231a3a" stroke-width="10"/><path d="M140 60L203 225L158 205L151 620H129L122 205L77 225Z" fill="#b3203a"/>`);
map.mummySunHub=write('moon_hub',300,300,`<circle cx="150" cy="150" r="139" fill="url(#silver)"/><circle cx="150" cy="150" r="112" fill="url(#ruby)"/><path d="M110 88L154 54L196 90L208 146L153 208L91 149Z" fill="#793a96" stroke="#c3a7dd" stroke-width="9"/>`);
map.mummySunTitle=write('moon_title',1280,320,pane(1280,320,'MOON WHEEL'));
map.mummyLevelUp=write('moon_level_up',1000,420,pane(1000,420,'LEVEL UP'));
map.mummyRays=write('moon_light',1920,1080,'<ellipse cx="960" cy="540" rx="950" ry="530" fill="url(#haze)"/>');
for(const [key,name,w,h,label]of [['gbFsSign','free_spins_sign',1280,1000,''],['gbFsPanel','free_spins_panel',1280,966,''],['gbUiTicker','ticker',1280,220,''],['gbUiBuyBonus','buy_panel',640,256,''],['gbUiBuyBonusStone','buy_stone',640,640,''],['gbUiBuyBonusStoneLit','buy_stone_lit',640,640,'']])map[key]=write(name,w,h,pane(w,h,label));
for(const [key,name,label]of [['gbWinBannerBig','big','BIG WIN'],['gbWinBannerSuperwin','super','SUPER WIN'],['gbWinBannerMega','mega','MEGA WIN'],['gbWinBannerEpic','epic','EPIC WIN'],['gbWinBannerMax','max','MAX WIN']])map[key]=write('banner_'+name,1280,720,pane(1280,720,label));
map.mummyBuyIcon=write('buy_icon',512,512,`<path d="M173 45H339L411 161L358 466H154L101 161Z" fill="#b3203a" stroke="url(#silver)" stroke-width="27"/><path d="M153 169Q195 120 256 170Q317 120 359 169L329 229L285 207L256 253L227 207L183 229Z" fill="#cfe3e8"/>`);
map.mummyBandage=write('cape_strip',1600,300,`<path d="M0 40Q400-40 800 40T1600 40V260Q1200 340 800 260T0 260Z" fill="url(#ruby)" stroke="#1b1028" stroke-width="35"/><path d="M0 70Q400-10 800 70T1600 70" fill="none" stroke="#df6a87" stroke-opacity=".35" stroke-width="18"/>`);
map.mummyBandageEnd=write('cape_tip',400,400,`<path d="M35 20Q220 10 365 65L290 365L190 299L80 375Z" fill="url(#ruby)" stroke="#1b1028" stroke-width="22"/>`);
// Buy-card emblems reuse this game's current objects, not the old Egyptian scenes.
for(const [name,asset]of [['bonus','s'],['holdandspin','p'],['scarab5','h4'],['scarab10','w'],['sunboost','s']]){
 const art=embed(path.join(root,'static/assets/sprites/fangSymbols',asset+'.png'));
 write('buy_art_'+name,960,640,`<ellipse cx="480" cy="330" rx="450" ry="280" fill="url(#haze)"/><image href="${art}" x="190" y="30" width="580" height="580"/>`);
}

// Ten perspective frames of the same silver moon coin used in Hold & Spin.
const coin=embed(path.join(root,'static/assets/sprites/fangSymbols/p.png'));let coinBody='';const coinFrames={};
for(let i=0;i<10;i++){const sx=Math.max(.16,Math.abs(Math.cos(i*Math.PI/5)));coinBody+=`<g transform="translate(${i*128+64} 64) scale(${sx} 1)"><image href="${coin}" x="-60" y="-60" width="120" height="120"/></g>`;coinFrames[i]={frame:{x:i*128,y:0,w:128,h:128},sourceSize:{w:128,h:128},spriteSourceSize:{x:0,y:0,w:128,h:128}};}
write('coins',1280,128,coinBody);fs.writeFileSync(path.join(out,'coins.json'),JSON.stringify({frames:coinFrames,meta:{image:'coins.png',scale:'1',size:{w:1280,h:128}}}));
map.winBananas='coins.json';

let assets=fs.readFileSync(path.join(root,'src/game/assets.ts'),'utf8');
for(const [key,file]of Object.entries(map)){
 const re=new RegExp('(\\b'+key+':\\s*\\{[^}]*?new URL\\(\\s*[\'\"])([^\'\"]+)([\'\"])','s');if(!re.test(assets))throw new Error('Asset missing: '+key);
 assets=assets.replace(re,(_,a,b,c)=>a+'../../assets/sprites/fangUi/'+file+c);
}
fs.writeFileSync(path.join(root,'src/game/assets.ts'),assets);console.log(`Built ${Object.keys(map).length} native Fang UI textures and five buy emblems.`);
