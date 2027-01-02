import {createServer} from 'vite';
import {svelte} from '@sveltejs/vite-plugin-svelte';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const fixture=path.join(root,'design/qa_intro');
const contextFile=path.join(root,'src/game/context').replaceAll('\\','/');
const server=await createServer({root,configFile:false,cacheDir:path.join(root,'node_modules/.cache/fang-intro-vite'),plugins:[{
 name:'fang-loading-preview',enforce:'pre',resolveId(s,importer){
  if(s==='components-pixi') return '\0fang-fade';
  if(importer&&s.startsWith('.')&&path.resolve(path.dirname(importer),s).replaceAll('\\','/').replace(/\.ts$/,'')===contextFile)return path.join(fixture,'fixture.svelte.ts');
 },load(id){if(id==='\0fang-fade')return `export {default as FadeContainer} from ${JSON.stringify(path.resolve(root,'../../packages/components-pixi/src/components/FadeContainer.svelte').replaceAll('\\','/'))};`;}
},svelte({configFile:false})],resolve:{alias:{'pixi-svelte':path.join(fixture,'pixi.ts'),'components-layout':path.join(fixture,'layout.ts'),'components-shared':path.join(fixture,'shared.ts'),'state-shared':path.join(fixture,'fixture.svelte.ts')}},optimizeDeps:{entries:['design/qa_intro/index.html'],include:['pixi.js','svelte']},server:{host:'127.0.0.1',port:4353,strictPort:true,fs:{allow:[root,path.resolve(root,'../..')]}}});
await server.listen();console.log('FANG INTRO http://127.0.0.1:4353/design/qa_intro/index.html');
