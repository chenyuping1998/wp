import fs from 'node:fs';import path from 'node:path';import assert from 'node:assert/strict';import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..'),build=path.join(root,'build');
const html=fs.readFileSync(path.join(build,'index.html'),'utf8'),src=fs.readFileSync(path.join(root,'src/game/assets.ts'),'utf8');
const bundle=html.match(/new URL\("(_app\/immutable\/bundle\.[^"]+\.js)",document\.baseURI\)/)?.[1];
assert.ok(bundle,'Missing inline bundle URL base; asset resolution must be reviewed');
let count=0;
const spineAtlases=[];
for(const m of src.matchAll(/new URL\(\s*['"]([^'"]+)['"]\s*,\s*import\.meta\.url/g)){
 const rel=m[1];assert.ok(html.includes(JSON.stringify(rel)),`Asset absent in bundle: ${rel}`);
 if (rel.endsWith('.atlas')) spineAtlases.push(path.resolve(build, rel.replace(/^(?:\.\.\/)+/, '')));
 for(const base of ['https://qa.invalid/index.html','https://qa.invalid/games/fang/index.html']){
  const page=new URL(base),url=new URL(rel,new URL(bundle,page)),prefix=new URL('.',page).pathname;
  assert.ok(url.pathname.startsWith(prefix+'assets/'),`Asset escaped upload folder: ${url}`);
  assert.ok(fs.existsSync(path.join(build,decodeURIComponent(url.pathname.slice(prefix.length)))),`Missing production asset: ${url}`);
 }
 count++;
}
for (const file of spineAtlases) {
 const atlas=fs.readFileSync(file,'utf8');
 for (const [, page] of atlas.matchAll(/^([^\r\n]+\.png)\r?$/gm)) {
  assert.ok(fs.existsSync(path.join(path.dirname(file),page)),`Spine page missing from ${file}: ${page}`);
 }
}
const coins=JSON.parse(fs.readFileSync(path.join(build,'assets/sprites/scarlet/fx/coins.json')));
assert.ok(fs.existsSync(path.join(build,'assets/sprites/scarlet/fx',coins.meta.image)));assert.equal(Object.keys(coins.frames).length,8);
console.log(`Production assets: ${count} URLs stay inside root and nested upload folders; ${spineAtlases.length} Spine atlases and 8 coin frames checked.`);
