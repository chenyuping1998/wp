import http from 'node:http';
import { createReadStream, statSync, readFileSync } from 'node:fs';
import { extname, resolve, sep } from 'node:path';

const workspace = '/Users/stone/stake-engine';
const hypnoApp = workspace + '/wp-hypno/apps/HypnoMonkey';
const staged = workspace + '/upload/HypnoMonkey/frontend';
const games = { after: [staged, hypnoApp] };
const dir = new URL('./',import.meta.url);
function replaceOnce(source, search, replacement) {
 if (source.split(search).length !== 2) throw new Error('Packaged bundle changed at ' + search);
 return source.replace(search,replacement);
}
const strike = '(lt=m(I))==null||lt.impact({x:be,y:Pe},Be,"orb");';
const heavy = 'if(!m(C))return;const{x:Pe,y:Be,bolt:Xe,ring:Ie,flash:ze,dim:ut,color:tt,seed:lt}=m(C),dt=';
const original = readFileSync(staged + '/index.html','utf8');
const control = replaceOnce(original,strike,'window.watchQaImpact?.(be,Pe,Be,Xe);'+strike);
const prototype = replaceOnce(control,heavy,
 'if(window.watchQaDraw?.(be,m(C),Jn,et,aa))return;'+heavy);

const mime = { '.html':'text/html', '.js':'text/javascript', '.css':'text/css', '.json':'application/json', '.png':'image/png', '.jpg':'image/jpeg', '.svg':'image/svg+xml', '.webp':'image/webp', '.woff2':'font/woff2', '.wav':'audio/wav', '.ogg':'audio/ogg' };
const sessions = new Map();
const catalogues = Object.fromEntries(Object.entries(games).map(([key,[,app]]) => [key,JSON.parse(readFileSync(app+'/src/dev/devBooks.json','utf8'))]));
function json(res,data,status=200) {
 res.writeHead(status,{'content-type':'application/json','access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'GET,POST,OPTIONS'});
 res.end(JSON.stringify(data));
}
http.createServer(async (req,res) => {
 const url = new URL(req.url,'http://127.0.0.1');
 const match=url.pathname.match(/^\/api\/(before|after|pearl|alchemy)(\/.*)$/);
 if(match) {
  if(req.method==='OPTIONS') return json(res,{});
  let data=''; for await (const chunk of req) data+=chunk;
  const body=data?JSON.parse(data):{}, [,game,route]=match;
  const id=body.sessionID??url.searchParams.get('session'),key=game+':'+id;
  const session=sessions.get(key)??{count:0,requests:[]};sessions.set(key,session);
  const balance={amount:1000000000,currency:'USD'};
  if(route==='/__log')return json(res,session);
  session.requests.push({route,now:Date.now(),event:body.event});
  if(route==='/wallet/authenticate') return json(res,{balance,round:null,config:{minBet:100000,maximumBet:100000000,maxBet:100000000,stepBet:100000,defaultBetLevel:1000000,betLevels:[100000,200000,1000000,5000000,10000000],betModes:{},jurisdiction:{}}});
  if(route==='/wallet/balance'||route==='/wallet/end-round')return json(res,{balance});
  if(route==='/bet/event')return json(res,{event:body.event});
  if(route==='/wallet/play') {
   const first = session.count++ === 0;
   const hypno = game === 'before' || game === 'after';
   const bookKey = hypno && (id?.includes('-watch-') || !first) ? 'baseThrowHeavy' : 'baseTrigger';
   const b=catalogues[game][bookKey][0], amount=body.amount??1000000, multiplier=b.payoutMultiplier/100;
   session.requests.at(-1).book=b.id;
   return json(res,{balance,round:{betID:session.count,amount,payout:Math.round(amount*multiplier),payoutMultiplier:multiplier,costMultiplier:1,active:multiplier>0,state:b.state??b.events,mode:body.mode??'BASE',event:null}});
  }
  return json(res,{error:route},404);
 }
 if (url.pathname === '/watch-atlas.png') {
  try {
   const atlas = readFileSync(new URL('watch-atlas.png',dir));
   res.writeHead(200,{'content-type':'image/png'}); return res.end(atlas);
  } catch { return json(res,{error:'Atlas not baked'},404); }
 }
 const game=url.searchParams.get('qa')||req.headers.cookie?.match(/qaGame=([^;]+)/)?.[1];
 if(!games[game])return json(res,{error:'Unknown local test game'},404);
 const root=games[game][0], file=resolve(root,'.'+decodeURIComponent(url.pathname==='/'?'/index.html':url.pathname));
 if(!file.startsWith(root+sep))return json(res,{error:'path'},404);
 if (url.pathname === '/') {
  const trial = url.searchParams.get('fx') === 'trial';
  res.writeHead(200,{'content-type':'text/html','set-cookie':'qaGame=after; Path=/; SameSite=Lax'});
  return res.end(trial?prototype:control);
 }
 try{
  const stat=statSync(file); if(!stat.isFile())throw Error('not file');
  res.writeHead(200,{'content-type':mime[extname(file)]??'application/octet-stream','content-length':stat.size,'set-cookie':`qaGame=${game}; Path=/; SameSite=Lax`});
  createReadStream(file).pipe(res);
 }catch{return json(res,{error:'missing '+url.pathname},404);}
}).listen(4367,'127.0.0.1',()=>console.log('QA builds available at 127.0.0.1:4367'));
