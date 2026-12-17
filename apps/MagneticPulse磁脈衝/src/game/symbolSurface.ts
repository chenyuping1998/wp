import type { Graphics } from 'pixi.js';
import type { SymbolName } from './types';
import { clamp01 } from './symbolMotion';

type Glint = [x:number,y:number,dx:number,dy:number];
type Surface = { tone:number; glints:Glint[]; fissures:number[][]; debris:'metal'|'ceramic'|'enamel' };

// All positions are relative to the original painted silhouette. The curved parts can rotate with the art.
export const SYMBOL_SURFACE: Record<SymbolName,Surface> = {
 H1:{tone:0xffc66d,glints:[[-.105,-.24,.015,-.114],[-.338,.209,.087,-.049],[.239,.152,.068,.037]],
  fissures:[[-.10,.105,-.025,.042,.025,.073,.10,-.05,.04,-.13],[-.025,.042,-.105,-.018,-.128,-.14]],debris:'metal'},
 H2:{tone:0xffeed3,glints:[[-.292,.271,.177,.006],[.194,.134,.079,.082]],
  fissures:[[-.153,.282,-.097,.23,.006,.259,.044,.308,.144,.279],[.006,.259,.088,.211,.11,.16]],debris:'ceramic'},
 H3:{tone:0xffb0db,glints:[[-.345,.079,.166,.034],[.028,-.345,.09,.035]],
  fissures:[[-.345,.056,-.264,.07,-.228,.127,-.134,.127],[.09,-.334,.132,-.29,.171,-.276]],debris:'enamel'},
 H4:{tone:0xa4f7ff,glints:[[-.102,-.358,.141,-.021],[-.312,-.162,-.044,-.048],[.126,-.045,.064,.015]],
  fissures:[[.027,-.04,-.046,-.105,-.011,-.167,-.053,-.23,-.063,-.33],[.074,.023,.128,.08,.20,.043,.277,.067]],debris:'enamel'},
 L1:{tone:0xffd590,glints:[[-.306,-.105,.088,.003],[-.119,-.08,.211,0],[.218,-.109,.070,.003]],
  fissures:[[-.144,-.105,-.097,-.061,-.129,.009,-.067,.069,-.102,.121],[-.067,.069,.007,.023,.09,.039,.156,-.018]],debris:'ceramic'},
 L2:{tone:0xd9f0ff,glints:[[-.301,-.169,.047,-.062],[-.067,-.369,.134,-.008]],
  fissures:[[-.316,-.227,-.266,-.164,-.161,-.186,-.126,-.258,-.102,-.292],[.14,.144,.179,.207,.269,.218,.277,.283]],debris:'metal'},
 L3:{tone:0xffbd75,glints:[[-.271,-.281,.236,-.033],[-.286,.076,.002,.151]],
  fissures:[[-.273,-.174,-.243,-.107,-.283,-.025,-.251,.038,-.269,.103],[-.251,.038,-.302,.087,-.318,.174]],debris:'metal'},
 L4:{tone:0xeeb5ff,glints:[[-.277,-.126,.106,-.028],[-.070,-.139,.126,.004],[.218,-.140,.042,.032]],
  fissures:[[-.083,-.147,-.027,-.09,-.034,-.02,.049,.023,.056,.13],[-.034,-.02,-.114,.022,-.136,.111]],debris:'enamel'},
 S:{tone:0xffef9e,glints:[[-.286,.18,.082,-.144],[-.022,-.287,.035,-.043]],
  fissures:[[-.165,.147,-.098,.072,.015,.103,.094,.182,.212,.189]],debris:'enamel'},
 P:{tone:0xe2f7ff,glints:[[-.132,-.035,.054,-.066],[.033,-.114,.06,.031]],
  fissures:[[-.235,-.187,-.13,-.127,-.07,-.097,-.014,-.036,.077,-.079],[.002,.007,.054,.082,.141,.113,.207,.208]],debris:'metal'},
};

export function drawBevelGlints(g:Graphics,name:SymbolName,size:number,energy:number,sweep?:number,bloom=0) {
 const {tone,glints}=SYMBOL_SURFACE[name];
 for(const [index,[x,y,dx,dy]] of glints.entries()){
  const startX=x*size,startY=y*size;
  const endX=(x+dx)*size,endY=(y+dy)*size;
  const pass=sweep===undefined?.5:clamp01((sweep-index*.085)*1.28);
  const front=Math.min(1,pass+.19);
  const back=Math.max(0,pass-.16);
  const flash=sweep===undefined?1:.40+.60*Math.sin(Math.PI*pass);
  if(bloom>.02){
   g.moveTo(startX,startY).lineTo(endX,endY)
    .stroke({color:tone,width:4.5+2*bloom,alpha:bloom*.28,cap:'round'});
   g.moveTo(startX,startY).lineTo(endX,endY)
    .stroke({color:0xfff4df,width:1.15,alpha:bloom*.55,cap:'round'});
  }
  g.moveTo(startX,startY).lineTo(endX,endY)
   .stroke({color:tone,width:1.9,alpha:.12+energy*.31,cap:'round'});
  g.moveTo(startX+dx*size*back,startY+dy*size*back)
   .lineTo(startX+dx*size*front,startY+dy*size*front)
   .stroke({color:0xfffbeb,width:.82+energy*.45,alpha:.17+energy*.58*flash,cap:'round'});
 }
}
