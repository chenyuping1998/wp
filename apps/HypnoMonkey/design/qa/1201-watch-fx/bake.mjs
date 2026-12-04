import http from 'node:http';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve, extname, sep } from 'node:path';

const root = resolve(process.argv[2]);
const target = process.argv[3];
const effectPath = process.argv[4] ?? 'watch/hypno-watch.efk';
const port = 4368;
const types = {'.wasm':'application/wasm','.js':'text/javascript','.png':'image/png'};
const server = http.createServer(async(req,res)=>{
 const pathname=new URL(req.url,'http://127.0.0.1').pathname;
 if(pathname==='/favicon.ico')return res.writeHead(204).end();
 if(pathname==='/'){
  res.setHeader('content-type','text/html');
  return res.end('<!doctype html><title>Effekseer watch bake</title><canvas width="192" height="192"></canvas><script src="/effekseer.min.js"></script>');
 }
 const path=resolve(root,'.'+decodeURIComponent(pathname));
 if(!path.startsWith(root+sep))return res.writeHead(404).end();
 try {
  const body=await readFile(path);
  res.writeHead(200,{'content-type':types[extname(path)]??'application/octet-stream'});
  res.end(body);
 } catch {res.writeHead(404).end();}
});
await new Promise((done,fail)=>server.once('error',fail).listen(port,'127.0.0.1',done));
process.env.BB_BASE='http://127.0.0.1:'+port;
const {open}=await import('/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs');
let page;
try {
 page=await open({size:'640x480',out:root,query:''});
 if(!await page.waitFor('!!window.effekseer',50,150))throw Error('Effekseer WebGL failed to load');
 const report=await page.evaluate(`(async()=>{
  const tile=192, cell=196, frames=15;
  const canvas=document.querySelector('canvas');
  const gl=canvas.getContext('webgl',{alpha:false,antialias:true,preserveDrawingBuffer:true});
  if (!gl) throw Error('No WebGL context');
  const deadline = (stage) => new Promise((_,fail)=>setTimeout(()=>fail(Error(stage+' timed out')),6000));
  await Promise.race([new Promise((done,fail)=>effekseer.initRuntime('/effekseer.wasm',done,fail)),deadline('WASM')]);
  const ctx=effekseer.createContext();
  ctx.init(gl);
  ctx.setProjectionOrthographic(10,10,1,100);
  ctx.setCameraLookAt(0,0,20,0,0,0,0,1,0);
  const effect=await Promise.race([new Promise((done,fail)=>{
   const asset=ctx.loadEffect(${JSON.stringify('/'+effectPath)},1,()=>done(asset),(reason,path)=>fail(new Error(reason+' '+path)));
  }),deadline('Effect data')]);
  const handle=ctx.play(effect,0,0,0);
  handle.setRandomSeed(17441);
  const sheet=document.createElement('canvas');
  sheet.width=5*cell; sheet.height=3*cell;
  const destination=sheet.getContext('2d');
  const black=new Uint8Array(tile*tile*4),white=new Uint8Array(black.length), measurements=[];
  function render(channel,pixels) {
   gl.viewport(0,0,tile,tile);
   gl.clearColor(channel,channel,channel,1);
   gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   ctx.draw();
   gl.readPixels(0,0,tile,tile,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
  }
  for(let i=0;i<frames;i++){
   ctx.update(2);
   render(0,black);
   render(1,white);
   const rgba=destination.createImageData(tile,tile);
   let visible=0, peak=0, center=0, edge=0;
   for(let y=0;y<tile;y++)for(let x=0;x<tile;x++){
    const src=((tile-1-y)*tile+x)*4,dst=(y*tile+x)*4;
    const matte=Math.max(0,Math.min(255,255-Math.round((white[src]-black[src]+white[src+1]-black[src+1]+white[src+2]-black[src+2])/3)));
    if(matte<3)continue;
    for(let k=0;k<3;k++)rgba.data[dst+k]=Math.min(255,Math.round(black[src+k]*255/matte));
    rgba.data[dst+3]=matte;
    peak=Math.max(peak,matte);
    visible++;
    if(Math.hypot(x-tile/2,y-tile/2)<18)center=Math.max(center,matte);
    if(x===0||y===0||x===tile-1||y===tile-1)edge=Math.max(edge,matte);
   }
   measurements.push({visible,peak,center,edge});
   destination.putImageData(rgba,2+(i%5)*cell,2+Math.floor(i/5)*cell);
  }
  window.watchBaked=sheet.toDataURL('image/png').split(';base64,')[1];
  return {measurements,length:window.watchBaked.length};
 })()`);
 if(report.measurements.filter(m=>m.visible>10).length<5)throw Error('No visible frames '+JSON.stringify(report));
 const bytes=[];
 for(let offset=0;offset<report.length;offset+=262144) bytes.push(Buffer.from(await page.evaluate(`window.watchBaked.slice(${offset},${offset+262144})`),'base64'));
 await writeFile(target,Buffer.concat(bytes));
 console.log(JSON.stringify({effectPath,frames:report.measurements,problems:page.problems}));
} catch (error) {
 console.error(JSON.stringify({problems:page?.problems,requests:page?.requests.map(({url,status})=>({url,status}))}));
 throw error;
} finally {page?.cleanup();server.close();}
